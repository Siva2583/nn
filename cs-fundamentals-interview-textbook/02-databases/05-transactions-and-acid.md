# Chapter 5 — Transactions and ACID

## 5.1 What a transaction is

A **transaction** is a logical unit of work that the database treats as indivisible. Either all of the transaction's effects become visible, or none of them do. A transaction might insert an order, decrement inventory, create a payment record, and update a customer's loyalty balance. If any step fails, the database can roll back the earlier steps so the application does not have to undo them one by one.

Transactions are not a feature of the programming language; they are a database-level abstraction. In Java, a method annotated `@Transactional` is a boundary that asks the persistence layer to begin and commit or roll back a database transaction. The annotation does not itself implement atomicity; the database does. This distinction matters when an exception occurs after the method returns, when a transaction is propagated to another thread, or when a service call spans multiple databases.

### Why atomicity matters

Without transactions, a multi-step operation can leave a partially applied state. Suppose a payment system debits one account and credits another. If the process crashes after the debit but before the credit, the money has disappeared. A database transaction ensures that the debit and credit commit together or roll back together. The application can still fail, but the database does not commit a half-finished transfer.

Atomicity is not the same as "the program never fails." The program can fail, throw an exception, or be killed; the database's recovery mechanism ensures that the durable state reflects either the old state or the new one, not a mixture.

## 5.2 The ACID properties

ACID is an acronym for four guarantees that transactions provide. The letters are easy to memorize and easy to misuse. Each property answers a different question.

### Atomicity

**Atomicity** asks: if a transaction fails partway through, are its partial effects visible? The answer should be no. The database undoes changes that were not committed. In PostgreSQL, an aborted transaction's changes may be visible to other transactions only in the sense that they are not; the transaction's own changes are rolled back. Atomicity is implemented with undo information and transaction state, not by pretending that the failed operations never happened.

### Consistency

**Consistency** asks: does the transaction take the database from one valid state to another, preserving the rules defined by the schema and constraints? This property is often misunderstood because "consistent" sounds like a single, universal guarantee. In ACID, consistency refers to the application's invariants: primary keys remain unique, foreign keys continue to reference existing rows, balances satisfy accounting rules, and so on. The database can enforce some invariants through constraints, but others — such as "the sum of debits equals the sum of credits" — are application-level rules. A transaction can be perfectly atomic and isolated yet still violate a business invariant if the application writes an invalid combination. Consistency is therefore a shared responsibility between the schema, the constraints, and the transaction logic.

### Isolation

**Isolation** asks: when multiple transactions run concurrently, does each transaction behave as if it had run alone? Isolation prevents one transaction from observing another transaction's uncommitted changes or from being disturbed by its intermediate states. The database provides different isolation levels, each with a different balance between correctness and concurrency. Full serializability is the strongest form: the outcome is equivalent to some serial execution of the transactions. Weaker levels permit specific anomalies in exchange for higher concurrency. Isolation is the subject of Chapter 6.

### Durability

**Durability** asks: once a transaction commits, will its effects survive a crash? A database that acknowledges a commit and then loses the data after a power failure has not provided durability. Durability is usually implemented with a **write-ahead log**: before changing data pages, the database writes a record of the intended change to a durable log. After a crash, recovery can replay committed changes or undo incomplete ones. The details vary, but the principle is that the commit point is made durable before the system tells the client that the transaction succeeded.

### A useful way to remember the letters

Atomicity protects against partial failure. Consistency protects against invalid state. Isolation protects against interference between concurrent transactions. Durability protects against loss after a successful commit. A system can be strong in one dimension and weaker in another; for example, a database may provide atomic commits but allow a reader to see an older snapshot under a certain isolation level. The acronym is a checklist, not a claim that every database implements all four identically.

## 5.3 COMMIT, ROLLBACK, and SAVEPOINT

A transaction begins implicitly or explicitly. In PostgreSQL, a transaction begins with the first statement outside an explicit transaction block; `BEGIN` or `START TRANSACTION` makes the boundary explicit. The transaction ends with `COMMIT` or `ROLLBACK`.

- **`COMMIT`** makes the transaction's changes durable and visible according to the database's isolation rules. After commit, the transaction cannot be rolled back.
- **`ROLLBACK`** aborts the transaction and undoes its changes. The database releases resources associated with the transaction, such as locks.
- **`SAVEPOINT`** marks a point inside a transaction to which a partial rollback can be made. `ROLLBACK TO SAVEPOINT name` undoes changes after the savepoint while preserving earlier work. A savepoint is like a bookmark in a long transaction; it allows recovery from a localized error without discarding the entire operation.

A savepoint is not a separate transaction. The outer transaction can still commit everything after the savepoint, or roll back further. Savepoints are useful for optional work: an application can try a step, and if it fails, roll back to the savepoint and continue with a fallback. They should be used carefully; too many savepoints can add overhead and complexity.

### A simple example

```sql
BEGIN;

INSERT INTO orders (order_id, customer_id, total_cents)
VALUES (1001, 42, 2599);

INSERT INTO order_items (order_id, product_id, quantity, sale_price)
VALUES (1001, 7, 2, 1299.50);

SAVEPOINT before_payment;

INSERT INTO payments (payment_id, order_id, amount_cents)
VALUES (5001, 1001, 2599);

-- Suppose the payment provider reports a duplicate charge.
ROLLBACK TO SAVEPOINT before_payment;

INSERT INTO payments (payment_id, order_id, amount_cents, status)
VALUES (5002, 1001, 2599, 'pending');

COMMIT;
```

The savepoint allows the application to discard the questionable payment row while keeping the order and its line item. If the whole operation ultimately fails, a final `ROLLBACK` would undo everything. The example is illustrative; a real payment workflow would need idempotency keys and external reconciliation, which are discussed in the backend chapter.

## 5.4 The transaction lifecycle

A transaction moves through a lifecycle that determines what other transactions can see and what recovery can do:

1. **Active.** The transaction is executing statements. It may acquire locks, modify pages, and write log records.
2. **Partially committed.** The transaction has executed its final statement and is preparing to commit. The database has enough information to commit or abort, but the commit may not yet be durable.
3. **Committed.** The commit record is durable; the changes are logically part of the database. Other transactions can see the changes according to the isolation level.
4. **Failed.** The transaction cannot continue, perhaps because of an error, a deadlock, or a serialization conflict.
5. **Aborted.** The transaction's changes have been rolled back, and its locks have been released. The database may retain information to allow the transaction to be retried or to clean up.

The exact labels vary by textbook and implementation. The important idea is that commit is not a single instantaneous event; it is a protocol with a point at which the decision becomes durable. A crash before that point is handled by recovery, which either completes the commit or undoes it.

### The commit protocol in outline

A database typically writes a commit record to the write-ahead log and forces it to stable storage before marking the transaction committed. Data pages may be written later; the log allows recovery to reconstruct the committed state. If the system crashes after the log record is durable but before the data pages reach disk, recovery replays the log. If it crashes before the commit record is durable, recovery undoes the incomplete transaction. This is the essence of write-ahead logging.

## 5.5 Write-ahead logging and recovery

A **write-ahead log (WAL)** records changes before they are applied to the data files. The "write-ahead" rule ensures that if a data page is updated, the corresponding log record is already durable. The log serves two purposes:

- **Redo:** after a crash, reapply committed changes that were not flushed to data pages.
- **Undo:** after a crash, roll back changes from transactions that did not commit.

A database also uses **checkpoints** to periodically flush dirty pages and truncate or summarize the log. Checkpoints reduce the amount of log recovery needed after a crash. The interaction between checkpoints, log records, and data-page writes is an implementation detail, but it explains why a database can sometimes recover quickly after a failure and why a commit is not just a memory write.

### Durability is not the same as replication

Durability means the committed data survives the failure of the database process or machine, according to the system's configuration. Replication can improve availability and read scalability, but a commit acknowledged by a primary may not yet be present on a replica. If the primary fails before replication, the replica may lag. A synchronous replication configuration can strengthen durability guarantees, but it adds latency and availability trade-offs. A database can be durable on a single node with a durable log and still have a read replica that is eventually consistent. These are related but distinct properties.

## 5.6 Isolation is not the same as consistency

The word "consistency" appears in both ACID and the CAP theorem, and the two uses can confuse an interview answer. In ACID, consistency is about the validity of the database state relative to application invariants. In distributed-systems discussions, consistency often refers to the degree to which replicas agree or whether a read observes the latest write. A transaction can be ACID-consistent in the schema sense while a replicated read returns a stale value. Conversely, a distributed system can provide strong consistency for reads and writes while an application still violates a business invariant. Always ask which consistency is meant.

## 5.7 Real-world transaction examples

### Money transfer

A transfer between two accounts is the canonical example. The transaction debits the sender, credits the recipient, and writes an audit record. If the credit fails, the debit must be undone. The database's atomicity guarantee prevents a state in which money has left one account without arriving in the other. The application must also consider idempotency: if the client retries the request after a network timeout, the transaction should not be applied twice. A unique transfer identifier or a database constraint can provide that protection.

### Order placement

Placing an order may create an order row, one or more order-line rows, and a payment-intent record. If the payment authorization fails, the order should not be left in a state that suggests it has been paid. A transaction can roll back the order and line rows, or it can commit the order with a `pending_payment` status and use a separate process to handle payment. The choice depends on the business workflow. Atomicity does not dictate a single design; it guarantees that whichever set of changes is committed is internally consistent.

### Inventory decrement

Decrementing inventory for an order line can fail if the available quantity is insufficient. The database can enforce the check with a conditional update:

```sql
UPDATE inventory
SET quantity = quantity - 2
WHERE product_id = 7 AND quantity >= 2;
```

If no row is updated, the application knows the item is unavailable and can roll back the order. The transaction keeps the inventory check and the order insertion consistent. A read-then-write sequence in application code without an appropriate lock or atomic update can oversell under concurrency; that is an isolation and atomicity problem, not merely a logic bug.

## 5.8 How to explain transactions in an interview

A concise answer might be:

> "A transaction is a unit of work that either commits entirely or rolls back entirely. ACID describes four guarantees: atomicity prevents partial effects, consistency preserves the schema's invariants, isolation prevents concurrent transactions from interfering, and durability ensures committed data survives a crash. The database implements atomicity and durability with undo/redo logging and recovery; isolation is implemented with locks, MVCC, or a combination of both. The application still has responsibilities: it must write transactions that preserve business invariants and handle failures idempotently."

If the interviewer asks why a rollback is not simply "delete the inserted rows," explain that changes may span multiple tables and pages, and the database uses transaction metadata and undo records to restore the previous state safely. If the conversation turns to distributed transactions, note that two-phase commit and compensating transactions are separate topics with their own availability trade-offs.

## 5.9 Common misconceptions

**"Atomicity means the whole application cannot fail."** No. The application can fail at any point; atomicity means the database does not leave a partially committed transaction behind.

**"Consistency means the database is always up-to-date."** In ACID, consistency is about validity relative to invariants, not replication freshness. A stale read replica can be "consistent" in the schema sense while lagging behind the primary.

**"Durability means every replica has the data."** Durability is about the durability of the commit, not necessarily immediate propagation to every replica. Replication lag is a separate concern.

**"A rollback is free."** Rolling back can be expensive, especially for large transactions or ones that have written many pages. The database must undo changes and release resources.

**"A savepoint is a commit."** A savepoint is a marker inside a transaction; it does not make the preceding work durable or visible to other transactions.

**"Isolation levels are just a performance knob."** They are correctness choices. A weaker isolation level permits specific anomalies; the application must be designed accordingly.

## 5.10 Key takeaways

- A transaction groups operations into an all-or-nothing unit.
- Atomicity prevents partial commits; consistency preserves invariants; isolation prevents interference; durability survives crashes.
- `COMMIT` makes changes durable; `ROLLBACK` undoes them; `SAVEPOINT` allows partial rollback within a transaction.
- Write-ahead logging and recovery are the mechanisms behind atomicity and durability.
- Durability is not the same as replication; replication lag is a separate operational concern.
- Transactions are necessary but not sufficient for correctness: application logic, constraints, and idempotency still matter.

## Chapter 5 question bank

### Basic

**1. What is a transaction?**

A transaction is a logical unit of work that the database treats as indivisible. Either all of its changes commit and become visible according to the isolation rules, or none of them do. A transaction can span multiple tables and statements, allowing a multi-step operation to be reasoned about as one unit.

**Follow-up:** Does a transaction guarantee that the application never fails?**

**Follow-up answer:** No. The application can fail, throw an exception, or be killed. Atomicity means the database does not leave a partially committed transaction behind; it does not prevent failures or make the application transactional by accident.

**2. What does atomicity mean?**

Atomicity means that partial effects are not visible after a failure. If a transaction inserts an order and then fails while inserting a line item, the order insertion is rolled back. The database uses transaction metadata and undo information to restore the previous state rather than requiring the application to manually delete the partial rows.

**Follow-up:** Is atomicity the same as "all statements succeed"?**

**Follow-up answer:** No. Statements can fail individually; atomicity is about the final visibility of the transaction's effects. A transaction can execute several statements, encounter an error, and still leave the database unchanged after rollback.

**3. What is consistency in ACID?**

Consistency means that the transaction moves the database from one valid state to another, preserving the invariants defined by the schema and the application. Database constraints enforce some invariants; business rules such as "the sum of debits equals the sum of credits" are enforced by transaction logic. Consistency is therefore a shared responsibility, not a single database switch.

**Follow-up:** Can a database be atomic and still violate a business rule?**

**Follow-up answer:** Yes. A transaction can atomically insert an invalid combination of rows if no constraint prevents it. Atomicity protects against partial failure; it does not know the business meaning of the rows.

**4. What is isolation?**

Isolation controls how concurrent transactions observe and affect one another. The strongest form, serializability, makes the outcome equivalent to some serial execution. Weaker levels permit specific anomalies in exchange for concurrency. Isolation is not the same as consistency; it addresses interference between transactions, while consistency addresses the validity of the resulting state.

**Follow-up:** Does isolation mean transactions never see each other's changes?**

**Follow-up answer:** Not exactly. Under different isolation levels, a transaction may see committed changes made after it began. Isolation defines which intermediate or concurrent states are visible; it does not necessarily freeze the entire database at the moment the transaction starts.

**5. What is durability?**

Durability means that once a transaction commits, its effects survive a crash. The database typically writes a commit record to a write-ahead log and forces it to stable storage before acknowledging the commit. Data pages may be written later; recovery replays the log if necessary. Durability is a property of the commit protocol, not merely of the application's success message.

**Follow-up:** Is durability the same as replication?**

**Follow-up answer:** No. Replication copies data to another node and can improve availability, but an asynchronous replica may lag. Durability concerns whether the committed data is safely recorded; replication is one way to improve resilience, not a synonym for durability.

**6. What happens when a transaction calls COMMIT?**

The database finalizes the transaction: it writes or flushes a commit record, makes the changes durable, and releases transaction-scoped resources such as locks according to the implementation. Other transactions can then observe the committed state subject to their isolation level. After commit, the transaction cannot be rolled back in the ordinary sense.

**Follow-up:** Can a COMMIT fail?**

**Follow-up answer:** Yes, in some failure scenarios. The client may receive an error even though the commit was partially processed, or the connection may drop before the acknowledgement arrives. The client must handle an unknown outcome, often by checking status or retrying idempotently rather than assuming the transaction did not commit.

**7. What does ROLLBACK do?**

`ROLLBACK` aborts the transaction and undoes its changes. The database discards uncommitted modifications, releases locks, and restores the previous state using undo information. A rollback can be explicit, caused by a runtime error, or initiated by the database after a deadlock or serialization failure.

**Follow-up:** Does rollback undo external side effects?**

**Follow-up answer:** No. A rollback undoes changes inside the database transaction. It cannot automatically undo an email that was sent, a payment captured by an external provider, or a message published to another system. Those side effects require compensating actions or careful transaction boundaries.

**8. What is a savepoint?**

A savepoint is a named marker inside a transaction. A partial rollback can return to that marker, undoing work performed after it while preserving earlier work. Savepoints are useful for optional or retryable sub-steps within a long transaction. They are not separate commits; the outer transaction can still commit or roll back everything.

**Follow-up:** Are savepoints always a good idea?**

**Follow-up answer:** Not necessarily. They add complexity and can obscure the transaction's failure behavior. Use them when a specific sub-step should be reversible without discarding the whole operation; otherwise, a clean transaction boundary is often simpler.

**9. Why is write-ahead logging important?**

Write-ahead logging ensures that a record of intended changes reaches durable storage before the corresponding data pages are modified. After a crash, the database can redo committed changes that were not flushed to data pages and undo changes from transactions that did not commit. Without the log, a partially written data page could leave the database in an inconsistent state.

**Follow-up:** Does the log store the old and new values?**

**Follow-up answer:** Depending on the implementation, the log may contain redo records, undo records, or both. The exact format is an implementation detail; the essential property is that the log contains enough information to reconstruct or reverse the changes after a failure.

**10. What is a transaction's lifecycle?**

A transaction is active while executing, partially committed after its final operation but before durability is guaranteed, committed once the commit is durable, failed when it cannot continue, and aborted after its changes are rolled back and resources are released. The labels vary by implementation, but the key idea is that commit is a protocol with a durable decision point, not a single instantaneous memory write.

**Follow-up:** Why distinguish "partially committed" from "committed"?**

**Follow-up answer:** The distinction matters for crash recovery. A transaction may have executed all its statements but not yet made the commit durable. If a crash occurs in that window, recovery can either complete the commit or undo it, depending on the log. The user-visible state is not guaranteed until the commit record is durable.

### Intermediate

**11. Compare a money transfer with a simple balance update.**

A simple balance update is one statement and is atomic by itself. A money transfer involves at least two accounts and usually an audit record; it needs a transaction so that the debit and credit commit together. The transfer also needs an invariant check — sufficient funds — and an idempotency mechanism so a retry does not execute the transfer twice. The transaction protects the database state; idempotency protects against duplicate requests.

**Follow-up:** Why not perform the debit and credit in separate transactions?**

**Follow-up answer:** A failure between the two commits could leave money debited but not credited. That is the partial-failure problem transactions are designed to prevent. If the business requires a long-running workflow, it should use an explicit state machine with compensation and reconciliation, not an accidental gap between commits.

**12. How would you place an order without overselling inventory?**

The inventory check and decrement must be atomic. A conditional update such as `UPDATE inventory SET quantity = quantity - 1 WHERE product_id = ? AND quantity >= 1` reserves a unit only if one is available. Alternatively, a transaction can lock the inventory row with `SELECT ... FOR UPDATE`, check the quantity, and decrement it. The conditional update often expresses the invariant more directly and avoids holding a lock while unrelated application work runs.

**Follow-up:** What if the order later fails payment?**

**Follow-up answer:** The reservation must be released through a compensating transaction or state transition. A reservation table with an expiration and a `reserved`/`released` state is common. Releasing inventory is not the same as rolling back the order transaction; it is a separate business operation that must be auditable.

**13. Why can a long-running transaction cause problems beyond its own work?**

It holds locks and row versions, which can block other writers and prevent vacuum from reclaiming old versions. It can also increase the chance of deadlocks and make the database's memory and storage grow. Long transactions are sometimes unavoidable, but they should be bounded and monitored; "keep the transaction open until the user decides" is usually a design smell.

**Follow-up:** Does a long read-only transaction cause the same problems?**

**Follow-up answer:** It can still hold a snapshot and prevent cleanup of old row versions, especially in MVCC systems. It may not block writers in the same way, but it can contribute to bloat and memory pressure. Read-only transactions should be kept reasonably short as well.

**14. How does PostgreSQL's `READ COMMITTED` handle a concurrent update?**

Under `READ COMMITTED`, each statement sees a snapshot of committed data as of the statement's start. If an `UPDATE` encounters a row that another transaction modified while it was waiting, the database waits for that transaction, then re-evaluates the update against the latest committed version. This behavior differs from a naive "read a snapshot and overwrite" model; the engine handles the conflict rather than silently overwriting a newer row.

**Follow-up:** Does that prevent all lost updates?**

**Follow-up answer:** No. A read-then-write sequence in application code can still lose an update if the application reads a value, computes a new value, and writes it later. An atomic `UPDATE ... SET x = x + 1` or an explicit lock is needed for that pattern.

**15. What is the difference between isolation and serializability?**

Isolation is the general idea that concurrent transactions should not interfere in unexpected ways. Serializability is a specific, strong guarantee: the outcome is equivalent to some serial order of the transactions. A database can offer weaker isolation levels that prevent some anomalies but not all; "isolated" in casual speech is not the same as "serializable."

**Follow-up:** Why not always use serializable isolation?**

**Follow-up answer:** It can increase blocking, abort/retry rates, and latency, especially under contention. Many workloads do not need it. The right choice depends on the invariants the application must preserve and the cost of retries.

### Advanced

**16. Why can a transaction be committed but still not visible to a reader?**

Commit makes the changes durable and logically part of the database, but visibility depends on the reader's isolation level and snapshot. A reader that began before the commit may continue to see the old snapshot under snapshot isolation. A reader using `READ COMMITTED` may see the new value on its next statement. Commit and visibility are related but not identical.

**Follow-up:** Does that violate durability?**

**Follow-up answer:** No. Durability is about the committed data surviving a failure; visibility is about which snapshot a transaction is allowed to read. A committed value can be durable yet not visible to a transaction with an older snapshot.

**17. How would you design an idempotent payment transaction?**

I would create a payment record with a unique idempotency key and a state machine. The request handler begins a transaction, attempts to insert the key, and inserts the payment intent. If the key already exists, it returns the stored result rather than creating a new payment. The external provider call uses the same key where the provider supports it. A reconciliation job resolves unknown outcomes. The database transaction and the idempotency record must be committed together; otherwise a retry could see an incomplete state.

**Follow-up:** What if the provider does not support idempotency keys?**

**Follow-up answer:** The application must maintain its own deduplication and reconciliation. It can query the provider by amount, time window, and order reference, but that is less reliable than a provider-supported key. The design should make the ambiguity explicit rather than assuming that a timeout means no charge.

**18. Can a deadlock be resolved by rolling back a transaction?**

Yes, if the rollback releases the locks that another transaction needs. The database may abort one victim, undo its changes, and let the others proceed. The victim's application must handle the failure and decide whether to retry. Rolling back a transaction is not the same as killing a process; the database can release resources cleanly and preserve the invariant.

**Follow-up:** What if the victim had already sent an external message?**

**Follow-up answer:** The database rollback does not retract that message. The application needs a compensating action or an outbox pattern so that the external effect is tied to a durable record and can be reconciled. This is one reason distributed workflows are harder than local transactions.

**19. Why can a `SERIALIZABLE` transaction be aborted even when no two rows conflict?**

Serializable isolation protects multi-row invariants, not just individual row updates. Two transactions may write different rows but read overlapping data in a way that produces a result no serial order could produce — the write-skew case. The database detects the dangerous dependency and aborts one transaction, even though the rows themselves did not collide.

**Follow-up:** How should the application handle serialization failures?**

**Follow-up answer:** Catch the specific failure, roll back, and retry the whole transaction after a short backoff. The retry should be idempotent from the user's perspective. Blindly retrying inside a loop without backoff can amplify contention; a bounded number of attempts is usually appropriate.

**20. What is the difference between a rollback and a compensating transaction?**

A rollback undoes changes within the same database transaction using undo information. A compensating transaction is a new transaction that applies an inverse business action after the original transaction has already committed. Compensation is necessary when the first transaction cannot be rolled back — for example, after an external payment or a published message. It is not a database rollback; it is a business-level correction with its own failure modes.

**21. Why can a database transaction not make an external API call atomic with it?**

A local database transaction can coordinate changes within one database engine, but an external HTTP API is a separate system with its own state and failure modes. The database cannot roll back a charge that was already captured by the provider. If the application calls the provider inside the transaction and the provider succeeds but the database commit fails, the two systems are inconsistent. The design needs an idempotency key, a state machine, and reconciliation rather than pretending that one `COMMIT` covers both.

**Follow-up:** Could a distributed transaction solve this?**

**Follow-up answer:** A distributed transaction protocol can coordinate multiple resources under certain assumptions, but it adds complexity, latency, and availability trade-offs, and not every external service participates. For many business workflows, an explicit saga or reconciliation process is more practical than a global transaction.

**22. What is the difference between a savepoint and a nested transaction?**

A savepoint is a marker inside one transaction; rolling back to it undoes part of the work while the outer transaction remains active. A nested transaction is a separate transaction that is committed or rolled back independently, often with its own visibility semantics. Some systems emulate nested transactions with savepoints, but the guarantees are not identical. A savepoint does not create an independent commit.

**Follow-up:** When would `REQUIRES_NEW` be appropriate in Spring?**

**Follow-up answer:** When an inner operation must commit independently of the outer transaction, for example an audit or notification step that should not be undone by a later rollback. The trade-off is that the inner commit cannot be automatically reversed if the outer transaction fails, so the workflow needs explicit compensation.

**23. Why can a rollback be expensive?**

The database may need to undo many changes, release many locks, and restore pages or row versions. If the transaction wrote a large amount of data, the undo work can be substantial. Rolling back is not simply discarding a buffer; it must restore a consistent state and release resources safely.

**Follow-up:** Does a small transaction always roll back quickly?**

**Follow-up answer:** Usually, but not guaranteed. The cost depends on how many pages or rows were modified, how much undo information exists, and whether the rollback contends with other activity. A transaction that touched one row but held a lock for a long time can still cause a queue of waiters.

**24. How can a database guarantee durability without writing every data page at commit time?**

It writes a durable log record first and then acknowledges the commit. The data pages can be flushed later; after a crash, recovery replays the log to bring the database to the committed state. This is more efficient than forcing every modified page to disk at commit, while still preserving durability. The trade-off is recovery time and log-management complexity.

**Follow-up:** What is a checkpoint?**

**Follow-up answer:** A checkpoint is a point at which the database flushes dirty pages and records a consistent state, reducing the amount of log that must be replayed after a crash. Checkpoints add background I/O but make recovery faster.

**25. What does "consistency" mean in the CAP theorem, and how does it differ from ACID consistency?**

In CAP, consistency generally means linearizability: a read sees the most recent completed write, or a system behaves as if operations occur atomically in a single order. In ACID, consistency refers to the validity of the database state relative to schema and business invariants. A system can be ACID-consistent in the schema sense while offering weaker distributed consistency guarantees. The two uses of the word are related but not interchangeable.
