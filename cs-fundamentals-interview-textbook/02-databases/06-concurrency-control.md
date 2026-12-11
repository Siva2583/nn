# Chapter 6 — Concurrency Control and Isolation

## 6.1 Why concurrency creates anomalies

A database runs many transactions at once. Concurrency is essential for throughput: if every transaction had to wait for all others to finish, the database would serialize all work and waste most of its capacity. But interleaving transactions can expose intermediate states that no single-threaded execution would produce. The goal of concurrency control is to get the benefits of overlap without allowing those intermediate states to violate the application's correctness expectations.

The anomalies in this chapter are not implementation bugs. They are logical consequences of allowing transactions to interleave. Different isolation levels deliberately permit different subsets of them. Understanding the anomalies is more useful than memorizing the names, because it lets you reason about a new workload.

### A running example

Consider a bank account with a balance of 100. Transaction T1 transfers 30 to another account. Transaction T2 reads the balance. Depending on when T2's read occurs relative to T1's uncommitted update and commit, T2 may see 100, 70, or an intermediate state. The database's isolation level determines which of those outcomes is allowed.

### Dirty reads

A **dirty read** occurs when a transaction reads data written by another transaction that has not yet committed. If the writer rolls back, the reader has acted on data that never officially existed. Dirty reads are the most intuitively dangerous anomaly because the reader can make decisions based on a state that the database ultimately discards. A banking application might approve a loan based on a balance that was temporarily inflated by an uncommitted transfer.

### Non-repeatable reads

A **non-repeatable read** occurs when a transaction reads the same row twice and gets different values because another transaction committed a change between the reads. The row is not "non-repeatable" because the first read was wrong; it is non-repeatable because the value changed underneath a transaction that expected a stable view. A report that reads a row, performs some computation, and then reads the same row again can produce an internally inconsistent result.

### Phantom reads

A **phantom read** occurs when a transaction runs a query twice with the same predicate and gets a different set of rows because another transaction inserted or deleted matching rows. The name comes from the new rows appearing like phantoms. A phantom is not the same as a non-repeatable read: the previously read rows may be unchanged, while the result set grows or shrinks. An inventory report that counts available items twice can see a new order appear between the two counts.

### Lost updates

A **lost update** occurs when two transactions read the same value, both compute a new value, and the second write overwrites the first. The final state reflects one update but not the other. Lost updates are not one of the four classic SQL anomalies, but they are a common and important concurrency bug. Consider two threads incrementing a counter by reading and writing it manually; one increment disappears. An atomic `UPDATE ... SET count = count + 1` avoids the lost update, while a read-modify-write sequence in application code may not.

### Write skew

**Write skew** is a subtler anomaly that appears under snapshot isolation. Two transactions read overlapping data, each decides to write a different row based on what it observed, and their combined writes violate an invariant that neither transaction violated alone. A classic example is a hospital on-call schedule: two doctors each check that at least one other doctor is on call, then both go off call. Each transaction's decision was reasonable given the snapshot, but the result leaves no doctor on call. Write skew is not prevented by row-level locking alone, because the transactions may not write the same rows.

## 6.2 The SQL isolation levels

The SQL standard defines four isolation levels, ordered from weakest to strongest:

| Level | Dirty read | Non-repeatable read | Phantom read | Typical implementation |
|---|---|---|---|---|
| Read Uncommitted | Possible | Possible | Possible | Rarely implemented literally |
| Read Committed | Not possible | Possible | Possible | Statement-level snapshots; row locks for writes |
| Repeatable Read | Not possible | Not possible | Possible (standard) | Transaction-level snapshot or stronger locking |
| Serializable | Not possible | Not possible | Not possible | Serializable snapshot isolation, two-phase locking, or equivalent |

The table is a summary, not a contract that every database implements identically. PostgreSQL, for example, treats `READ UNCOMMITTED` as `READ COMMITTED`; its `REPEATABLE READ` is snapshot isolation and prevents phantoms in practice, but it is not fully serializable and can allow write skew. The standard's labels describe guarantees; the implementation determines the exact behavior.

### Read Uncommitted

`READ UNCOMMITTED` permits dirty reads. A transaction can see another transaction's uncommitted changes. This level is rarely useful in an application because decisions based on data that may disappear are dangerous. Some databases implement it by allowing dirty reads; others simply map it to a stronger level. PostgreSQL maps it to `READ COMMITTED`, so an interview answer that says "PostgreSQL allows dirty reads at READ UNCOMMITTED" would be wrong.

### Read Committed

`READ COMMITTED` is the default in PostgreSQL and many other databases. It prevents dirty reads: a transaction sees only committed data. However, each statement generally sees a snapshot taken at the start of that statement, so a second read in the same transaction can observe changes committed after the first read. Non-repeatable reads and phantom reads are possible. This is the isolation level most applications use by default because it is simple and permits reasonable concurrency.

A subtlety: in PostgreSQL's `READ COMMITTED`, an `UPDATE` that encounters a row modified by a concurrent transaction waits for that transaction, then re-evaluates the update against the latest committed version. The behavior is not simply "read a snapshot and overwrite"; the engine handles the conflict. A read-then-write sequence in application code is still vulnerable to lost updates unless it uses a conditional update or locking.

### Repeatable Read

`REPEATABLE READ` gives a transaction a stable snapshot for its reads. Once a transaction reads a row, subsequent reads in the same transaction see the same version, even if another transaction commits a change. This prevents non-repeatable reads. In the SQL standard, phantom reads may still be possible because the snapshot may not cover newly inserted rows. In PostgreSQL, `REPEATABLE READ` uses snapshot isolation: the transaction sees a consistent snapshot, and phantoms are generally prevented as well. But the level is not fully serializable; write skew remains possible, and concurrent updates can cause a serialization error.

The PostgreSQL behavior is worth stating precisely: a `REPEATABLE READ` transaction that attempts to update a row changed since the snapshot may receive an error such as `could not serialize access due to concurrent update`. The application must roll back and retry. This is a deliberate trade-off: instead of blocking indefinitely, the database aborts the transaction to preserve the snapshot's consistency.

### Serializable

`SERIALIZABLE` is the strongest standard level. It guarantees that the outcome of concurrent transactions is equivalent to some serial execution, as if each transaction had run alone in some order. It prevents dirty reads, non-repeatable reads, phantoms, lost updates, and write skew. Implementations differ: some use strict two-phase locking; others use serializable snapshot isolation, which detects dangerous read-write dependencies and aborts one transaction when a conflict is found.

PostgreSQL's `SERIALIZABLE` uses serializable snapshot isolation. It does not necessarily block every conflicting transaction; instead, it may abort one with a serialization failure. The application must be prepared to retry. Serializable isolation can be more expensive in concurrency and requires careful transaction design, but it is the right choice when invariants depend on multiple rows or on the absence of newly inserted rows.

## 6.3 Transaction timelines

Timelines make the anomalies concrete. Each row represents a transaction's action; time flows downward.

### Dirty read

```text
T1: BEGIN
T1: UPDATE accounts SET balance = 50 WHERE id = 1;  -- 100 -> 50
T2: BEGIN
T2: SELECT balance FROM accounts WHERE id = 1;      -- reads 50
T1: ROLLBACK                                          -- 50 never existed
T2: COMMIT                                            -- T2 acted on 50
```

At `READ COMMITTED` or higher, T2 would not see 50; it would see 100 or wait. At `READ UNCOMMITTED`, the dirty read is possible.

### Non-repeatable read

```text
T1: BEGIN
T1: SELECT balance FROM accounts WHERE id = 1;      -- 100
T2: BEGIN
T2: UPDATE accounts SET balance = 120 WHERE id = 1;
T2: COMMIT
T1: SELECT balance FROM accounts WHERE id = 1;      -- 120
T1: COMMIT
```

Under `READ COMMITTED`, T1's second read sees 120. Under `REPEATABLE READ`, T1 sees 100 both times because both reads use the same snapshot.

### Phantom read

```text
T1: BEGIN
T1: SELECT COUNT(*) FROM orders WHERE status = 'new'; -- 5
T2: BEGIN
T2: INSERT INTO orders (status) VALUES ('new');
T2: COMMIT
T1: SELECT COUNT(*) FROM orders WHERE status = 'new'; -- 6
T1: COMMIT
```

The count changes because a new matching row appeared. Under `READ COMMITTED`, this is possible. Under PostgreSQL's `REPEATABLE READ`, the snapshot prevents the new row from appearing; under `SERIALIZABLE`, the transaction's outcome is still guaranteed to be serializable.

### Lost update

```text
T1: BEGIN
T1: SELECT balance FROM accounts WHERE id = 1;      -- 100
T2: BEGIN
T2: SELECT balance FROM accounts WHERE id = 1;      -- 100
T1: UPDATE accounts SET balance = 110 WHERE id = 1;
T1: COMMIT
T2: UPDATE accounts SET balance = 120 WHERE id = 1;
T2: COMMIT
```

T2's write is based on 100 and overwrites T1's increment. At `READ COMMITTED`, this can happen if the application performs the read and write as separate steps. An atomic `UPDATE accounts SET balance = balance + 10` avoids the lost update because the database performs the read-modify-write as one statement. A `SELECT ... FOR UPDATE` can also serialize the two transactions by locking the row.

### Write skew

```text
Initial state: Alice and Bob are both on call.

T1: BEGIN
T1: SELECT COUNT(*) FROM doctors WHERE on_call = true; -- 2
T1: UPDATE doctors SET on_call = false WHERE name = 'Alice';
T1: COMMIT

T2: BEGIN
T2: SELECT COUNT(*) FROM doctors WHERE on_call = true; -- 2
T2: UPDATE doctors SET on_call = false WHERE name = 'Bob';
T2: COMMIT
```

Both transactions observed two doctors on call and each removed one. The final state has zero doctors on call, violating the invariant "at least one doctor must be on call." Under snapshot isolation, both can commit because they wrote different rows. Under serializable isolation, one transaction would be aborted because the combined effect is not serializable.

## 6.4 PostgreSQL's concurrency behavior

PostgreSQL uses **multi-version concurrency control (MVCC)**. When a row is updated, PostgreSQL does not overwrite the old version in place. It creates a new version of the row and marks the old version as superseded. A transaction sees the version that was committed and visible according to its snapshot. Readers therefore do not block writers, and writers do not block readers. This is a major reason PostgreSQL can sustain high read concurrency.

MVCC is not the same as "no locking." Writers still need locks to coordinate updates to the same row. If two transactions try to update the same row, one waits for the other. The wait is row-level, not a global database lock. MVCC also leaves old row versions behind; a maintenance process called vacuum reclaims space from versions that are no longer visible to any active transaction. Long-running transactions can prevent vacuum from cleaning old versions, which can cause table bloat.

### Row-level locks

PostgreSQL provides explicit row-level locking through clauses such as:

```sql
SELECT *
FROM accounts
WHERE id = 1
FOR UPDATE;
```

`FOR UPDATE` locks the selected rows and prevents other transactions from updating or deleting them until the current transaction ends. Variants such as `FOR NO KEY UPDATE` and `FOR SHARE` use different lock strengths. Row-level locks are useful for read-modify-write sequences where the application needs to prevent another transaction from changing the row between its read and its write.

A plain `SELECT` in PostgreSQL does not take an exclusive row lock. It takes no conflicting lock that would block a writer, which is part of MVCC's design. If you need to serialize a critical section around a row, you must request a lock explicitly or use a conditional update.

### Table-level locks

PostgreSQL also supports explicit table-level locks (`LOCK TABLE ... IN ... MODE`). These can prevent concurrent schema changes or coordinate bulk operations, but they are coarse-grained and easy to misuse. A table-level lock can block many unrelated queries. In most application code, row-level locking or transactional constraints are preferable; table locks are more common in maintenance operations and migration scripts.

### Deadlocks

A deadlock occurs when two or more transactions wait for locks held by each other in a cycle. PostgreSQL detects deadlocks using a timeout-based mechanism: after a configured period, it checks for a cycle and aborts one of the transactions with a deadlock error. The application should retry the aborted transaction. Deadlocks are often a symptom of inconsistent lock ordering; acquiring rows in a deterministic order reduces the chance of a cycle.

## 6.5 Pessimistic and optimistic concurrency control

**Pessimistic concurrency control** assumes conflicts are likely and prevents them by locking. A transaction that wants to update a row acquires a lock before reading or writing it. Other transactions wait. Pessimistic locking is straightforward to reason about and can provide strong guarantees, but it reduces concurrency and can create deadlocks. It is often appropriate for high-contention counters, inventory updates, or financial operations where waiting is preferable to aborting.

**Optimistic concurrency control** assumes conflicts are rare and detects them at commit time. The transaction reads a row, computes a change, and attempts to write it with a condition such as `WHERE version = 7`. If another transaction changed the row in the meantime, the update affects zero rows, and the application retries. Optimistic control avoids long-held locks and scales well under low contention, but it can cause repeated retries under high contention. It is not a free lunch: the application must handle the conflict path.

MVCC is a storage and visibility mechanism; optimistic locking is a conflict-resolution strategy. A database can use MVCC for reads and still use pessimistic row locks for writes. A Java application can implement optimistic concurrency with a version column even when PostgreSQL is using MVCC internally. The terms are related but not interchangeable.

## 6.6 Choosing an isolation level

The right isolation level depends on the invariants the application must preserve and the cost of retries or blocking.

- **`READ COMMITTED`** is a reasonable default for many web applications. It prevents dirty reads and allows good concurrency. The application must handle non-repeatable reads and lost updates where relevant.
- **`REPEATABLE READ`** is useful when a transaction must read a stable snapshot across multiple statements, such as a report that computes several related values. In PostgreSQL, it also prevents many phantom-like effects, but it is not fully serializable.
- **`SERIALIZABLE`** is appropriate when the application relies on an invariant that spans multiple rows or queries, such as "at least one doctor remains on call" or "the sum of account balances is unchanged." The application must be designed to retry serialization failures.

A practical approach is to start with the default, identify actual anomalies through tests or production incidents, and raise isolation only where needed. Raising isolation globally can increase blocking, aborts, and latency. A targeted serializable transaction for a critical workflow is often better than weakening correctness everywhere.

## 6.7 How to explain concurrency control in an interview

A concise answer might be:

> "Concurrency control protects correctness when transactions overlap. The classic anomalies are dirty reads, non-repeatable reads, and phantoms; lost updates and write skew are also important. Isolation levels trade consistency for concurrency: read committed prevents dirty reads but allows later statements to see new commits, repeatable read gives a stable snapshot, and serializable guarantees an equivalent serial execution. PostgreSQL implements MVCC so readers and writers generally do not block each other, while explicit row locks handle read-modify-write conflicts. Serializable transactions may be aborted and retried rather than blocked indefinitely."

If the interviewer asks why MVCC does not eliminate all locking, explain that writers still need to coordinate updates to the same row, and transactions that need a stable read-modify-write sequence may need explicit locks or conditional updates.

## 6.8 Common misconceptions

**"MVCC means there are no locks."** MVCC reduces reader-writer blocking, but writers still lock rows to coordinate conflicting updates. Explicit locks are also available for critical sections.

**"Repeatable Read always means serializable."** No. A stable snapshot prevents some anomalies but not all. Write skew can occur under snapshot isolation because two transactions may write different rows based on overlapping reads.

**"Serializable always means blocking."** Not necessarily. PostgreSQL's serializable snapshot isolation detects conflicts and may abort a transaction rather than block it. The application must handle retries.

**"Read Committed prevents all inconsistent reads."** It prevents dirty reads, but a single transaction can see different committed states across statements. If an application needs a stable view, it must request a stronger isolation level or structure its queries accordingly.

**"A lost update is the same as a dirty read."** A dirty read involves uncommitted data; a lost update involves two committed writes where one overwrites the effect of the other. They require different analyses and fixes.

**"Locks are the only way to prevent write skew."** Predicate locks, serializable isolation, and application-level invariants can all play roles. Row-level locks alone may not prevent write skew because the conflicting transactions may not write the same rows.

## 6.9 Key takeaways

- Isolation levels define which anomalies a transaction may observe; they are correctness choices, not just performance settings.
- `READ COMMITTED` prevents dirty reads but allows non-repeatable reads and phantoms.
- `REPEATABLE READ` provides a stable snapshot; in PostgreSQL it is snapshot isolation, not full serializability.
- `SERIALIZABLE` guarantees an equivalent serial execution and may abort transactions to resolve conflicts.
- PostgreSQL uses MVCC for visibility and row-level locks for write coordination; readers generally do not block writers.
- Pessimistic locking prevents conflicts by waiting; optimistic concurrency detects them at write time and retries.
- Deadlocks are cycles of waiting; consistent lock ordering, short transactions, and retry logic are practical defenses.

## Chapter 6 question bank

### Basic

**1. What is a lost update?**

A lost update occurs when two transactions read the same value, both compute a new value, and the second write overwrites the first. One transaction's change disappears even though both transactions committed. The fix is to make the read-modify-write atomic, for example with an atomic `UPDATE ... SET count = count + 1`, a conditional update, or an explicit lock.

**Follow-up:** Is a lost update the same as a dirty read?**

**Follow-up answer:** No. A dirty read involves observing uncommitted data that may later be rolled back. A lost update involves two committed writes where one overwrites the effect of the other. They require different analyses and different fixes.

**2. What is a dirty read?**

A dirty read occurs when a transaction reads data written by another transaction that has not yet committed. If the writer rolls back, the reader has acted on a value that never officially existed. `READ COMMITTED` and higher isolation levels prevent dirty reads; `READ UNCOMMITTED` permits them.

**Follow-up:** Why is a dirty read dangerous in a banking system?**

**Follow-up answer:** A loan approval or balance check could be based on an inflated or deflated balance that the other transaction later cancels. The decision would be made on data that was never durable.

**3. What is a non-repeatable read?**

A non-repeatable read occurs when a transaction reads the same row twice and gets different values because another transaction committed a change in between. The row is not "bad"; it changed underneath a transaction that expected a stable view. Repeatable-read isolation prevents this by giving the transaction a stable snapshot.

**Follow-up:** Does `READ COMMITTED` prevent non-repeatable reads?**

**Follow-up answer:** No. `READ COMMITTED` prevents dirty reads, but each statement can see a new committed snapshot. A later statement in the same transaction can observe a change committed after the first statement.

**4. What is a phantom read?**

A phantom read occurs when a transaction runs the same query twice and gets a different set of rows because another transaction inserted or deleted matching rows. The previously read rows may be unchanged; the result set grows or shrinks. It is called a phantom because new rows appear where none existed before.

**Follow-up:** How is a phantom different from a non-repeatable read?**

**Follow-up answer:** A non-repeatable read changes the value of an existing row; a phantom changes the set of rows returned by a predicate. The distinction matters because some isolation mechanisms prevent one but not the other.

**5. What is MVCC?**

MVCC, or multi-version concurrency control, keeps multiple versions of a row so that readers can see a consistent snapshot without blocking writers. When a row is updated, the database creates a new version rather than overwriting the old one in place. Readers use snapshots to determine which version is visible; old versions are eventually reclaimed.

**Follow-up:** Does MVCC eliminate locking entirely?**

**Follow-up answer:** No. Readers generally do not block writers, but writers still coordinate conflicting updates to the same row. Explicit locks are also used for read-modify-write sequences and administrative operations. MVCC changes visibility, not the need to serialize conflicting writes.

**6. What is a transaction isolation level?**

An isolation level is a contract about which concurrency anomalies a transaction may observe. The SQL standard defines `READ UNCOMMITTED`, `READ COMMITTED`, `REPEATABLE READ`, and `SERIALIZABLE`. Stronger levels restrict more anomalies but may reduce concurrency or increase aborts. Implementations can differ from the textbook definition, so the database's actual behavior matters.

**Follow-up:** Is a higher isolation level always better?**

**Follow-up answer:** Not necessarily. Stronger isolation can increase blocking, retry rates, and latency. The right level depends on the invariants the application must preserve and the cost of retries or serialization failures.

**7. What is `READ COMMITTED`?**

`READ COMMITTED` prevents dirty reads: a transaction sees only committed data. Each statement generally sees a snapshot taken at the start of that statement, so later statements can observe changes committed by others. Non-repeatable reads and phantom reads are possible. It is the default in PostgreSQL.

**Follow-up:** Can a transaction under `READ COMMITTED` see two different values for the same row?**

**Follow-up answer:** Yes, if it reads the row in two separate statements and another transaction commits a change in between. That is the definition of a non-repeatable read.

**8. What is `REPEATABLE READ`?**

`REPEATABLE READ` gives the transaction a stable snapshot for its reads. Once a row is read, subsequent reads see the same version even if another transaction commits a change. In the SQL standard, phantom reads may still be possible; in PostgreSQL, snapshot isolation generally prevents them too, but the level is not fully serializable and can allow write skew.

**Follow-up:** What happens if a `REPEATABLE READ` transaction tries to update a row changed since it began?**

**Follow-up answer:** In PostgreSQL, the update may fail with a serialization error because the row's newer version is not visible in the transaction's snapshot. The application must roll back and retry. This is a deliberate choice to preserve the snapshot rather than silently overwrite newer data.

**9. What is `SERIALIZABLE`?**

`SERIALIZABLE` guarantees that the outcome of concurrent transactions is equivalent to some serial execution, as if each transaction had run alone in some order. It prevents dirty reads, non-repeatable reads, phantoms, lost updates, and write skew. Implementations may use locks or conflict detection; PostgreSQL uses serializable snapshot isolation and may abort a transaction with a serialization failure.

**Follow-up:** Does serializable isolation mean transactions never wait?**

**Follow-up answer:** No. It may use locks, and it may abort transactions rather than block indefinitely. The application must be prepared to retry serialization failures.

**10. What is a write skew?**

Write skew occurs when two transactions read overlapping data, each writes a different row based on what it read, and their combined writes violate an invariant that neither transaction violated alone. A classic example is two on-call doctors each checking that at least one other doctor is on call, then both going off call. Snapshot isolation can allow this; serializable isolation prevents it.

**Follow-up:** Why doesn't row-level locking prevent write skew?**

**Follow-up answer:** The transactions may not write the same rows, so there is no row lock conflict to detect. The conflict is at the level of predicates and aggregate invariants, which is why serializable isolation needs additional mechanisms beyond ordinary row locks.

### Intermediate

**11. Compare `READ COMMITTED` and `REPEATABLE READ` in PostgreSQL.**

`READ COMMITTED` gives each statement a fresh snapshot, so later statements can see new commits. `REPEATABLE READ` gives the transaction a single snapshot, so repeated reads are stable. `REPEATABLE READ` also prevents many phantom-like effects in PostgreSQL, but it is not fully serializable: write skew remains possible, and concurrent updates can cause a serialization error.

**Follow-up:** Why does PostgreSQL not simply make `REPEATABLE READ` serializable?**

**Follow-up answer:** Full serializability requires additional conflict detection and can cause more aborts. PostgreSQL exposes it as a separate `SERIALIZABLE` level so applications can choose the cost. The labels reflect the guarantees, not a single implementation strategy.

**12. How would you prevent a lost update in a counter?**

Use an atomic increment: `UPDATE counters SET value = value + 1 WHERE id = ?`. The database performs the read and increment as one atomic operation. Alternatively, use an explicit transaction with `SELECT ... FOR UPDATE` to serialize readers and writers, or an optimistic version check with a retry. The atomic update is usually the simplest and most efficient.

**Follow-up:** Why is `value = value + 1` safer than reading the value in Java, adding one, and writing it back?**

**Follow-up answer:** The database executes the read-modify-write as one statement under its concurrency control. The Java read-modify-write sequence has a gap in which another transaction can change the value, so one increment can be lost.

**13. How would you debug a query that is slow only under concurrency?**

Look for lock waits, deadlocks, and serialization failures in the database logs; measure query duration and wait events; compare plans under different isolation levels; check whether a long transaction is holding locks. A query that is fast in isolation can be slow when many transactions compete for the same rows. The fix may be shorter transactions, better indexes, a different isolation level, or a different access pattern.

**Follow-up:** Why can adding an index not fix a concurrency problem?**

**Follow-up answer:** An index can reduce the time a query holds locks, but it does not remove lock contention. If many transactions update the same hot row, they will still serialize. The design may need partitioning, queueing, or a different data model.

**14. Explain the difference between a phantom read and a lost update.**

A phantom read is a read-side anomaly: a repeated query sees a different set of rows because another transaction inserted or deleted matching rows. A lost update is a write-side anomaly: two transactions read the same value, both write, and one update overwrites the other. A phantom changes the visible result set; a lost update changes the final value.

**Follow-up:** Can both occur under the same isolation level?**

**Follow-up answer:** Yes. `READ COMMITTED` permits both in different scenarios. `REPEATABLE READ` prevents the classic phantom effect in PostgreSQL and prevents many lost-update patterns, but it is not a universal guarantee against every write-skew scenario.

**15. How does optimistic locking differ from MVCC?**

Optimistic locking is an application-level conflict strategy: read a version, attempt an update conditioned on that version, and retry if it fails. MVCC is a storage mechanism that keeps multiple versions for snapshot visibility. A database can use MVCC without optimistic locking, and an application can use optimistic locking with a database that does not use MVCC. They are complementary ideas, not synonyms.

**Follow-up:** Can optimistic locking be implemented with a timestamp instead of a version number?**

**Follow-up answer:** Yes. A timestamp or hash can serve as a version token, provided it is updated on every relevant change and the comparison is reliable. Version numbers are common because they are compact and monotonically increasing; timestamps can be convenient but require attention to clock precision and concurrency.

### Advanced

**16. Why can a serializable transaction abort without any obvious lock conflict?**

Serializable isolation detects dependencies that are not visible as ordinary row-lock conflicts. Two transactions may read overlapping data, write different rows, and produce a result that no serial order could produce. The database aborts one participant to preserve the serializability guarantee. The abort is not necessarily a bug; it is the cost of enforcing a stronger invariant.

**Follow-up:** How can an application reduce the frequency of serialization aborts?**

**Follow-up answer:** Keep transactions short, reduce the number of rows read and written, access rows in a consistent order, and avoid unnecessary contention. In some cases, a different isolation level or a more granular design is appropriate. Retry with backoff when aborts occur.

**17. Can a database detect a deadlock instantly?**

Not always. Detection may be performed periodically or after a timeout because maintaining a complete, up-to-date wait-for graph has overhead. PostgreSQL, for example, uses a timeout-based mechanism and then checks for a cycle. The exact timing is an implementation detail; the important guarantee is that a detected deadlock is broken by aborting at least one participant.

**Follow-up:** What happens to transactions waiting on a deadlocked transaction?**

**Follow-up answer:** When the victim is aborted and rolled back, its locks are released. Other transactions waiting on those locks can proceed, although they may then encounter new conflicts or serialization failures. The system does not automatically restart the victim; the application must retry it.

**18. Why can a read-only transaction still cause bloat in an MVCC database?**

A read-only transaction holds a long-lived snapshot. Old row versions that would be reclaimable by a newer snapshot remain visible to that transaction, so vacuum cannot remove them. The transaction does not write, but it can still prevent cleanup and increase storage usage. Long-running reporting queries should use a replica or a bounded snapshot strategy.

**Follow-up:** Does a long read-only transaction block writers?**

**Follow-up answer:** Generally not in the same way a write lock does; MVCC lets readers and writers coexist. It can still affect vacuum, memory pressure, and replication lag. The operational impact is different from blocking, but it is not zero.

**19. How would you reason about isolation when a database's documentation is ambiguous?**

Start from the anomalies that matter to the application: dirty reads, non-repeatable reads, phantoms, lost updates, and write skew. Then test or read the database's documented behavior for each. The standard labels are a starting point, not a complete specification. A precise answer distinguishes the guarantee from the implementation: "PostgreSQL's `REPEATABLE READ` is snapshot isolation; it prevents non-repeatable reads but does not prevent write skew."

**Follow-up:** Why is that distinction important in an interview?**

**Follow-up answer:** It shows that you understand both the abstract model and the production system. A candidate who says only "repeatable read means repeatable" may miss the write-skew nuance; a candidate who says only "PostgreSQL is MVCC" may not know what isolation guarantee the application actually receives.

**20. What is the difference between a deadlock and a serialization failure?**

A deadlock is a cycle of threads or transactions waiting for resources held by each other. A serialization failure is an abort caused by violating a serializability rule, often detected through read-write dependencies rather than a circular lock wait. Both can require a retry, but the diagnosis and prevention differ. A deadlock is a resource-ordering problem; a serialization failure is a consistency-conflict problem.

**21. Why can two transactions under `READ COMMITTED` both read the same row and then update it?**

`READ COMMITTED` gives each statement a fresh snapshot; it does not serialize the entire transaction. Two transactions can both read the same committed value, then both attempt an update. The database may serialize the writes, but the second transaction's write can overwrite the first if it computed its value from the old read. The fix is an atomic update, a conditional write, or a lock that covers the read-modify-write sequence.

**Follow-up:** Does the database's row lock prevent this?**

**Follow-up answer:** The row lock prevents simultaneous physical updates, but it does not automatically merge the application's computed values. If the second transaction writes a value based on the stale read, the first transaction's change can be lost. The application must use an operation whose semantics are atomic at the database level.

**22. How would you choose between `REPEATABLE READ` and `SERIALIZABLE` for a report?**

If the report needs a stable snapshot across several queries but does not rely on a multi-row invariant, `REPEATABLE READ` may be sufficient. If the report's correctness depends on a predicate that must be stable against concurrent inserts — for example, "sum all orders for this customer" while new orders are being added — serializable isolation provides a stronger guarantee, at the cost of possible aborts. The decision should be based on the anomaly that would make the report wrong.

**Follow-up:** Can a report use `REPEATABLE READ` and still be inconsistent?**

**Follow-up answer:** It can be internally consistent with its snapshot yet not reflect a later committed transaction. That is a staleness decision, not necessarily an inconsistency. If the report must include the very latest committed data, no snapshot isolation level alone solves the problem; the application needs a freshness requirement and a query strategy.

**23. What is the difference between a serialization failure and a lock timeout?**

A serialization failure means the database detected a conflict with serializability and aborted the transaction. A lock timeout means the transaction waited for a lock longer than a configured limit and gave up; the other transaction may still be making progress. A lock timeout is not evidence of a deadlock, and a serialization failure is not necessarily a lock timeout. The error codes and recovery behavior differ.

**Follow-up:** Can both happen in the same workload?**

**Follow-up answer:** Yes. A slow transaction can cause lock waits and timeouts elsewhere, while a separate dependency cycle can cause a serialization failure. Monitoring should distinguish wait time, deadlock errors, and serialization errors rather than treating all aborts as one category.

**24. Why can a transaction that updates no rows still be aborted?**

A transaction can read data that conflicts with another transaction's write, even if it does not modify that data itself. Under serializable isolation, the read may be part of a dependency that prevents a serial order; the database may abort the transaction to preserve the guarantee. Under other isolation levels, a transaction might be aborted for a deadlock, a lock timeout, or a constraint violation even if its own write was small.

**Follow-up:** Does "no rows updated" mean the transaction had no effect?**

**Follow-up answer:** Not necessarily. It may have inserted rows, updated other rows, or changed application state outside the database. Even a transaction with no row changes can have side effects and must be handled consistently.

**25. How would you test an isolation-level claim?**

Design a deterministic test with two sessions and a barrier so both transactions reach a known point. For example, have T1 read a value, pause, let T2 update and commit, then have T1 read again. Repeat for each anomaly. Test on the actual database version and configuration, because the behavior can vary by version and settings. A test that passes on one database does not prove the standard's guarantee; it only demonstrates that system's behavior.
