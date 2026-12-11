# Chapter 4 — Indexing and Query Execution

## 4.1 What an index is

A database **index** is a separate data structure that maps key values to locations of rows, allowing the database to find rows without scanning the entire table. An index is not the table; it is a secondary structure maintained alongside the data. In a library, the index is not the books; it is the catalog that tells you which shelf holds a book.

Indexes are often compared to book indexes, but the analogy has limits. A book index is usually built by a human and optimized for readability. A database index is built and maintained automatically, must support concurrent writes, and is chosen by a cost-based optimizer. A database can have many indexes on one table, each optimized for a different query pattern.

### The cost of an index

An index consumes storage and adds work to data-modification statements. Every `INSERT`, `UPDATE`, or `DELETE` must update the table and every affected index. A table with many indexes can have significantly slower writes than the same table with few. Indexes also consume cache space, which can reduce the amount of table data that fits in memory. The design question is not "should we index every column?" but "which read patterns are frequent or important enough to justify this write and storage cost?"

## 4.2 Why indexes are required

Without an index, a query that filters on a column often requires a **sequential scan**: the database reads pages until it finds matching rows. A sequential scan is not inherently bad. For a large fraction of a table, reading every page once can be cheaper than performing many random lookups. But for a highly selective query — for example, `WHERE order_id = 12345` on a table with millions of rows — a sequential scan wastes enormous effort. An index lets the database jump directly to the relevant entries.

The value of an index depends on the query's **selectivity**: the fraction of rows that satisfy the predicate. A predicate that matches 90% of a table is often better served by a sequential scan; a predicate that matches 0.01% is a strong candidate for an index. Selectivity is not the only factor: the distribution of values, the cost of random I/O, the availability of covering data, and the query's sorting or joining needs all influence the plan.

## 4.3 How a B-tree index works

Most relational databases, including PostgreSQL, use B-tree variants for ordinary indexes. A B-tree is a balanced, ordered tree with high fanout. Internal nodes contain separator keys and pointers to child nodes; leaf nodes contain the indexed key values and pointers to the corresponding table rows. Because the tree is balanced, searching for a key requires a small, predictable number of levels.

A **B+ tree** variant stores all data entries in the leaves and links leaves sequentially. This design is especially useful for range queries: once the database finds the first matching leaf, it can scan forward through the leaf chain without returning to the root. PostgreSQL's B-tree implementation is a sophisticated variant (often described as a B-link tree) that supports efficient concurrent updates and high concurrency; the textbook B+ tree picture is a useful approximation, not a complete description of the implementation.

### Why tree height matters

A B-tree's height grows logarithmically with the number of entries. With a high fanout, a tree holding billions of entries may still be only a few levels deep. For example, if each internal node has hundreds of children, three or four levels can address a very large table. This is one reason B-trees are practical for on-disk indexes: the number of disk accesses for a lookup is bounded and small.

### Ordered structure and range queries

An index is not just a hash table for equality. Its keys are ordered, so it can efficiently support:

- equality predicates (`WHERE id = 42`);
- range predicates (`WHERE created_at >= '2024-01-01'`);
- prefix matching (`WHERE name LIKE 'Ad%'`, under suitable collation and pattern conditions);
- sorting (`ORDER BY indexed_column`), potentially avoiding a separate sort;
- merge joins and index nested-loop joins.

A hash index, by contrast, is excellent for equality but cannot efficiently answer a range query. The choice of index type should follow the query shape.

## 4.4 Clustered and non-clustered indexes

The terms **clustered** and **non-clustered** describe how the table data is physically organized relative to the index.

A **clustered index** stores the table rows in the order of the index key, or at least co-locates them closely. In systems such as SQL Server or MySQL InnoDB, the primary key is often the clustered index, and the table's physical order is tied to that key. A clustered index can be very efficient for range scans because nearby key values are stored on nearby pages.

A **non-clustered index** is a separate structure whose entries point to the table rows. The table itself remains in its own physical order. A lookup by non-clustered index may need to jump to the row's location, which can be expensive if the rows are scattered.

PostgreSQL's terminology is different. A PostgreSQL table is a heap; its rows are not maintained in primary-key order. A normal B-tree index is non-clustered in the sense that it stores pointers (heap tuple identifiers) into the heap. PostgreSQL does provide a `CLUSTER` command that can physically reorder a table according to an index, but that operation is a one-time maintenance action, not a continuously maintained clustered index. After subsequent inserts and updates, the table can drift out of order. This distinction matters when comparing PostgreSQL with systems that maintain clustered storage by default.

### Why clustering can help

If a query retrieves a contiguous range of keys, a clustered structure can read the relevant pages sequentially. If the query retrieves individual rows scattered across the key range, clustering may offer less benefit. A clustered index also affects write locality: inserts that arrive in key order may append efficiently, while random inserts can cause page splits or fragmentation. The physical layout is an implementation detail, but it has real performance consequences.

## 4.5 Primary-key and secondary indexes

A **primary-key index** enforces the uniqueness and non-nullability of the primary key and provides a lookup structure for it. A **secondary index** is an additional index on other columns. The terms are logical rather than universal: a primary key can exist without a separate index in some storage engines, and a secondary index can be unique.

In PostgreSQL, a primary key creates a unique B-tree index. Other columns can have their own B-tree indexes. The database does not automatically index every foreign key; you should add indexes based on query patterns. A foreign-key constraint needs a lookup on the referenced parent key, but the child-side column is not automatically indexed. Queries that join or filter on the child column may benefit from an index there.

### Indexes are not free

Each secondary index must be updated when the indexed columns change. A table with five indexes has five additional structures to maintain on every insert. If the indexed columns are frequently updated, the update cost is repeated. This is why an unused index is not harmless: it consumes storage and slows writes. Periodically reviewing index usage is part of the operational side of database performance.

## 4.6 Composite indexes and the leftmost-prefix rule

A **composite index** indexes more than one column, in a specified order. For example:

```sql
CREATE INDEX idx_orders_customer_created
ON orders (customer_id, created_at);
```

This index can efficiently support queries that filter or sort by `customer_id`, and by both `customer_id` and `created_at`. It generally cannot efficiently serve a query that filters only on `created_at`, because the index is ordered by `customer_id` first; rows with different customer IDs are interleaved, so a range on `created_at` alone does not correspond to a contiguous range in the index.

This is the **leftmost-prefix rule**: an index on `(a, b, c)` can support conditions on `a`, on `(a, b)`, and on `(a, b, c)`, but not generally on `b` alone or `c` alone. The rule is a guideline rather than a law of physics; the optimizer may use the index in other ways, such as a full index scan or a bitmap scan, but those uses are often not selective enough to be useful.

### Column order is a design decision

The order of columns in a composite index should reflect the most important equality predicates and the most common range or sort pattern. An index on `(customer_id, created_at)` is useful for "all orders for a customer, newest first." An index on `(created_at, customer_id)` is useful for "orders in a date range, grouped by customer," but it does not serve the first query as efficiently. There is no universally correct order; it depends on access patterns.

### Index merge and multiple indexes

A query that filters on `a` and `b` may use two separate indexes and combine their results with a bitmap AND, or it may use one composite index. The optimizer chooses based on cost. A composite index is not always necessary just because a query uses two columns, but it often provides a cleaner and more efficient access path. Conversely, adding many single-column indexes does not guarantee that every combination will be fast.

## 4.7 Specialized index types

### Unique indexes

A **unique index** enforces that the indexed key values are distinct. It serves both integrity and lookup purposes. A unique index on `email` prevents duplicate accounts and supports login lookups by email. The uniqueness constraint is not merely a performance feature; it is a data-quality guarantee.

A unique index can allow multiple nulls, depending on the database. In PostgreSQL, a plain unique index treats nulls as distinct by default, so multiple rows with null are allowed. A partial unique index or a unique constraint with specific null semantics can be used when different behavior is required.

### Partial indexes

A **partial index** indexes only the rows that satisfy a predicate. For example:

```sql
CREATE INDEX idx_active_orders
ON orders (customer_id, created_at)
WHERE status = 'active';
```

The index is smaller and cheaper to maintain than a full index because it covers only active orders. It can be an excellent fit for queries that always filter on the same condition:

```sql
SELECT *
FROM orders
WHERE status = 'active'
  AND customer_id = 42
ORDER BY created_at DESC;
```

The optimizer can use the partial index only when the query's predicate implies the index predicate. If the query does not mention `status = 'active'`, the planner generally cannot assume the index contains all relevant rows. Partial indexes are a targeted optimization, not a universal replacement for a full index.

### Covering indexes and INCLUDE

A **covering index** contains all the columns a query needs, allowing the database to answer the query from the index without visiting the table. In PostgreSQL, `INCLUDE` columns can be added to an index:

```sql
CREATE INDEX idx_orders_customer_covering
ON orders (customer_id, created_at) INCLUDE (total_cents);
```

The `INCLUDE` columns are stored in the index leaf pages but are not part of the index key. They can support an index-only scan for queries that select those columns, subject to visibility-map conditions. A covering index can reduce random table access, but it increases index size and write cost. It is not a magic way to avoid the heap; PostgreSQL still needs to verify row visibility, and an index-only scan is not guaranteed.

### Expression indexes

An **expression index** indexes the result of a function or expression:

```sql
CREATE INDEX idx_users_lower_email ON users (lower(email));
```

This can support queries such as `WHERE lower(email) = 'alice@example.com'`. Without the expression index, the database may not be able to use a normal index on `email` because the query applies a function to the column. Expression indexes are useful, but the expression in the query must match the indexed expression; otherwise the index is not applicable.

## 4.8 Selectivity, cardinality, and distribution

**Cardinality** is the number of distinct values in a column. **Selectivity** is the fraction of rows that a predicate matches, or equivalently how narrowly a predicate narrows the result. A column with millions of distinct order IDs has high cardinality; a boolean `is_active` column has low cardinality.

High cardinality does not automatically mean an index is useful. A query that matches 99% of rows may still scan sequentially because using an index would require many random lookups. A low-cardinality column can sometimes benefit from a partial index or a bitmap scan, but a full B-tree index on a boolean is often not selective enough. The distribution of values matters: a column that is 99% one value and 1% another may still be useful for a query targeting the rare value, especially with a partial index.

### Statistics and the optimizer

The optimizer relies on statistics about table size, column cardinality, value distribution, and correlation between columns. If statistics are stale or missing, the optimizer may choose a poor plan. PostgreSQL's `ANALYZE` collects statistics; autovacuum usually runs it periodically. A query that suddenly becomes slow after a data change may reflect a stale or unrepresentative estimate. Statistics are not the query plan itself; they are inputs to the cost model.

## 4.9 Index scans versus sequential scans

A **sequential scan** reads the table's pages in order. It can be very efficient for large reads because the storage subsystem can stream data and the OS can prefetch. An **index scan** uses the index to find matching entries and then fetches the corresponding table rows. For a small number of rows, an index scan can be much cheaper than reading the whole table. For a large fraction of rows, the random heap fetches may cost more than a sequential scan.

A **bitmap index scan** is a middle ground: the database uses the index to identify matching row locations, sorts or batches them, and then fetches the table pages in an order that improves locality. Bitmap scans can be efficient for moderately selective predicates and for combining multiple indexes. The plan shape matters more than the label: a query plan may use an index and still spend most of its time reading the heap.

### The cost of random I/O

On traditional hard disks, random reads are expensive because the head must seek. On SSDs, random reads are much cheaper than on disks, but they still differ from sequential reads in throughput and endurance characteristics. The optimizer's cost model accounts for the storage type to some degree; the workload's access pattern matters as well. An index that turns one sequential scan into thousands of random lookups can be slower even if the index itself is selective.

### Index-only scans and visibility

An index-only scan would be ideal: the database reads the index and never visits the table. In practice, the database must confirm that each row version is visible to the current transaction. PostgreSQL uses a visibility map to track whether all rows on a page are known to be visible to all transactions. If the visibility map does not guarantee visibility, the planner may still need to visit the heap. This is why an index-only scan is not guaranteed simply because all selected columns are in the index.

## 4.10 Reading EXPLAIN and EXPLAIN ANALYZE

`EXPLAIN` shows the query plan the optimizer intends to use. `EXPLAIN ANALYZE` executes the query and adds actual timing and row counts to the plan. This is invaluable for diagnosing performance problems, but it should be used carefully on a production system: `ANALYZE` runs the query, including any writes if the statement is a data-modifying statement. For a read query, the execution may still consume resources or take a long time.

A plan is a tree. Each node describes an operation: a sequential scan, an index scan, a nested-loop join, a hash join, a sort, an aggregation, and so on. The numbers include estimated startup and total cost, estimated rows, actual rows, actual time, and loop counts. The estimates are based on statistics; the actual numbers reveal what happened. A large discrepancy between estimated and actual rows often points to a statistics problem or a predicate the optimizer misunderstood.

### What to look for

When reading a plan, ask:

- Is the database scanning more rows than necessary?
- Is it using an index for a selective predicate, or ignoring a useful one?
- Are joins producing far more rows than expected?
- Is a sort spilling to disk?
- Is a nested-loop join executing an inner scan many times?
- Are buffers being read from the table repeatedly?

The plan is a hypothesis about cost, not a moral judgment. A sequential scan can be the right choice for a large analytical query. An index scan can be wrong for a query that returns most of the table. The goal is to compare the plan's actual work with the query's requirements.

### A practical example

Consider:

```sql
EXPLAIN ANALYZE
SELECT *
FROM orders
WHERE customer_id = 42
ORDER BY created_at DESC
LIMIT 10;
```

A plan might use an index on `(customer_id, created_at)` to avoid sorting all orders for that customer. If the index is missing, the database may scan the customer's orders and sort them, or scan the table and filter. The plan reveals which access path was chosen. Adding the composite index can change the plan dramatically, but the result depends on the data distribution and the query's cardinality.

## 4.11 When indexes hurt performance

Indexes are not free. They hurt in several ways:

- **Write amplification.** Every insert, update, and delete must maintain each affected index. A write-heavy table with many indexes can be much slower.
- **Storage pressure.** Indexes consume disk and memory. A large index may evict useful table pages from the buffer cache.
- **Maintenance overhead.** Index fragmentation, bloat, and rebuilding consume resources. Vacuuming and statistics collection interact with index maintenance.
- **Optimizer confusion.** An index can produce a plan that looks attractive in estimates but is worse in practice, especially with stale statistics or correlated predicates.
- **Unused indexes.** An index that is never chosen still costs writes and storage. Removing unused indexes can simplify maintenance and improve write performance.

Indexes can also hurt queries that return a large fraction of the table. If the optimizer chooses an index for a query that would have benefited from a sequential scan, the plan may be slower because of random access. The optimizer usually makes this trade-off correctly, but stale statistics or a misleading cost model can lead to the wrong choice.

### Too many indexes

There is no free lunch in index count. A table with one index per query pattern can become difficult to maintain. The operational cost of rebuilding or dropping indexes, the risk of lock contention during index creation, and the storage footprint all grow. A practical approach is to index for the queries that matter most, monitor usage, and remove indexes that are rarely used.

## 4.12 A practical query-optimization workflow

A disciplined workflow prevents guesswork:

1. **Identify the slow query and its workload.** Is it a single expensive report or a high-frequency request? Measure actual latency and frequency.
2. **Inspect the plan.** Use `EXPLAIN` to see the chosen access paths, then `EXPLAIN ANALYZE` when safe to measure actual rows and time.
3. **Check selectivity and statistics.** Does the predicate match a small or large fraction of the table? Are statistics current?
4. **Look for unnecessary work.** Is the query scanning columns it does not need, joining tables unnecessarily, or sorting more rows than required?
5. **Consider an index.** A composite or partial index may support the predicate and ordering. Verify that the index matches the query's shape and is not redundant with an existing one.
6. **Re-measure.** A plan change is not automatically an improvement; compare actual latency and resource use.
7. **Check write impact.** An index that speeds one read may slow a critical write path. The trade-off must be evaluated in the context of the whole workload.

### Sargable predicates

A predicate is **sargable** when the database can use an index to seek values. `WHERE created_at >= '2024-01-01'` is sargable because `created_at` is compared directly to a value. `WHERE date_trunc('day', created_at) = '2024-01-01'` applies a function to the column; a normal index on `created_at` may not be usable for that expression. You can rewrite the predicate as a range:

```sql
WHERE created_at >= '2024-01-01'
  AND created_at < '2024-01-02'
```

or create an expression index. The range rewrite is often the simplest fix and preserves the index's usefulness for other queries.

## 4.13 How to explain indexing in an interview

A concise answer might be:

> "An index is a secondary data structure that maps key values to row locations, allowing the database to avoid a full table scan for selective queries. A B-tree keeps keys ordered, so it supports equality and range predicates and can also provide sorted access. Composite indexes follow the leftmost-prefix rule: an index on `(a, b, c)` helps queries on `a`, `(a, b)`, and `(a, b, c)`, but not generally on `b` alone. Indexes speed reads but add storage and write cost. The optimizer chooses between an index scan and a sequential scan based on selectivity and cost; a sequential scan is often better when a query returns most of the table."

If the interviewer asks about PostgreSQL specifically, mention that a normal index points into a heap rather than storing rows in key order, and that `CLUSTER` is a one-time operation rather than a continuously maintained clustered index.

## 4.14 Common misconceptions

**"Every column should have an index."** Indexes consume storage and slow writes. Indexing every column creates a maintenance burden and can make write-heavy workloads much slower.

**"An index guarantees a fast query."** The optimizer may choose not to use it, especially for a low-selectivity predicate or a query that returns most of the table. An index also does not eliminate the cost of fetching rows from the heap.

**"A composite index is just several single-column indexes."** A composite index has a specific column order and supports leftmost-prefix queries. Multiple single-column indexes are not equivalent; the database may combine them, but the access patterns and costs differ.

**"Clustered means sorted on disk forever."** A clustered index describes a physical organization. In PostgreSQL, `CLUSTER` reorders a table once; later writes can change the physical order. In systems with maintained clustered storage, the engine preserves the order more actively, but the logical data is still separate from the physical layout.

**"Index-only scans never touch the table."** They may still need to check row visibility. PostgreSQL's visibility map can make index-only scans possible, but the planner cannot always guarantee them.

**"More indexes always improve read performance."** More indexes can improve some reads while degrading writes and increasing memory pressure. The net effect depends on the workload.

**"The optimizer always picks the fastest plan."** The optimizer picks a plan based on estimates and heuristics. Bad statistics, cost-model limitations, or unusual data distributions can produce a suboptimal plan.

## 4.15 Key takeaways

- An index is a secondary structure that trades storage and write cost for faster selective reads.
- B-trees keep keys ordered and support equality, range, prefix, and sorted-access patterns.
- Composite indexes follow the leftmost-prefix rule; column order should reflect the most important query patterns.
- Partial, covering, unique, and expression indexes solve specific problems; none is a universal replacement for a well-chosen composite index.
- The optimizer chooses between index scans and sequential scans based on selectivity and cost; a sequential scan is not automatically a mistake.
- `EXPLAIN` and `EXPLAIN ANALYZE` turn performance tuning from guesswork into measurement.
- Indexes hurt writes, consume memory, and require maintenance; unused or redundant indexes should be removed deliberately.

---

## Chapter 4 question bank

### Basic

**1. What is a database index?**

**Answer:** An index is a secondary data structure that maps indexed values to row locations, enabling faster lookup without a full table scan.

**Plain-English explanation:** It is like the catalog in a library: instead of reading every book to find a title, you consult the catalog first.

**Follow-up:** Is the index the table?**

**Follow-up answer:** No. The index is separate from the table data. It stores keys and pointers (or row identifiers) and is maintained alongside the table.

**2. Why not index every column?**

**Answer:** Indexes consume storage and add maintenance work to every write. Indexing every column can make inserts, updates, and deletes much slower and increase memory pressure.

**Plain-English explanation:** Each index is another structure that must be kept up to date; too many indexes turn the write path into a maintenance burden.

**Follow-up:** How do you decide which columns to index?**

**Follow-up answer:** Base the decision on query patterns: frequent filters, join keys, and sort orders, balanced against write cost and storage.

**3. What is a B-tree index?**

**Answer:** A B-tree is a balanced, ordered tree with high fanout, used for efficient equality and range lookups.

**Plain-English explanation:** It keeps keys sorted and narrows down the search at each level, so lookups require only a small number of steps.

**Follow-up:** Why is high fanout useful?**

**Follow-up answer:** A node with many children keeps the tree shallow, reducing the number of disk accesses needed to reach a leaf.

**4. What is a sequential scan?**

**Answer:** A sequential scan reads the table's pages in order, examining rows until it finds those that satisfy the query.

**Plain-English explanation:** It is like reading every page of a book rather than using an index.

**Follow-up:** Is a sequential scan ever the right choice?**

**Follow-up answer:** Yes. When a query returns a large fraction of the table, reading it sequentially can be cheaper than many random index lookups.

**5. What is an index-only scan?**

**Answer:** An index-only scan answers a query using data stored in the index, ideally without visiting the table heap.

**Plain-English explanation:** The index contains all the columns the query needs, so the database may not need to fetch the row.

**Follow-up:** Is it guaranteed?**

**Follow-up answer:** No. The database must still verify row visibility; PostgreSQL uses the visibility map, but the planner cannot always guarantee an index-only scan.

**6. What is a composite index?**

**Answer:** A composite index indexes two or more columns together, in a specified order.

**Plain-English explanation:** It is a single ordered structure keyed by the combination of columns.

**Follow-up:** Can it serve queries on the first column alone?**

**Follow-up answer:** Yes, because the leftmost column is the primary ordering. It generally cannot serve queries that filter only on a later column efficiently.

**7. What is a unique index?**

**Answer:** A unique index enforces that no two rows have the same indexed key value, while also providing lookup performance.

**Plain-English explanation:** It combines a uniqueness rule with a fast lookup structure.

**Follow-up:** Does a unique index also enforce a primary key?**

**Follow-up answer:** Not necessarily. A table can have a unique index on a non-primary column. A primary key is a logical constraint; the unique index is one implementation mechanism.

**8. What is a partial index?**

**Answer:** A partial index indexes only the rows that satisfy a specified predicate.

**Plain-English explanation:** It is a smaller index tailored to a subset of the table, such as only active rows.

**Follow-up:** When can the planner use it?**

**Follow-up answer:** When the query's predicates imply the index's predicate, so the index is known to contain all relevant rows.

**9. What is a covering index?**

**Answer:** A covering index contains all the columns needed by a query, potentially allowing an index-only scan.

**Plain-English explanation:** The index has enough information to answer the query without fetching the row from the table.

**Follow-up:** Does PostgreSQL support covering indexes?**

**Follow-up answer:** Yes, via `INCLUDE` columns, though index-only scans still depend on visibility and are not guaranteed.

**10. What is selectivity?**

**Answer:** Selectivity describes how narrowly a predicate filters rows; a highly selective predicate matches a small fraction of the table.

**Plain-English explanation:** A query for one order ID is highly selective; a query for "all paid orders" may match most of the table.

**Follow-up:** Why does selectivity matter?**

**Follow-up answer:** It influences whether an index lookup is cheaper than a sequential scan. Low-selectivity predicates often favor sequential access.

### Intermediate

**11. Explain the leftmost-prefix rule.**

**Answer:** For an index on `(a, b, c)`, queries that constrain `a`, or `a` and `b`, or all three can use the index efficiently. A query that constrains only `b` or only `c` generally cannot use a contiguous range in that index.

**Plain-English explanation:** The index is sorted by `a` first, then `b`, then `c`; without a constraint on `a`, the entries are scattered across the index.

**Follow-up:** Can the optimizer still use a later column somehow?**

**Follow-up answer:** It may perform a full index scan or a bitmap scan, but that is often not selective enough to be useful. The leftmost-prefix rule describes the efficient access path, not an absolute prohibition.

**12. Why can a composite index on `(a, b)` be better than separate indexes on `a` and `b`?**

**Answer:** A composite index can satisfy a query that filters on both columns with one ordered structure, and it can support sorting by the leading columns. Separate indexes may require a bitmap combination or a more expensive join of results.

**Plain-English explanation:** One well-designed index can encode the relationship between the two columns; two independent indexes do not.

**Follow-up:** Are separate indexes ever preferable?**

**Follow-up answer:** Yes, when queries filter on `a` alone and `b` alone in different patterns, or when the composite index would be too large. The choice depends on access patterns.

**13. Why can an index on a low-cardinality column be ineffective?**

**Answer:** If the column has few distinct values, an index lookup may return a large fraction of the table. The database may prefer a sequential scan because fetching many scattered rows is more expensive than reading the table once.

**Plain-English explanation:** An index on a boolean column points to half the table; that is not much help.

**Follow-up:** Can a partial index make a low-cardinality column useful?**

**Follow-up answer:** Yes. If queries consistently target a rare value, a partial index on that value can be small and highly selective.

**14. What is the difference between an index scan and a bitmap index scan?**

**Answer:** An index scan traverses the index and fetches matching rows, often in a pattern suited to ordered access. A bitmap scan uses the index to build a bitmap of matching row locations, then fetches table pages in an order that improves locality.

**Plain-English explanation:** One follows a path through the index; the other collects a set of locations and reads the table more efficiently in batches.

**Follow-up:** When is a bitmap scan useful?**

**Follow-up answer:** For moderately selective predicates, or for combining multiple indexes, especially when random heap access would be expensive.

**15. Why can an index become bloated?**

**Answer:** Frequent updates and deletes can leave dead entries or fragmented pages in the index. The index may occupy more space than its live data requires.

**Plain-English explanation:** The index keeps the shape of its history unless it is cleaned or rebuilt.

**Follow-up:** What maintenance operations address bloat?**

**Follow-up answer:** Vacuuming, index rebuilding, or reorganizing the index can reclaim space. The exact mechanism depends on the database.

**16. Why might the optimizer ignore a perfectly valid index?**

**Answer:** The optimizer estimates that another plan is cheaper, often because the predicate is not selective enough, the table is small, statistics are stale, or the query needs columns not covered by the index.

**Plain-English explanation:** An available index is an option, not a command. The optimizer chooses based on cost.

**Follow-up:** How can you make the index more attractive?**

**Follow-up answer:** Improve selectivity, update statistics, rewrite the query to be sargable, or create a more targeted partial or covering index. Adding hints is sometimes possible but should be used cautiously.

**17. What is the difference between `EXPLAIN` and `EXPLAIN ANALYZE`?**

**Answer:** `EXPLAIN` shows the planned execution without executing the query. `EXPLAIN ANALYZE` executes it and reports actual rows and timing.

**Plain-English explanation:** One is the blueprint; the other is the blueprint plus measurements from the actual run.

**Follow-up:** Why be careful with `EXPLAIN ANALYZE` in production?**

**Follow-up answer:** It actually runs the query, which can be expensive or, for data-modifying statements, can perform writes. Use it deliberately and avoid running unbounded queries on a busy system.

**18. How would you diagnose a query that suddenly became slow?**

**Answer:** Compare the new plan with the old one, check statistics and data distribution, look for lock contention or parameter changes, and measure actual rows and buffers. A plan change can be triggered by data growth or stale statistics.

**Plain-English explanation:** A query that was fast yesterday may be slow today because the data volume, distribution, or concurrency changed.

**Follow-up:** Why is query text alone insufficient?**

**Follow-up answer:** The same SQL can produce different plans as table statistics and indexes change. The execution plan and actual measurements are needed to explain performance.

**19. What is a sargable predicate?**

**Answer:** A predicate whose indexed column can be compared directly to a value, allowing the database to seek into the index.

**Plain-English explanation:** `created_at >= '2024-01-01'` lets the index jump to a range; `date_trunc('day', created_at) = ...` applies a function and may prevent that.

**Follow-up:** How can you rewrite a non-sargable predicate?**

**Follow-up answer:** Express it as a range on the raw column, or create an expression index that matches the function.

**20. Why might an index help a join?**

**Answer:** An index on the join column allows the database to find matching rows on the other side without scanning the entire table for each outer row.

**Plain-English explanation:** Instead of searching the whole table for every match, the database can jump directly to the relevant entries.

**Follow-up:** Does every foreign-key column automatically have an index?**

**Follow-up answer:** Not in PostgreSQL. The referenced parent key needs a lookup structure for integrity checks, but the child-side column is not automatically indexed; add one if queries need it.

### Advanced

**21. Can a normal B-tree index accelerate a `LIKE '%term%'` search?**

Usually not. A leading wildcard prevents the index from seeking to a prefix; the database would generally need to inspect every entry. A `LIKE 'term%'` prefix query can use an index under the right collation and pattern conditions. For contains searches, a dedicated full-text index or a trigram index may be appropriate, depending on the database and the query.

**Follow-up:** Why does a leading wildcard defeat the ordered structure?**

**Follow-up answer:** The index is sorted by prefixes. A pattern that can match anywhere in the string does not correspond to a contiguous range in that ordering, so the optimizer cannot narrow the search efficiently.

**22. Can an index help a query that filters on a computed expression?**

Only if the index matches the expression. A normal index on `email` cannot efficiently serve `WHERE lower(email) = 'alice@example.com'` because the query applies a function to the column. An expression index on `lower(email)` can, provided the query uses the same expression. The expression must be written consistently; a semantically equivalent but syntactically different expression may not match.

**Follow-up:** Is rewriting the query always preferable to creating an expression index?**

**Follow-up answer:** Not always. A rewrite may be impossible without changing semantics, and an expression index can serve many queries that share the expression. The trade-off is index maintenance cost and the need to keep query expressions aligned with the indexed expression.

**23. Does an index guarantee that query results come back in index order?**

No. An index can provide ordered access, but the query's final order is determined by `ORDER BY`. The optimizer may use the index to avoid a sort, or it may choose a different access path and perform an explicit sort. The plan, not the mere existence of an index, determines whether sorting is avoided.

**Follow-up:** Can an index support ordering even when the query filters on other columns?**

**Follow-up answer:** Sometimes. If the index's leading columns match the order and the filter does not destroy the ordering, the database can scan in order. If the filter requires a lookup that jumps around, the plan may need a separate sort.

**24. Can an `INCLUDE` column be used to filter rows?**

Not efficiently. `INCLUDE` columns are payload stored in the index leaf pages; they are not part of the search key. A query that filters on an included column cannot seek a range on that column. It can still benefit from an index-only scan if the column is needed in the output, but the filtering condition must be handled elsewhere.

**Follow-up:** How would you index a query that filters and outputs the same extra column?**

**Follow-up answer:** Put the filter column in the key and include the output column, or create a composite index whose leading columns match both the predicate and the ordering. The right shape depends on the full query pattern.

**25. Is a unique index always faster than a non-unique index?**

Not necessarily. Both are B-trees; uniqueness adds a constraint check and may affect insertion behavior, but it does not make the tree fundamentally faster for reads. A unique index can be smaller or more selective in some cases, but performance depends on the key distribution, query shape, and cache behavior. The uniqueness guarantee is the primary reason to choose it, not a promise of speed.
