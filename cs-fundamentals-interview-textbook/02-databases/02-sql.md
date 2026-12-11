# Chapter 2 — SQL Fundamentals

## 2.1 SQL is declarative

SQL is primarily a **declarative** language. A query describes the result you want, not the exact sequence of steps the database must perform. When you write:

```sql
SELECT c.name, SUM(o.total_cents) AS lifetime_value
FROM customers c
JOIN orders o ON o.customer_id = c.id
WHERE o.status = 'paid'
GROUP BY c.name
HAVING SUM(o.total_cents) > 10000
ORDER BY lifetime_value DESC;
```

you are specifying the source relations, the join condition, the filter, the grouping, the post-aggregation condition, and the ordering. The optimizer chooses how to execute that specification: which index to use, which table to scan first, whether to hash or merge the join, and so on. This is why SQL performance can be surprising. Two queries that look equivalent to a human may produce very different plans, and a query that is logically correct may be expensive because of an unanticipated access pattern.

Declarative does not mean "the database ignores performance." It means the database has the freedom to rewrite and optimize the query. That freedom is also why the same query can behave differently across database versions or after statistics change. A query plan is a cost-based guess, not a contractual promise.

### The mental model of a query

A useful mental model is that SQL transformations happen in stages:

1. **From and join** produce candidate rows.
2. **Where** filters individual rows.
3. **Group by** partitions rows into groups.
4. **Having** filters groups after aggregation.
5. **Select** computes output expressions.
6. **Window functions** compute values across a set of related rows.
7. **Distinct** removes duplicate result rows.
8. **Order by** sorts the final result.
9. **Limit** restricts the number of rows returned.

The logical order is not necessarily the physical execution order. The optimizer may push filters down, reorder joins, or use an index to avoid a full scan. But the logical order is a reliable way to reason about semantics, especially when debugging a surprising result.

## 2.2 SQL statement categories

SQL statements are commonly grouped by purpose:

- **DDL (Data Definition Language):** `CREATE`, `ALTER`, `DROP`, `TRUNCATE` in some classifications. These define or change schema objects.
- **DML (Data Manipulation Language):** `INSERT`, `UPDATE`, `DELETE`, and sometimes `MERGE`. These change data.
- **DQL (Data Query Language):** `SELECT`. Strictly speaking, `SELECT` is a query language rather than a separate standard category, but the shorthand is common.
- **DCL (Data Control Language):** `GRANT`, `REVOKE`. These manage privileges.
- **TCL (Transaction Control Language):** `COMMIT`, `ROLLBACK`, `SAVEPOINT`. These manage transaction boundaries.

The categories are useful for conversation, but they are not hard physical boundaries. `TRUNCATE` changes data but is often classified as DDL because it is schema-adjacent and efficiently removes all rows. `SELECT` can call functions with side effects in some databases, blurring the line between query and modification. The classification is a vocabulary, not a law of nature.

## 2.3 The anatomy of a SELECT query

A basic query has this shape:

```sql
SELECT column_expression [AS alias], ...
FROM source [AS alias], ...
WHERE row_predicate
GROUP BY grouping_expression, ...
HAVING group_predicate
ORDER BY sort_expression [ASC|DESC], ...
LIMIT count OFFSET start;
```

The `FROM` clause identifies the source tables, views, subqueries, or table-valued functions. The `WHERE` clause filters rows before grouping. `GROUP BY` collapses rows into groups. `HAVING` filters those groups. `SELECT` computes the output columns. `ORDER BY` sorts the final result. `LIMIT` and `OFFSET` paginate it.

### Column aliases and their scope

An alias introduced in the `SELECT` list is commonly usable in `ORDER BY` and, in many databases, in `GROUP BY`; it is not generally usable in `WHERE` because the `WHERE` clause is logically evaluated before the output columns are computed. PostgreSQL allows output column names in some clauses, but relying on that behavior can make a query harder to move between databases. A clear query names expressions explicitly in the clauses where they matter.

### `DISTINCT` and duplicate rows

SQL tables are sets in the relational model, but SQL query results can contain duplicate rows unless `DISTINCT` is used. `SELECT name FROM customers` may return the same name many times if multiple customers share it. `SELECT DISTINCT name` collapses those duplicates. `DISTINCT` is applied after the `SELECT` expressions are computed, so `SELECT DISTINCT a, b` treats `(1, 2)` and `(1, 2)` as duplicates but `(1, 2)` and `(1, 3)` as different rows.

## 2.4 WHERE, GROUP BY, and HAVING

The difference between `WHERE` and `HAVING` is one of the most common interview topics. `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.

Suppose an orders table has individual order rows. To find customers whose total paid order value exceeds 10,000 cents:

```sql
SELECT customer_id, SUM(total_cents) AS total
FROM orders
WHERE status = 'paid'
GROUP BY customer_id
HAVING SUM(total_cents) > 10000;
```

The `WHERE` clause removes unpaid orders before they are summed. The `HAVING` clause removes customer groups whose paid total is too small. If you wrote `WHERE SUM(total_cents) > 10000`, the query would be invalid in most databases because aggregate functions are not available in row-level `WHERE` predicates. Conversely, `HAVING` is not simply a "more powerful WHERE"; it operates on a different level of aggregation.

A useful rule: **filter rows as early as possible**. Moving a selective predicate from `HAVING` to `WHERE` can reduce the amount of data that reaches the aggregation, although the optimizer may rewrite equivalent predicates. The logical distinction remains important for correctness.

### Aggregates and NULL

Aggregate functions such as `COUNT`, `SUM`, `AVG`, `MIN`, and `MAX` interact with `NULL` in ways that surprise many developers. In SQL, `NULL` means "unknown" or "no value," not zero. Most aggregate functions ignore null inputs:

- `COUNT(*)` counts rows, including rows with nulls.
- `COUNT(column)` counts non-null values in that column.
- `SUM`, `AVG`, `MIN`, and `MAX` generally ignore nulls.
- `SUM` of no non-null rows is null, not zero.
- `AVG` is the sum of non-null values divided by the number of non-null values, not the number of rows.

A query that expects `COALESCE(SUM(x), 0)` should use an explicit coalesce if the business meaning is "zero when there are no rows." This is a common source of reporting bugs: an empty group produces null, and downstream arithmetic propagates null.

## 2.5 Joins

A **join** combines rows from two relations based on a predicate. The choice of join type determines which unmatched rows survive.

### INNER JOIN

An inner join returns only rows that satisfy the join condition in both tables. If an order has no matching customer, it is excluded. If an order has multiple matching line items, each combination produces a row. The cardinality of the result can grow dramatically; a join is not automatically a one-to-one mapping.

### LEFT and RIGHT JOIN

A left outer join returns all rows from the left table, plus matching rows from the right table. When there is no match, the right-side columns are null. A right outer join is the mirror image. A full outer join returns all rows from both tables, with nulls where no match exists. PostgreSQL supports `FULL OUTER JOIN`; some database systems implement it through unions of left and right joins.

A common query pattern is to find rows with no match:

```sql
SELECT c.id
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.id
WHERE o.id IS NULL;
```

This returns customers who have never placed an order. The `LEFT JOIN` preserves all customers; the `WHERE o.id IS NULL` keeps only those whose join produced no order. Writing `WHERE o.id = NULL` does not work, because `NULL = NULL` is not true in SQL. The correct test is `IS NULL`.

### Self joins

A **self join** joins a table to itself. It is useful for hierarchical data:

```sql
SELECT e.name AS employee, m.name AS manager
FROM employees e
LEFT JOIN employees m ON e.manager_id = m.id;
```

The same table appears twice with different aliases. The join condition relates a row to another row in the same table. Self joins can also express comparisons such as "find pairs of rows where one value is greater than another," but the query should be written carefully to avoid unintended cross-product behavior.

### Cross joins

A **cross join** produces the Cartesian product: every row from the first relation paired with every row from the second. It is occasionally useful for generating a sequence or a grid, but a cross join in large tables can explode the result size. When a query joins two tables without a join condition, many databases treat it as an implicit cross join; that is rarely what the author intended. Explicit join conditions make intent clear.

## 2.6 Subqueries and CTEs

A **subquery** is a query nested inside another query. Subqueries can be scalar (returning one value), row-valued (returning one row), or table-valued (returning a set of rows). They can be used in the `FROM` clause, in `WHERE`, or in `SELECT`.

A **correlated subquery** references columns from the outer query. For example:

```sql
SELECT c.id, c.name
FROM customers c
WHERE EXISTS (
    SELECT 1
    FROM orders o
    WHERE o.customer_id = c.id
      AND o.created_at > c.created_at
);
```

The inner query is evaluated in the context of each outer customer row. Correlation is powerful, but a poorly written correlated subquery can execute many times. A join or a window function may be more efficient depending on the database and the data distribution.

A **common table expression (CTE)** introduces a named temporary result set:

```sql
WITH paid_orders AS (
    SELECT customer_id, SUM(total_cents) AS total
    FROM orders
    WHERE status = 'paid'
    GROUP BY customer_id
)
SELECT c.name, p.total
FROM customers c
JOIN paid_orders p ON p.customer_id = c.id
WHERE p.total > 10000;
```

The CTE improves readability by naming an intermediate result. In PostgreSQL, a CTE can be inlined or materialized depending on the query and version; `WITH ... MATERIALIZED` forces materialization when that is the desired behavior. A CTE is not necessarily a temporary table, and treating it as one can lead to performance surprises.

### EXISTS versus IN

`EXISTS` tests whether a subquery returns at least one row. `IN` tests whether a value appears in a subquery result. They often produce similar results, but they are not interchangeable in the presence of `NULL`:

- `x IN (1, 2, NULL)` is true for `x = 1` or `x = 2`, but `x = 3` evaluates to unknown rather than false because of the null.
- `NOT IN` with a nullable column can produce no rows at all, because the comparison may evaluate to unknown.
- `EXISTS` is often clearer for existence checks and avoids some null-related surprises.

A common interview question asks why `NOT IN` returns zero rows when the subquery contains a null. The answer is the three-valued logic of SQL: `NOT (x = NULL)` is not true, and `NOT UNKNOWN` is still unknown, so the row is not included.

## 2.7 UNION and UNION ALL

`UNION` combines the results of two queries and removes duplicate rows. `UNION ALL` combines them and preserves duplicates. `UNION` therefore has a deduplication cost; `UNION ALL` is usually cheaper when duplicates are impossible or acceptable.

The two queries must have compatible column counts and types. The column names of the result come from the first query. `UNION` operates on the entire row, not on one column: `UNION` removes rows that match across all selected columns. If two rows differ in any selected column, both remain.

## 2.8 Window functions

A **window function** computes a value across a set of rows related to the current row without collapsing those rows into a single group. The `OVER` clause defines the window: a partition, an ordering, and optionally a frame.

Three common ranking functions are `ROW_NUMBER()`, `RANK()`, and `DENSE_RANK()`:

```sql
SELECT
    customer_id,
    order_date,
    total_cents,
    ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY order_date) AS row_num,
    RANK()       OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS amount_rank,
    DENSE_RANK() OVER (PARTITION BY customer_id ORDER BY total_cents DESC) AS dense_amount_rank
FROM orders;
```

- `ROW_NUMBER()` assigns a unique sequential number within each partition, even if the ordering values tie. Ties are broken arbitrarily unless the ordering includes enough columns to make the order deterministic.
- `RANK()` gives tied rows the same rank and leaves gaps. If two rows tie for first, both get rank 1 and the next row gets rank 3.
- `DENSE_RANK()` gives tied rows the same rank but does not leave gaps. The next row after a tie for first gets rank 2.

Window functions are often used for "latest row per customer," "top N per group," running totals, and comparisons to a previous row. They differ from `GROUP BY` because `GROUP BY` reduces many rows to one row per group, while a window function preserves the individual rows and adds a computed column.

### A practical pattern: latest row per customer

Suppose you want the most recent order for each customer. One approach uses a window function:

```sql
WITH ranked AS (
    SELECT
        o.*,
        ROW_NUMBER() OVER (
            PARTITION BY o.customer_id
            ORDER BY o.created_at DESC, o.order_id DESC
        ) AS rn
    FROM orders o
)
SELECT *
FROM ranked
WHERE rn = 1;
```

The `PARTITION BY` resets the numbering for each customer; the `ORDER BY` defines recency; the tie-breaker `order_id` makes the choice deterministic. A correlated subquery can express the same idea, but the window-function version is often easier to read and can be more efficient because the database can sort or index once.

## 2.9 PostgreSQL-specific notes

PostgreSQL's SQL dialect supports `LIMIT`/`OFFSET`, `RETURNING` on data-modifying statements, `ON CONFLICT` for upsert behavior, `FILTER` clauses on aggregates, and rich window-function support. These features are useful, but they can obscure portability. A query that uses `ON CONFLICT` is not portable to every database; a query that uses standard joins and aggregates is easier to reason about across systems.

PostgreSQL treats `NULL` values as distinct for sorting by default, with `NULLS LAST` for ascending order and `NULLS FIRST` for descending order; this can be controlled explicitly. The planner may choose different plans as table statistics change, so `EXPLAIN ANALYZE` is the reliable way to inspect a particular execution rather than assuming a plan from the query text.

## 2.10 How to explain SQL in an interview

A concise answer might be:

> "SQL is declarative: I describe the rows I want, and the optimizer chooses an execution plan. `WHERE` filters individual rows before grouping; `GROUP BY` collapses rows into groups; `HAVING` filters those groups after aggregation. Joins combine relations, and the join type determines which unmatched rows survive. Subqueries and CTEs express intermediate results, while window functions compute values across related rows without collapsing them. The main semantic traps are `NULL` handling and the difference between `NOT IN` and `NOT EXISTS`."

If the interviewer asks for a query, state the logical result first, then write the SQL. For example, "I want one row per customer with their total paid spend" naturally leads to `GROUP BY customer_id` and `SUM(total_cents)`, with a `WHERE status = 'paid'` before the aggregation.

## 2.11 Common misconceptions

**"`WHERE` and `HAVING` are interchangeable."** They operate at different levels. `WHERE` filters rows; `HAVING` filters aggregated groups. Using an aggregate in `WHERE` is usually invalid.

**"A left join always returns more rows than an inner join."** A left join preserves left-side rows, but it can still produce multiple rows per left row if the right side has multiple matches. It may also produce fewer rows than an inner join in some query shapes because the join condition changes the matching behavior.

**"`NULL` equals zero or an empty string."** `NULL` is unknown; comparisons with it produce unknown, not true. Use `IS NULL` and `IS DISTINCT FROM` where appropriate.

**"`UNION` and `UNION ALL` differ only in performance."** They also differ in semantics: `UNION` removes duplicate rows, while `UNION ALL` preserves them.

**"`COUNT(*)` and `COUNT(column)` are the same."** `COUNT(*)` counts rows; `COUNT(column)` counts non-null values in that column.

**"`IN` is always equivalent to `EXISTS`."** They can differ with nulls, and performance characteristics vary by database and query shape.

**"`ROW_NUMBER()` and `RANK()` are interchangeable."** They handle ties differently: `ROW_NUMBER` gives unique numbers, `RANK` leaves gaps after ties, and `DENSE_RANK` does not.

**"`GROUP BY` preserves individual rows."** It reduces them. If you need both individual rows and aggregate values, use a window function or a join to an aggregated result.

## 2.12 Key takeaways

- SQL is declarative; the optimizer chooses the execution plan, so logical correctness and physical performance are separate questions.
- `WHERE` filters rows before grouping, `GROUP BY` forms groups, and `HAVING` filters groups after aggregation.
- Join types determine which unmatched rows survive; outer joins preserve one or both sides and use nulls for missing matches.
- Subqueries and CTEs express intermediate results; correlated subqueries reference the outer query.
- `EXISTS` and `NOT EXISTS` are often safer than `IN` and `NOT IN` when nulls are possible.
- Window functions compute across related rows without collapsing them; `ROW_NUMBER`, `RANK`, and `DENSE_RANK` differ in tie handling.
- SQL's three-valued logic and null semantics are a common source of subtle bugs; explicit `IS NULL` and `COALESCE` are part of the craft.

---

## Chapter 2 question bank

### Basic

**1. What does `SELECT` do?**

**Answer:** `SELECT` retrieves rows and computes output columns from one or more relations, optionally filtering, grouping, sorting, and limiting them.

**Plain-English explanation:** It is the query half of the database interface; you describe the shape of the result you want.

**Follow-up:** Is `SELECT` purely read-only?**

**Follow-up answer:** In principle, a query is a read operation, but SQL functions or extensions can have side effects. In normal relational usage, `SELECT` does not modify table data.

**2. What is the difference between `WHERE` and `HAVING`?**

**Answer:** `WHERE` filters individual rows before grouping; `HAVING` filters groups after aggregation.

**Plain-English explanation:** `WHERE` decides which rows enter the calculation; `HAVING` decides which calculated groups survive.

**Follow-up:** Can `HAVING` reference a column that is not in the `GROUP BY`?**

**Follow-up answer:** It can reference an aggregate over that column, but selecting a non-aggregated column not functionally dependent on the grouping columns is generally invalid or non-deterministic, depending on the database.

**3. What does `GROUP BY` do?**

**Answer:** `GROUP BY` partitions rows into groups with the same values in the specified expressions and collapses each group into one output row.

**Plain-English explanation:** It turns many detail rows into one summary row per group.

**Follow-up:** Does `GROUP BY` sort the result?**

**Follow-up answer:** No. Grouping does not guarantee output order. Add an `ORDER BY` clause if order matters.

**4. What is an aggregate function?**

**Answer:** An aggregate function computes a single value from a set of rows, such as `SUM`, `COUNT`, `AVG`, `MIN`, or `MAX`.

**Plain-English explanation:** It summarizes a group of values into one number or value.

**Follow-up:** What does `SUM` return for an empty set?**

**Follow-up answer:** In standard SQL, `SUM` over no rows is null, not zero. Use `COALESCE(SUM(x), 0)` if zero is the desired result.

**5. What is an inner join?**

**Answer:** An inner join returns rows from both tables that satisfy the join condition.

**Plain-English explanation:** Only matches survive; unmatched rows on either side are excluded.

**Follow-up:** Can an inner join produce more rows than the larger input table?**

**Follow-up answer:** Yes. If one row matches many rows on the other side, the join produces many output rows.

**6. What is a left outer join?**

**Answer:** A left outer join returns all rows from the left table and matching rows from the right table; unmatched right-side columns are null.

**Plain-English explanation:** The left table is preserved, even if there is no match on the right.

**Follow-up:** How do you find rows with no match using a left join?**

**Follow-up answer:** Filter on a nullable right-side column with `IS NULL`, such as `WHERE o.id IS NULL`.

**7. What is a self join?**

**Answer:** A self join joins a table to itself using different aliases, often to represent a relationship between two rows in the same table.

**Plain-English explanation:** It is useful for hierarchies, such as employees and their managers.

**Follow-up:** Why use aliases?**

**Follow-up answer:** Both copies of the table need distinct names in the query so the join condition and selected columns are unambiguous.

**8. What is a cross join?**

**Answer:** A cross join produces the Cartesian product of two relations: every row from the first paired with every row from the second.

**Plain-English explanation:** It is the "all combinations" join.

**Follow-up:** Why can a cross join be dangerous?**

**Follow-up answer:** The result size multiplies; large tables can produce an enormous result set and consume significant memory or time.

**9. What is a subquery?**

**Answer:** A subquery is a query nested inside another query, used as a value, a row, or a table expression.

**Plain-English explanation:** It is a way to compute an intermediate result inside a larger query.

**Follow-up:** What is a correlated subquery?**

**Follow-up answer:** A subquery that references columns from the outer query and is evaluated in the context of each outer row.

**10. What is a CTE?**

**Answer:** A common table expression is a named temporary result set introduced with `WITH`, which can be referenced by the following query.

**Plain-English explanation:** It gives a name to a subquery so the main query can read it as a table.

**Follow-up:** Is a CTE always materialized?**

**Follow-up answer:** No. The optimizer may inline it or materialize it depending on the database, version, and query. PostgreSQL allows explicit materialization hints.

### Intermediate

**11. Why can `WHERE SUM(x) > 10` be invalid?**

**Answer:** `WHERE` is evaluated before grouping, at which point individual rows exist but aggregate values do not. Aggregate predicates belong in `HAVING`.

**Plain-English explanation:** You cannot filter groups before the groups have been formed.

**Follow-up:** Can the optimizer rewrite an aggregate predicate into `WHERE`?**

**Follow-up answer:** In some cases it can push down predicates that are equivalent at the row level, but the logical distinction remains. An aggregate condition is not generally a row predicate.

**12. What happens to a `LEFT JOIN` when the right table has multiple matches?**

**Answer:** Each left row is duplicated once for each matching right row. The left row is not "preserved once"; it is preserved with all its matches.

**Plain-English explanation:** One customer with three orders produces three joined rows, not one row with a concatenated list.

**Follow-up:** How can you avoid duplicate left rows if you only need one summary?**

**Follow-up answer:** Aggregate the right side in a subquery or CTE before the join, or use a window function, depending on the desired result.

**13. Why does `WHERE o.id = NULL` not find nulls?**

**Answer:** SQL uses three-valued logic. A comparison with null is unknown, not true, so the row is not returned.

**Plain-English explanation:** `NULL` means "unknown"; asking whether it is equal to null is not a test that can succeed.

**Follow-up:** What is the correct way to test for null?**

**Follow-up answer:** Use `IS NULL`. For "not null," use `IS NOT NULL`. For comparisons that should be null-safe, some databases offer `IS DISTINCT FROM`.

**14. Explain the difference between `UNION` and `UNION ALL`.**

**Answer:** `UNION` combines results and removes duplicate rows; `UNION ALL` combines results and keeps duplicates.

**Plain-English explanation:** `UNION` adds a deduplication step; `UNION ALL` is the cheaper concatenation.

**Follow-up:** Does `UNION` deduplicate based on one column?**

**Follow-up answer:** No, it considers the entire row. Two rows are duplicates only if all selected columns match.

**15. What does `COUNT(*)` return?**

**Answer:** The number of rows in the result set, including rows with null values.

**Plain-English explanation:** It counts records, not non-null values in a particular column.

**Follow-up:** How is `COUNT(column)` different?**

**Follow-up answer:** `COUNT(column)` counts only rows where that column is non-null.

**16. Why can `NOT IN` behave unexpectedly with a nullable subquery?**

**Answer:** If the subquery returns a null, comparisons against that null produce unknown. A row that would otherwise be excluded may fail the `NOT IN` test because the predicate is not true.

**Plain-English explanation:** "Not in this list" becomes uncertain when the list contains an unknown value.

**Follow-up:** What is an alternative?**

**Follow-up answer:** `NOT EXISTS` with a correlated subquery, or a `LEFT JOIN ... WHERE right.id IS NULL` anti-join, often expresses the intent more clearly.

**17. What is a correlated subquery?**

**Answer:** A subquery that references a column from the outer query and is evaluated for each relevant outer row.

**Plain-English explanation:** The inner query cannot be fully understood until the outer row is known.

**Follow-up:** Why can correlation be expensive?**

**Follow-up answer:** It may execute repeatedly for many outer rows. The optimizer can sometimes decorrelate it into a join, but not always.

**18. What is the difference between `RANK()` and `DENSE_RANK()`?**

**Answer:** `RANK()` leaves gaps after ties; `DENSE_RANK()` does not. For example, ranks 1, 1, 3 under `RANK` become 1, 1, 2 under `DENSE_RANK`.

**Plain-English explanation:** Both give tied rows the same rank; they differ in how the next distinct value is numbered.

**Follow-up:** When would you use `DENSE_RANK()`?**

**Follow-up answer:** When you care about distinct rank levels, such as "top three distinct scores," rather than row positions.

**19. What is a window function?**

**Answer:** A function that computes a value across a set of rows related to the current row, defined by the `OVER` clause, without collapsing the rows.

**Plain-English explanation:** It lets you compare a row to its peers or compute a running total while keeping each row.

**Follow-up:** How does it differ from `GROUP BY`?**

**Follow-up answer:** `GROUP BY` reduces rows to one per group; a window function keeps all rows and adds a computed column.

**20. Why might a query use a self join to find missing relationships?**

**Answer:** A self join can compare rows within the same table, such as an employee to a manager, or find pairs that lack a corresponding row under some condition.

**Plain-English explanation:** The table contains both sides of the relationship, so joining it to itself can reveal structural gaps.

**Follow-up:** Is a self join always the best tool for hierarchy queries?**

**Follow-up answer:** Not necessarily. Recursive CTEs are often better for arbitrary-depth hierarchies; a self join is convenient for fixed-depth relationships such as one manager level.

### Advanced

**21. Can a window function appear in the WHERE clause?**

Usually no. Window functions are evaluated after the logical filtering and grouping stages, so `WHERE row_number() OVER (...) = 1` is not valid in most databases. The standard pattern is to put the window function in a subquery or CTE and filter the outer query on the computed column.

**Follow-up:** Why is that ordering necessary?**

**Follow-up answer:** `WHERE` must decide which rows enter the query before window functions can rank or aggregate them. Filtering on a window result would be circular: the window needs the full row set, but the filter would remove rows before the window is computed.

**22. Does GROUP BY guarantee the order of the result?**

No. Grouping is not a sorting operation. The database may produce groups in any order, and an `ORDER BY` clause is needed to guarantee output order. This is a common source of tests that pass on one database and fail on another.

**Follow-up:** Can GROUP BY use an alias defined in SELECT?**

**Follow-up answer:** Some databases allow output aliases in `GROUP BY`; others do not. It is a portability risk. Writing the underlying expression explicitly is usually clearer and works across systems.

**23. Why can DISTINCT and ORDER BY interact surprisingly?**

`DISTINCT` removes duplicate result rows after `SELECT` expressions are computed, while `ORDER BY` sorts the final result. In some databases, an ordering expression must appear in the select list when `DISTINCT` is used, because the database cannot order by a value that is not part of the distinct result. This can force you to include an extra column or use a subquery.

**Follow-up:** Is that a correctness issue or a portability issue?**

**Follow-up answer:** Both. The query may be valid in one system and rejected in another; even if accepted, the intended ordering may be unclear. A subquery that computes the ordered result and then applies `DISTINCT` often makes the semantics explicit.

**24. Is a correlated subquery always slower than an equivalent join?**

No. A correlated subquery can be efficient when the optimizer decorrelates it into a join or when the outer result set is small and the subquery uses an index. The performance depends on cardinality, indexes, and the database's optimizer. A join is not automatically faster; it may be clearer or more efficient for a particular shape, but it can also produce more rows or require a distinct operation.

**Follow-up:** When might a correlated subquery be preferable?**

**Follow-up answer:** When the logic is naturally per-row, such as comparing a row to the latest related row, and the optimizer handles it well. A window function or a lateral join may be clearer in some cases, but the correlated form is not inherently wrong.

**25. Can `WHERE` reference a column alias defined in `SELECT`?**

Generally no. `WHERE` is logically evaluated before the output columns are computed, so the alias is not in scope. Some databases offer extensions, but relying on them reduces portability. Repeat the expression in `WHERE` or wrap the query in a subquery/CTE and filter the outer query.
