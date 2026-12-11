# Chapter 2 — SQL: Declarative Queries

SQL describes *what* result you want; the planner decides *how* to produce it. Most interview errors come from reasoning about syntax while ignoring the execution model.

## The mechanism

Statements fall into five families: **DDL** (`CREATE`, `ALTER`, `DROP`) defines structure; **DML** (`INSERT`, `UPDATE`, `DELETE`) changes data; **DQL** (`SELECT`) reads; **DCL** (`GRANT`, `REVOKE`) controls access; **TCL** (`COMMIT`, `ROLLBACK`, `SAVEPOINT`) manages transactions.

A `SELECT` is evaluated roughly in this order: `FROM`/`JOIN` builds row sources, `WHERE` filters, `GROUP BY` collapses rows, `HAVING` filters groups, `SELECT` computes outputs, `DISTINCT` removes duplicates, `ORDER BY` sorts, and `LIMIT` truncates. That order is why an aggregate alias cannot appear in `WHERE` — the alias does not exist yet — but can appear in `ORDER BY`.

**Joins** combine relations on a predicate. An inner join keeps only matching rows; a left outer join keeps all left rows and fills unmatched right columns with `NULL`; a self-join compares a relation to itself, which is how hierarchies (employee → manager) are queried. Join order and algorithm (nested loop, hash, merge) are planner decisions, not syntax.

**Subqueries** can be scalar (`SELECT (SELECT MAX(x) ...)`), existential (`WHERE EXISTS (...)`), or set-valued (`IN`, `ANY`). A correlated subquery runs once per outer row; an uncorrelated one runs once and can be evaluated independently. `EXISTS` is often preferred for existence checks because it can short-circuit.

**Common table expressions** name a subquery for readability and reuse:

```sql
WITH recent AS (
  SELECT customer_id, SUM(total) AS spend
  FROM orders WHERE created_at >= now() - interval '30 days'
  GROUP BY customer_id
)
SELECT c.name, r.spend
FROM customers c JOIN recent r ON r.customer_id = c.id
ORDER BY r.spend DESC;
```

**Window functions** compute across a set of rows related to the current row without collapsing them. `ROW_NUMBER()` numbers rows; `RANK()` leaves gaps on ties; `SUM(x) OVER (PARTITION BY k ORDER BY t)` is a running total per partition. They replace self-joins for running totals and ranking, and they are evaluated after grouping but before `ORDER BY`.

## Where it breaks

`NULL` propagates through comparisons: `NULL = NULL` is unknown, not true. That breaks `NOT IN` when the subquery contains `NULL`, and it makes `GROUP BY` treat all nulls as one group. `DISTINCT` combined with `ORDER BY` on an unprojected column is a frequent portability trap. And `UPDATE ... FROM` joins silently affect rows you did not intend when the join is not unique.

## Interview answer

"SQL is declarative: I specify the shape of the result and the engine chooses the plan. A query is logically processed from sources through filtering and grouping to projection and ordering, which is why aliases behave differently in `WHERE` and `ORDER BY`. Joins combine relations on a predicate; outer joins preserve unmatched rows with nulls. Subqueries express existence or scalar comparison, and CTEs make multi-step logic readable. Window functions compute running totals and rankings without collapsing rows, which is the cleanest replacement for self-joins. The engine's planner decides between nested-loop, hash, and merge joins, so the same query can be fast or slow depending on statistics and indexes."

## Traps

- **"SQL executes top to bottom."** Logical order differs from written order; `WHERE` applies before `SELECT` expressions.
- **"`NULL` equals `NULL`."** It yields unknown, which changes join and filter results.
- **"A subquery in `IN` is always safe."** A `NULL` in the subquery list makes the whole predicate unknown.

## Key terms

- **Predicate pushdown** — filtering early to reduce rows.
- **Correlated subquery** — a subquery referencing outer columns.
- **CTE** — named temporary result set scoped to one statement.
- **Window frame** — the row range a window function aggregates over.

## Questions

**1. Why can an alias be used in `ORDER BY` but not `WHERE`?** — `ORDER BY` is evaluated after projection; `WHERE` is evaluated before it.

*Follow-up:* Does that hold in every database? — Mostly, though some engines relax it; relying on it is portable and clearer.

**2. When is `EXISTS` preferable to `IN`?** — When the subquery may contain nulls or when only existence matters; `EXISTS` can stop at the first match.

*Follow-up:* When is `IN` clearer? — When the comparison set is genuinely a small, null-free list.

**3. What does `ROW_NUMBER()` add over `GROUP BY`?** — It distinguishes rows within a group, enabling "top N per group" queries that grouping alone cannot express.

*Follow-up:* How would you get the top three orders per customer? — `ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY total DESC) <= 3`.

**4. Why is `NOT IN` dangerous with nullable columns?** — A null in the list makes every comparison unknown, so the predicate matches nothing.

*Follow-up:* What should you use instead? — `NOT EXISTS` with a proper join predicate.

**5. What is the difference between `WHERE` and `HAVING`?** — `WHERE` filters rows before grouping; `HAVING` filters groups after aggregation.