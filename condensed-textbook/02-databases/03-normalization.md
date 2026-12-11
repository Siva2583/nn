# Chapter 3 — Normalization

Normalization is the discipline of splitting data so that each fact is stored once. The payoff is fewer update anomalies; the cost is more joins. Knowing where to stop matters as much as knowing the forms.

## The mechanism

An **update anomaly** appears when the same fact is stored in several places: changing it in one row and not the others produces inconsistency. A **deletion anomaly** appears when deleting one fact accidentally removes another. A **insertion anomaly** appears when a new fact cannot be recorded without a related fact that does not yet exist.

The forms are defined by functional dependencies. A dependency `X → Y` means: for any two rows with equal values in X, Y must also be equal.

- **1NF** — every column holds a single atomic value; no repeating groups or arrays of values in one cell.
- **2NF** — in 1NF, and every non-key column depends on the *whole* candidate key, not part of it.
- **3NF** — in 2NF, and no non-key column depends on another non-key column (no transitive dependencies).
- **BCNF** — for every nontrivial dependency `X → Y`, X is a superkey. BCNF is stricter than 3NF and removes the remaining anomalies involving overlapping candidate keys.

## A running example

Start with an order table that stores customer details and multiple line items per order:

| order_id | customer_name | customer_city | product | qty | unit_price |
| --- | --- | --- | --- | --- | --- |
| 1001 | Ada | London | Keyboard | 1 | 80 |
| 1001 | Ada | London | Mouse | 2 | 20 |

**1NF** fails: `product` and `qty` repeat within one row's meaning. Split line items into their own relation:

- `orders(order_id, customer_id)`
- `order_lines(order_id, product_id, qty, unit_price)`

**2NF** now matters in `order_lines`: its key is `(order_id, product_id)`; `qty` and `unit_price` depend on the whole key, so no partial dependency remains. If `unit_price` were stored per order rather than per product, it would depend only on `order_id` — a partial dependency — and would move to a price snapshot table.

**3NF** requires removing transitive dependencies. If `customers(customer_id, name, city, region)` stores `city → region`, then `region` depends on `city`, not directly on the key. Split into `customers` and `regions`, or accept the small redundancy deliberately.

**BCNF** catches cases where overlapping candidate keys create anomalies that 3NF tolerates — for example, a relation where two different column pairs each uniquely identify rows, and a dependency from one pair's member into another's. The test is mechanical: list every nontrivial dependency and check whether its left side is a superkey.

## Where it breaks

Normalization is not free. Every split adds a join, and joins cost latency and planner complexity. Many production schemas are deliberately denormalized — a `total` column on `orders` avoids summing line items on every read — provided the derived value is maintained transactionally or reconciled. The rule is not "always normalize"; it is "know which redundancy you are accepting and who keeps it correct."

## Interview answer

"Normalization removes redundancy that causes update, delete, and insert anomalies. The forms are cumulative: 1NF eliminates repeating groups, 2NF removes partial dependencies on a composite key, 3NF removes transitive dependencies, and BCNF tightens the rule so every determinant is a superkey. In practice I normalize the write model to a stable shape and then denormalize selectively for read paths, treating derived columns as cached values with an explicit maintenance rule."

## Traps

- **"BCNF is always the target."** It can require joins that hurt read performance; 3NF is often the practical compromise.
- **"Normalization is free."** Every split adds join cost and query complexity.
- **"A unique constraint is the same as normalization."** Uniqueness prevents duplicates; normalization prevents inconsistent redundancy.

## Key terms

- **Functional dependency** — a constraint that equal X values imply equal Y values.
- **Partial dependency** — dependency on part of a composite key.
- **Transitive dependency** — dependency through an intermediate non-key column.
- **Denormalization** — deliberate redundancy for read performance.

## Questions

**1. What anomaly does 2NF remove that 1NF does not?** — Partial dependencies: a non-key column depending on part of a composite key, which lets one fact be stored inconsistently across rows.

*Follow-up:* Give an example — storing `order_total` in a line-item table keyed by `(order_id, product_id)`; the total repeats per line and can drift.

**2. Is a table in 3NF automatically in BCNF?** — No; BCNF is stricter, and relations with overlapping candidate keys can satisfy 3NF while violating BCNF.

*Follow-up:* Does that always cause a problem? — It permits anomalies in edge cases; many schemas accept the risk.

**3. When would you deliberately denormalize?** — When a read path joins several tables on every request and the join dominates latency, and the derived value can be maintained reliably.

*Follow-up:* How do you keep it correct? — Compute it in the same transaction, or rebuild it asynchronously with reconciliation.

**4. What is the difference between redundancy and repetition?** — Repetition is accidental duplication that drifts; redundancy can be deliberate and controlled, with a rule that keeps copies consistent.

*Follow-up:* Give an example of controlled redundancy — a materialized view refreshed on a schedule.