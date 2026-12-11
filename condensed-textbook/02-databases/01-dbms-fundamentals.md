# Chapter 1 — The Relational Model

A relational database is a disciplined way to store facts so that queries stay correct as data grows. The discipline comes from keys and constraints, not from the SQL syntax.

## The mechanism

A **relation** is a table: a set of rows with a fixed set of typed columns. Rows are unordered and unique; columns have domains (allowed values). The model's power comes from **keys**. A **superkey** is any column set that uniquely identifies a row. A **candidate key** is a minimal superkey. The **primary key** is the candidate key chosen for identification; **foreign keys** enforce that references point at existing rows.

Constraints turn intent into enforcement. `NOT NULL` prevents missing values; `CHECK` restricts a domain; `UNIQUE` prevents duplicates; `FOREIGN KEY` prevents orphaned references; `DEFAULT` removes decision noise. The database enforces these on every write, which matters because application code changes far more often than the schema does.

Architecturally, a DBMS sits between clients and storage. The **buffer pool** caches hot pages; the **log** records changes for recovery; the **query planner** chooses an execution strategy; the **transaction manager** coordinates concurrency and durability. Understanding that split explains most performance questions: a slow query is usually a planner or index problem, while a slow commit is usually a log or durability problem.

## Where it breaks

Treating a database as a file with SQL on top produces duplicated data, inconsistent updates, and no way to recover from a partial write. The opposite failure — over-normalizing into dozens of narrow tables — makes simple reads join-heavy and pushes work into application code. Both are schema decisions, not SQL problems.

## Interview answer

"A relational database stores facts as tuples in relations and enforces integrity with keys and constraints. The primary key identifies a row; foreign keys preserve referential integrity; check constraints encode domain rules that the database enforces on every write. Behind the SQL, the engine has a buffer pool for cached pages, a write-ahead log for recovery, a planner that chooses an access path, and a transaction manager that coordinates concurrent readers and writers. The value is not query convenience — it is that correctness rules live in one place and are enforced consistently."

## Traps

- **"A primary key is always an auto-increment integer."** It is a surrogate choice; natural keys are often better where stable.
- **"NULL is just a missing value."** It makes comparisons unknown, which breaks `NOT IN` and uniqueness semantics in ways that surprise people.
- **"Indexes are free speed."** They accelerate reads and tax every write.

## Key terms

- **Superkey / candidate key / primary key** — uniqueness at increasing levels of minimality and intent.
- **Foreign key** — a constraint linking one relation to another.
- **Buffer pool** — cached data pages that avoid disk reads.
- **Write-ahead logging** — log records written before the corresponding data page.

## Questions

**1. Why is a superkey not sufficient as a primary key?** — It may be larger than necessary (e.g., name plus address plus birthdate); a minimal key keeps indexes and references lean.

*Follow-up:* Can a table have two candidate keys? — Yes; one is chosen as primary, the others can be declared `UNIQUE`.

**2. What does referential integrity prevent?** — Rows that point at nonexistent parents, which otherwise produce dangling references and silent data loss in joins.

*Follow-up:* What happens on delete of a referenced row? — Either the delete is rejected, or the `ON DELETE` action (cascade or set null) applies.

**3. Why does the DBMS enforce constraints rather than the application?** — Applications change; the schema is the stable contract. Enforcement at the storage layer also covers bulk loads and multiple services writing to the same tables.

*Follow-up:* What is the cost? — Write overhead and migration work when constraints must change.

**4. What is a buffer pool miss?** — The requested page is not cached, so the engine reads it from disk — the dominant cost in read-heavy workloads.

*Follow-up:* How is it reduced? — Better indexes, larger cache, or queries that touch fewer pages.