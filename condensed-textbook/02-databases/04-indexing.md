# Chapter 4 — Indexing and Query Execution

An index is a secondary data structure that turns a full scan into a search. The cost is paid on every write, so the real skill is choosing indexes that match the queries you actually run.

## The mechanism

A **B+ tree** stores keys in internal nodes and leaves, with all values in the leaf level linked in order. Search is O(log n) comparisons; range scans walk the leaves sequentially. The fan-out is high because internal nodes hold only keys and child pointers, which keeps tree height small even for billions of rows.

A **clustered index** determines the physical order of rows in the table; there can be only one per table in most engines. A **non-clustered index** stores the indexed keys plus a pointer to the row (or to the clustered key). Range queries benefit enormously from a clustered index on the range column, because matching rows are physically adjacent.

A **composite index** on `(a, b)` supports lookups on `a`, and on `(a, b)` together, but not on `b` alone — the **leftmost-prefix rule**. Order matters: `(a, b)` and `(b, a)` are different indexes with different query coverage.

A **covering index** contains every column a query needs, so the engine can answer from the index alone without touching the table. A **partial index** covers only rows matching a predicate (e.g., `WHERE status = 'active'`), which keeps it small and the writes cheap for inactive rows.

## Reading the plan

`EXPLAIN ANALYZE` shows the chosen access path and measured timing. Look for: the scan type (sequential vs. index), the estimated versus actual row counts (large divergence usually means stale statistics), join order and algorithm, and whether an index-only scan avoids heap fetches. A sequential scan is not automatically wrong — for a query returning most of the table, it is often faster than many random index lookups.

## Where it breaks

Indexes fail silently in several ways. A function applied to the indexed column (`WHERE lower(email) = ...`) prevents normal index use unless an expression index exists. Leading wildcards (`LIKE '%term'`) defeat B-tree lookups. A composite index whose first column is rarely selective may be useless for the second column. And too many indexes slow inserts and consume write-ahead-log bandwidth, which is a real cost in high-write systems.

## Interview answer

"An index is a separate structure that maps key values to row locations, usually a B+ tree, giving logarithmic lookup and efficient range scans. A clustered index defines physical row order and permits only one per table; non-clustered indexes add a pointer layer. Composite indexes follow the leftmost-prefix rule, so column order is a design decision, not a detail. Covering indexes let a query avoid the heap entirely, and partial indexes keep write costs down by indexing only a subset of rows. The trade-off is symmetric: every index accelerates some reads and taxes every insert, update, and delete."

## Traps

- **"More indexes means faster queries."** They slow writes and can mislead the planner if statistics are stale.
- **"The index is always used."** Predicates that wrap the indexed expression, leading wildcards, or low selectivity can make the planner prefer a scan.
- **"A clustered index is just a bigger index."** It changes row order and therefore the table's storage layout.

## Key terms

- **B+ tree** — balanced search tree with all values in linked leaves.
- **Clustered index** — index that defines physical row order.
- **Covering index** — index containing all columns a query needs.
- **Leftmost prefix** — the rule governing which composite-index columns can be used alone.

## Questions

**1. Given an index on `(status, created_at)`, which queries can use it?** — Queries filtering on `status`, or on `status` plus `created_at`, or ordering by `created_at` within one status. A query filtering only on `created_at` cannot use it efficiently.

*Follow-up:* How would you fix that? — Add a separate index on `created_at`, or a partial index if the query targets a known subset.

**2. Why can a sequential scan beat an index?** — For a large fraction of rows, random heap fetches cost more than reading pages in order.

*Follow-up:* How does the planner decide? — Estimated selectivity from statistics; stale statistics produce bad choices.

**3. What is a covering index?** — One whose key and included columns satisfy the entire query, so no heap access is needed.

*Follow-up:* What is the cost? — Wider index entries, larger structures, and extra write amplification.

**4. Why does `WHERE lower(email) = 'a@b.com'` miss the index?** — The indexed expression is `email`, and the function wraps it, so the stored values cannot be compared directly.

*Follow-up:* What are the options? — An expression index, or a normalized lowercase column.