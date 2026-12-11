# Chapter 8 — Backend Database Engineering

## 8.1 The Spring Boot data stack

A typical Spring Boot application that talks to PostgreSQL has several layers:

```text
HTTP request
  -> controller
  -> service / transaction boundary
  -> repository (Spring Data JPA / JdbcTemplate / custom DAO)
  -> persistence provider (Hibernate) or JDBC
  -> connection pool (HikariCP)
  -> PostgreSQL
  -> write-ahead log and storage engine
```

The application rarely talks to PostgreSQL directly. Spring Boot auto-configures a `DataSource`, a connection pool, and often a JPA `EntityManagerFactory` when it detects the appropriate dependencies. The developer writes repository methods or service code; the framework supplies the connection management and object-relational mapping.

This layering is convenient, but it can also hide important behavior. A repository call may issue one SQL statement or several. A lazy relationship may trigger additional queries. A transaction annotation may open a database transaction at a proxy boundary. A connection returned to the pool may still hold session state. Good backend engineering requires knowing where the abstractions end.

## 8.2 JDBC, DataSource, and connection pools

**JDBC** is the standard Java API for executing SQL against a relational database. A JDBC program obtains a `Connection`, creates a `Statement` or `PreparedStatement`, binds parameters, executes the query, and processes a `ResultSet`. The API is low-level but explicit: it exposes the lifecycle of connections and statements.

A `DataSource` is an abstraction that produces connections. In production, a `DataSource` is usually backed by a **connection pool** such as HikariCP. The pool maintains a set of open connections and reuses them. When an application requests a connection, the pool either returns an idle one or creates a new one up to the configured maximum. When the application closes the connection, it returns to the pool rather than terminating the network session.

Connection pooling improves throughput because establishing a database connection is expensive. It also bounds the number of concurrent connections, which protects the database from being overwhelmed by thousands of application threads. The pool size is a tuning parameter with a trade-off: too small and requests queue; too large and the database spends more time context-switching than executing queries. A pool of 50 connections is not a statement that the application can handle 50 times as much work; it is a statement about how many database sessions the application is willing to keep open.

A connection is not a safe place to hold a transaction across a long user interaction. If a request checks out a connection, starts a transaction, waits for a human or a slow external service, and then continues, the connection and locks are held in the meantime. Transactions should be short and bounded. The pool can run out of connections even if the CPU is idle, because every waiting request may be holding one.

## 8.3 Hibernate, JPA, and the ORM abstraction

**JPA (Jakarta Persistence)** is a specification for mapping Java objects to relational tables. **Hibernate** is the most common JPA implementation. An entity class represents a table; fields represent columns; relationships such as `@OneToMany`, `@ManyToOne`, and `@ManyToMany` represent foreign-key associations. The ORM translates object operations into SQL and manages the lifecycle of entities.

An ORM is not a database and does not eliminate SQL. It generates SQL, often more than you expect. A simple `repository.findById` may issue a `SELECT`; accessing a lazy relationship may issue another `SELECT`; flushing a dirty entity may issue an `UPDATE`. The ORM's value is in reducing boilerplate and integrating object identity, change tracking, and transaction management. Its risks are hidden query behavior and performance surprises.

### The first-level cache and dirty checking

Hibernate maintains a persistence context, often described as a first-level cache of entity instances within a transaction. If the same row is loaded twice in one transaction, the provider may return the same Java object rather than issuing a second query. When an entity's fields change, Hibernate can detect the dirty state and issue an `UPDATE` at flush or commit time. This reduces manual SQL but makes flush timing important. A query executed before `flush()` may not see pending changes in the database, depending on the provider and the query's flush mode.

The first-level cache is scoped to a persistence context, not the entire application. It does not mean that all entities are cached forever. A second-level cache, if configured, is a separate shared cache with its own invalidation rules.

## 8.4 ORM versus raw SQL

The ORM-versus-SQL debate is often framed as a matter of taste. A more useful framing is **fit**:

- Use an ORM for routine CRUD, domain-model navigation, and transactions where object identity and change tracking provide real value.
- Use raw SQL or a query builder for complex joins, set-based operations, bulk updates, reporting queries, and performance-sensitive paths where the exact plan matters.
- Use projections or DTO queries when you need a few columns and do not want to hydrate full entities.

An ORM can be perfectly appropriate for a complex domain model and still be awkward for a reporting query that aggregates millions of rows. A raw SQL query can be clearer and more efficient for a bulk operation, but it bypasses some of the ORM's change tracking and caching. The decision should be based on the query's shape and the team's ability to maintain it, not on a universal rule.

### The N+1 query problem

The **N+1 query problem** is a classic ORM performance bug. Suppose an application loads N orders and then, for each order, accesses its customer's name. If the relationship is lazy, the first query loads the N orders; each of the N customer accesses issues another query. The result is 1 query for the orders plus N queries for customers — hence N+1.

The N+1 pattern is easy to miss in development because the dataset is small. In production, it can turn a page that should issue two queries into hundreds or thousands of round trips. The cost is not only the query count; it is the network latency, database parsing, and connection-pool pressure.

### Fixing N+1

Several approaches can eliminate or reduce N+1:

- **Join fetch:** `JOIN FETCH` in JPQL or a `@EntityGraph` can load the related entities in the same query. The trade-off is that the join can duplicate parent rows when there are multiple children; the ORM may need distinct or a projection to handle it correctly.
- **Batch fetching:** Hibernate can fetch multiple lazy collections in one query using an `IN` clause, reducing the N+1 pattern to a smaller number of queries.
- **Eager loading:** setting `fetch = Eager` loads the relationship immediately. This is often a blunt instrument: it loads data even when it is not needed and can create its own over-fetching problem.
- **Projections:** query only the columns the use case needs, avoiding entity hydration entirely.

The best fix depends on the access pattern. A join fetch is appropriate when the page always needs the relationship; batch fetching is a useful compromise; a projection is best when the UI needs a summary rather than a full object graph.

### Lazy versus eager loading

**Lazy loading** defers the database work until the relationship is actually accessed. It avoids loading unnecessary data, but it creates the risk of N+1 queries and `LazyInitializationException` if the entity is used outside its persistence context. **Eager loading** fetches the relationship with the parent query. It simplifies access but may load far more data than the use case requires, especially when a parent has many children.

A common production pattern is to keep relationships lazy by default and explicitly fetch what the use case needs. This preserves flexibility and avoids accidental cartesian products. Eager loading is not inherently wrong, but it should be a deliberate decision tied to a known access pattern.

## 8.5 Transactions with `@Transactional`

In Spring, `@Transactional` declares that a method should run within a database transaction. The annotation is applied to a public method on a Spring-managed bean; Spring creates a proxy that begins the transaction before the method and commits or rolls back after it returns. This is convenient, but the proxy-based behavior has consequences.

### Self-invocation

If a method calls another `@Transactional` method in the same class, the call does not go through the Spring proxy. The inner method's annotation is ignored; it runs in the outer method's transaction, or no transaction if there is no outer boundary. A common bug is to annotate a private helper method and assume it creates its own transaction. The fix is to move the transaction boundary to a separate bean, or to structure the code so the outer method is the boundary.

### Rollback rules

By default, Spring rolls back a transaction when a `RuntimeException` or `Error` escapes the method. Checked exceptions are not rolled back by default, which can be surprising. A method that catches a checked exception and returns normally may commit partial work. The annotation can be configured with `rollbackFor` to include specific checked exceptions. This is a policy decision: sometimes a checked exception represents a recoverable condition and the transaction should commit; sometimes it represents a failure that should roll back.

### Propagation

Transaction propagation controls what happens when a transactional method calls another transactional method. `REQUIRED` joins the existing transaction; `REQUIRES_NEW` suspends it and starts a new one; `NESTED` uses a savepoint within the existing transaction. Propagation is not a tool for making distributed transactions atomic. It is a way to manage local transaction boundaries. A `REQUIRES_NEW` call commits independently, even if the outer transaction later rolls back.

### Read-only transactions

`@Transactional(readOnly = true)` tells the persistence provider that the transaction will not modify data. The database may optimize buffer handling or connection state, and ORM flush behavior may change. It is a hint, not a security boundary. A read-only transaction does not prevent a bug from issuing an update; it communicates intent and can improve efficiency.

## 8.6 Optimistic locking with `@Version`

Optimistic concurrency control assumes conflicts are rare. In a JPA entity, a `@Version` field is typically an integer that the database increments on every update. When the application loads an entity, it records the version. At flush time, Hibernate includes the version in the `UPDATE` statement:

```sql
UPDATE accounts
SET balance = ?, version = version + 1
WHERE id = ? AND version = ?;
```

If another transaction updated the row after the entity was loaded, the version no longer matches. The update affects zero rows, and Hibernate throws an `OptimisticLockException`. The application can catch the exception and retry the operation, perhaps after reloading the entity.

Optimistic locking is efficient when conflicts are rare: no lock is held while an application thread is deciding what to do. Under heavy contention, many transactions may repeatedly fail and retry, wasting work. It is also a correctness mechanism, not just a performance feature. The version check prevents a stale write from silently overwriting a newer update.

### What the version field represents

The version column is not necessarily a business version number shown to users. It is an internal concurrency token. It increments on every update, including updates that do not change the business-relevant fields, depending on the provider's behavior. The application should not interpret it as a semantic revision count unless it explicitly manages that meaning.

## 8.7 Pessimistic locking

Pessimistic locking prevents conflicts by acquiring a lock before the read-modify-write sequence. In JPA, a query can request a lock:

```sql
SELECT *
FROM accounts
WHERE id = :id
FOR UPDATE;
```

The selected row is locked until the transaction ends. Another transaction attempting to update the same row waits. Pessimistic locking is appropriate when contention is high and aborting/retrying would be wasteful or unacceptable. It is also useful for a workflow that must inspect a row and then make a decision based on its current state, such as a payment authorization.

Pessimistic locks have costs. They hold database resources and reduce concurrency; they can create deadlocks if transactions acquire rows in different orders; and they can make a slow application thread block other requests. A lock should be held for the shortest time necessary. Locking a row while calling an external service or waiting on user input is usually a mistake.

### Lock ordering and deadlocks

If two transactions lock rows in different orders, they can deadlock. A consistent ordering — for example, always locking accounts by ascending ID — reduces the risk. Database deadlock detection can abort one transaction, but the application must still handle the failure and retry. Deadlock avoidance is a design problem, not only a database configuration problem.

## 8.8 Idempotency and duplicate prevention

An operation is **idempotent** if repeating it has the same effect as performing it once. Retrying a `GET` is naturally idempotent. Retrying a payment is not, unless the payment system recognizes the retry as the same logical operation. Idempotency is essential in distributed systems because network timeouts make it impossible to distinguish "the request failed" from "the request succeeded but the response was lost."

A common pattern is an **idempotency key**: the client generates a unique key for a logical operation and sends it with the request. The server stores the key and the result in the same transaction as the business change. If the client retries with the same key, the server returns the stored result instead of applying the operation again. A database unique constraint on the key is often the strongest enforcement:

```sql
CREATE TABLE payment_requests (
    idempotency_key TEXT PRIMARY KEY,
    order_id        BIGINT NOT NULL,
    amount_cents    BIGINT NOT NULL,
    status          TEXT NOT NULL,
    response_body   JSONB
);
```

The application attempts to insert the key; if the key already exists, it treats the request as a replay. The exact implementation depends on the database and the workflow, but the principle is stable: **deduplication and business state changes must be atomic with respect to the same logical operation.**

### Idempotency is not the same as "retry and hope"

A retry without an idempotency key can double-charge a customer. A retry with a key but no transactional boundary can create a payment record and then fail to update the order, leaving inconsistent state. A retry that always creates a new key is not a retry; it is a new operation. Idempotency requires designing the operation, its storage, and its side effects together.

## 8.9 Preventing duplicate payments

A payment flow combines several risks: the client may retry, the network may time out after the provider accepted the charge, and the application may process the same request twice under high concurrency. A robust design usually has several layers:

1. **A unique idempotency key** for the logical payment request, enforced by a database constraint.
2. **A state machine** for the payment record, with states such as `pending`, `authorized`, `captured`, `failed`, and `refunded`. Invalid transitions are rejected.
3. **A conditional update** when changing state, so two workers cannot both move a payment from `pending` to `captured`.
4. **An external provider idempotency key** where the payment processor supports one, so a retry does not create a second charge.
5. **Reconciliation** for cases where the application and the provider disagree, such as an unknown timeout.

A common anti-pattern is to check "does a payment exist?" in application code and then insert it. Two concurrent requests can both pass the check before either inserts, producing duplicate payments. A unique constraint or a conditional insert closes that race. The database's atomicity and constraint enforcement are part of the correctness mechanism, not just an optimization.

## 8.10 A concurrency example: the last item in stock

Suppose an inventory row has `quantity = 1`, and two customers submit orders at the same time. A naive application flow might:

1. Read `quantity = 1`.
2. Decide the item is available.
3. Insert an order.
4. Update `quantity = quantity - 1`.

Both requests can read 1 before either updates, both insert orders, and the final quantity becomes -1 or 0 with two orders for one item. The fix is to make the check and the decrement atomic. One approach is a conditional update:

```sql
UPDATE inventory
SET quantity = quantity - 1
WHERE product_id = 7 AND quantity >= 1;
```

If the update affects zero rows, the request has lost the race and should fail or retry. Another approach is to lock the row with `SELECT ... FOR UPDATE` before checking and decrementing. The conditional update is often preferable because it avoids holding a lock while the application performs other work, but the right choice depends on the surrounding transaction and database.

This example shows why "read, check, write" is not automatically safe. The read and the write must be protected by a transaction or an atomic operation that prevents another writer from changing the row in between.

## 8.11 Distributed consistency and the outbox pattern

A single database transaction can keep its tables consistent. A transaction that spans a database and an external service cannot use the same atomic guarantee. If the application writes a payment record and then calls an external email service, the database commit may succeed while the email call fails; or the email may be sent before the database commit is rolled back. Coordinating these systems requires a deliberate pattern.

One common approach is the **outbox pattern**. The application writes the business change and an outbox event in the same database transaction. A separate process reads the outbox and delivers the event to the external system, marking it as delivered. This preserves an atomic record of the intent to publish, even if the external call fails. It does not make the external system transactional; it makes retries and reconciliation explicit.

Another approach is a **saga** or compensating-transaction pattern: a sequence of local transactions, each with a compensating action if a later step fails. Sagas are useful for long-running business workflows, but they require careful design because a compensation is not the same as a database rollback. These patterns belong to distributed-systems design, but they grow directly out of the transaction boundaries discussed in this chapter.

## 8.12 How to explain this in an interview

A concise answer might be:

> "Spring Boot sits on top of JDBC and a connection pool; JPA and Hibernate add object-relational mapping and change tracking. The ORM is useful for routine CRUD, but it can hide query counts: the N+1 problem occurs when lazy relationships are accessed one row at a time. `@Transactional` defines a database transaction at a proxy boundary, but self-invocation does not create a new transaction, and rollback rules depend on the exception type. Optimistic locking uses a version column to detect stale writes; pessimistic locking uses `SELECT ... FOR UPDATE` to block concurrent writers. For payments, idempotency keys and unique constraints prevent duplicate charges, while an outbox or reconciliation process handles the boundary between the database and external services."

If the interviewer asks why an ORM query is slow, do not assume the ORM is at fault. Ask how many queries it issues, what plan each query uses, and whether the access pattern causes N+1 or over-fetching. The right answer may be a join fetch, a projection, an index, or a raw SQL query.

## 8.13 Common misconceptions

**"`@Transactional` makes the method thread-safe."** It defines a database transaction boundary; it does not make shared Java objects safe for concurrent access. Synchronization or immutable state is still needed for in-process concurrency.

**"A transaction can span multiple databases atomically by default."** A local transaction is scoped to one database (or one transaction manager's resource set). Coordinating multiple databases requires distributed transaction protocols or compensating workflows.

**"The ORM eliminates SQL."** The ORM generates SQL. Understanding the generated queries is essential for performance tuning.

**"Lazy loading is always better."** Lazy loading avoids unnecessary data but can create N+1 queries and lifecycle errors. Eager loading can be appropriate when the relationship is always needed.

**"Optimistic locking never blocks."** It avoids long-held locks, but it can cause retries and wasted work under contention. It also does not prevent every conflict; it detects a stale update and forces the application to handle it.

**"A unique constraint is only for data quality."** It can also be the core of duplicate prevention. A unique idempotency key turns a race into a deterministic replay.

## 8.14 Key takeaways

- Spring Boot's data stack layers application code over JDBC, a connection pool, and the database; the abstractions are useful but not free.
- Connection pools reuse expensive sessions and bound concurrency; transactions should not hold connections while waiting on slow external work.
- JPA/Hibernate map objects to tables and track changes, but the generated SQL and query count still matter.
- The N+1 problem is a common ORM performance bug; join fetch, batch fetching, and projections are common remedies.
- `@Transactional` defines a local transaction boundary through a Spring proxy; self-invocation and exception types affect its behavior.
- Optimistic locking detects stale writes with a version check; pessimistic locking prevents them with row locks.
- Idempotency keys, unique constraints, and state machines are essential for safe payment and retry workflows.
- Cross-system consistency requires explicit patterns such as outbox, saga, or reconciliation; a single local transaction cannot span an external service.

## Chapter 8 question bank

### Basic

**1. How does Spring Boot connect to a database?**

Spring Boot auto-configures a `DataSource` from the connection properties, typically backed by a JDBC driver and a connection pool such as HikariCP. The application obtains connections through the `DataSource` or through a higher-level abstraction such as `JdbcTemplate` or JPA. The pool manages the connection lifecycle; the application is responsible for committing or rolling back transactions.

**Follow-up:** Why not create a new database connection for every request?**

**Follow-up answer:** Establishing a connection involves network round trips, authentication, and server-side state. Doing that per request adds latency and can overwhelm the database. A pool reuses existing connections and bounds the number of concurrent sessions.

**2. What is JDBC?**

JDBC is the Java API for executing SQL against a relational database. A program obtains a `Connection`, creates a `Statement` or `PreparedStatement`, binds parameters, executes the query, and processes a `ResultSet`. It is low-level but explicit about connection and statement lifecycle.

**Follow-up:** Why use `PreparedStatement` instead of string concatenation?**

**Follow-up answer:** `PreparedStatement` binds parameters separately from the SQL text, which avoids quoting and escaping errors and mitigates SQL injection. It also allows the driver and database to optimize the statement. String concatenation of untrusted values is dangerous and hard to audit.

**3. What is JPA?**

JPA is a specification for mapping Java objects to relational tables and managing their persistence. Hibernate is a common implementation. An entity class represents a table; fields represent columns; relationships represent foreign-key associations. The ORM translates object operations into SQL and tracks changes within a persistence context.

**Follow-up:** Is JPA a database?**

**Follow-up answer:** No. JPA is an abstraction and API specification; the database is a separate system. The ORM generates SQL and relies on the database for storage, constraints, transactions, and concurrency control.

**4. What is the N+1 query problem?**

The N+1 problem occurs when an application loads N parent objects with one query and then triggers a separate query for each parent's lazy relationship. The result is N additional queries. It multiplies round trips and can turn a page that should issue two queries into hundreds.

**Follow-up:** What is a common fix?**

**Follow-up answer:** A join fetch or entity graph can load the relationship in the same query; batch fetching can reduce the N+1 pattern to a smaller number of queries; a projection can avoid hydrating full entities when only a few columns are needed.

**5. What is lazy loading?**

Lazy loading defers fetching a related entity or collection until it is actually accessed. It avoids loading unnecessary data, but it can create N+1 queries and cause errors if the relationship is accessed outside the persistence context. Lazy loading is a performance tool, not a guarantee that the query count is acceptable.

**Follow-up:** When is eager loading reasonable?**

**Follow-up answer:** When the relationship is always needed for a particular use case and loading it eagerly simplifies the query. Eager loading every relationship is usually wasteful because it fetches data that the request may never use.

**6. What does `@Transactional` do?**

`@Transactional` declares that a method should run within a database transaction. Spring creates a proxy that begins the transaction before the method and commits or rolls back after it returns. The annotation is a boundary declaration; the database still enforces atomicity and isolation.

**Follow-up:** Does `@Transactional` make the method thread-safe?**

**Follow-up answer:** No. It defines a database transaction, not a synchronization boundary for shared Java objects. Two threads can still interleave outside the transaction or modify shared in-memory state concurrently.

**7. What is optimistic locking?**

Optimistic locking assumes conflicts are rare. The application reads a row with a version value, computes a change, and attempts an update conditioned on that version. If another transaction changed the row first, the update affects zero rows and the application retries. In JPA, `@Version` is a common way to implement this.

**Follow-up:** What happens if the version check fails?**

**Follow-up answer:** Hibernate throws an `OptimisticLockException`. The application can reload the row and retry the operation, or report a conflict to the user. The retry must be safe; if the operation has external side effects, it should not repeat them blindly.

**8. What is pessimistic locking?**

Pessimistic locking acquires a database lock before the read-modify-write sequence, preventing another transaction from changing the row until the lock is released. A query such as `SELECT ... FOR UPDATE` is a common example. It is appropriate when contention is high and waiting is preferable to repeated aborts.

**Follow-up:** What is the main cost of pessimistic locking?**

**Follow-up answer:** It reduces concurrency and can create deadlocks if locks are acquired in inconsistent orders. A slow transaction holding a lock can block many others, so lock scope and duration matter.

**9. What is an idempotency key?**

An idempotency key is a unique value that identifies a logical operation. If the client retries the request with the same key, the server recognizes it as a replay and returns the original result instead of applying the operation again. It is essential for payments and other non-idempotent operations where timeouts make it impossible to distinguish failure from success.

**Follow-up:** How is the key enforced?**

**Follow-up answer:** Usually with a unique constraint in the database. The application attempts to insert the key and the business change in the same transaction; a duplicate key means the operation was already processed. The application then returns the stored response.

**10. What is the difference between an ORM and raw SQL?**

An ORM maps objects to tables and generates SQL, reducing boilerplate and integrating change tracking. Raw SQL gives the developer explicit control over queries, joins, and execution plans. The choice is contextual: an ORM is often useful for routine CRUD, while raw SQL can be clearer and more efficient for complex reporting or bulk operations.

**Follow-up:** Does using an ORM mean SQL is unnecessary?**

**Follow-up answer:** No. The ORM generates SQL, and understanding that SQL is essential for diagnosing performance problems. Raw SQL is still appropriate for queries that the ORM handles poorly.

### Intermediate

**11. Why can a lazy relationship cause `LazyInitializationException`?**

A lazy proxy needs to be accessed while its persistence context is still active. If the entity is detached from the session — for example, after a transaction ends — accessing the proxy may fail because the runtime can no longer fetch the related data. The fix is to load the relationship inside the transaction, use an explicit fetch, or design the API to return a projection.

**Follow-up:** Is that a bug in the ORM?**

**Follow-up answer:** It is a consequence of lazy loading's lifecycle. The ORM cannot fetch data outside the session; the application must ensure the relationship is loaded before detachment or keep it open longer. Understanding the persistence context is part of the fix.

**12. How would you diagnose an endpoint that is slow only when the database is under load?**

Check the query count and execution plan, then look at database wait events: lock waits, connection-pool waits, or I/O contention. A query that is fast in isolation may queue behind other transactions. Thread dumps can show whether application threads are waiting on database calls. The fix may be an index, a shorter transaction, a connection-pool adjustment, or a query rewrite.

**Follow-up:** Why not simply increase the connection pool?**

**Follow-up answer:** More connections can increase database contention and context switching. If the database is already saturated, a larger pool may make latency worse. The pool size should match the database's capacity and the workload's concurrency, not just the application's thread count.

**13. How does `@Transactional` handle a checked exception?**

By default, Spring rolls back on unchecked exceptions (`RuntimeException` and `Error`) that escape the method. A checked exception that escapes normally does not trigger a rollback unless the annotation is configured with `rollbackFor`. This default is a policy choice; a checked exception may represent a recoverable condition, or it may indicate that the transaction should be aborted.

**Follow-up:** What if a method catches an exception internally?**

**Follow-up answer:** If the method catches the exception and returns normally, the transaction commits unless it explicitly marks rollback-only. Catching an exception does not automatically undo work. The application must decide whether to continue, retry, or roll back.

**14. Why can a join fetch produce duplicate rows?**

A join fetch joins a parent to its children. If a parent has multiple children, the join produces one row per child. The ORM may deduplicate parent entities in memory, but the database still processes the extra rows. For large collections, this can increase query cost and memory use; a projection or a separate batched query may be more efficient.

**Follow-up:** When is a join fetch still the right choice?**

**Follow-up answer:** When the page always needs the relationship and the collection is small or bounded. It avoids N+1 queries and keeps the access path simple. The key is to know the cardinality and avoid fetching an unbounded collection through a join.

**15. How would you prevent duplicate orders when a client retries a `POST`?**

Use an idempotency key associated with the order creation. The server stores the key and the resulting order identifier in a table with a unique constraint. On a retry, the server finds the existing key and returns the original order instead of creating another. The order creation and the idempotency record should be committed in the same transaction. A client-generated key or a server-generated request ID can work, depending on the protocol.

**Follow-up:** Why is a unique constraint better than checking for the key first?**

**Follow-up answer:** The check and insert are not atomic; two concurrent retries can both see no record and both insert. A unique constraint makes the duplicate impossible at the storage layer, and the application handles the conflict as a replay.

### Advanced

**16. How would you handle a `SELECT ... FOR UPDATE` query that waits too long?**

Investigate why the row is locked: a long transaction, a missing index causing a broader lock, or a lock-order conflict. A `FOR UPDATE` query waits for the holder to commit or roll back. You can use `FOR UPDATE NOWAIT` or `SKIP LOCKED` in some workflows, but those choices change the application's behavior; they are not general fixes. The durable solution is to shorten transactions, reduce lock scope, and acquire rows in a consistent order.

**Follow-up:** Why can an index make a `FOR UPDATE` query lock more rows than expected?**

**Follow-up answer:** If the query's predicate is not selective or the index leads to a broad scan, the query may lock many rows. A poorly chosen plan can increase the lock footprint even if the table is large. Inspecting the execution plan and the affected row count is important.

**17. How would you design a payment flow that survives a database outage?**

The application should fail safely rather than partially commit. If the database is unavailable, the payment request should be rejected or queued with a durable record, not charged without a corresponding order. A queue or outbox can decouple intake from processing; the provider call should use an idempotency key. Recovery must reconcile payments and orders after the database returns. The design prioritizes correctness and explicit recovery over pretending the outage did not happen.

**Follow-up:** Is a retry queue enough?**

**Follow-up answer:** A queue helps with throughput and decoupling, but it does not by itself solve atomicity between the queue and the database. The enqueue and the business state change need a durable relationship, and the consumer needs idempotency. A queue is a component, not a complete consistency strategy.

**18. How would you detect an N+1 problem in production?**

Look for a high query count per request, repeated SQL statements with similar shapes, and a page latency that scales with the number of parent rows. Database metrics such as queries per second and connection usage can reveal the pattern. A profiler or ORM statistics can confirm it. A heap or trace sample may show the repeated relationship access. The fix is usually a join fetch, batch fetching, or a projection.

**Follow-up:** Could an N+1 pattern be intentional?**

**Follow-up answer:** Sometimes an application accepts extra queries for simplicity or to avoid over-fetching. That is a trade-off, not automatically a bug. The concern is unbounded query counts and latency under load; a small, bounded number of extra queries may be acceptable.

**19. Why can an ORM's generated SQL be harder to optimize than hand-written SQL?**

The ORM must support a general object model and may not know the exact access pattern the application needs. It may generate joins, subqueries, or multiple round trips that are correct but not optimal. Hand-written SQL can express a specific access path, projection, or hint. The trade-off is portability, maintainability, and the risk of bypassing ORM features.

**Follow-up:** Should you always replace ORM queries with raw SQL?**

**Follow-up answer:** No. Start with the ORM's query and measure it. If it is slow, inspect the generated SQL and plan. Use raw SQL or a projection where the ORM's abstraction is genuinely limiting, not merely because it is unfamiliar.

**20. How would you ensure a transaction does not hold a connection while calling an external service?**

Structure the code so the database transaction covers only the database work. Commit or roll back before making the external call, then use a state machine to record the outcome. If the external call must happen before the commit, keep it short and treat the call as part of the transaction's critical section; otherwise, the connection and locks are held for the external service's latency. For longer workflows, use an outbox or saga pattern.

**Follow-up:** What is the risk of committing before the external call?**

**Follow-up answer:** The database state may be committed while the external call fails, leaving an intermediate business state. That is acceptable only if the state machine and reconciliation process can handle it. The alternative — holding the transaction open — can exhaust the connection pool and create deadlocks. The right design makes the intermediate state explicit and recoverable.

### Follow-up questions interviewers may ask

**Can a transaction be rolled back after `COMMIT`?** Not in the ordinary sense. A compensating transaction can reverse a business effect, but it is a new transaction. Point-in-time recovery can restore an earlier database state, but that is a recovery operation, not a rollback.

**Does `@Transactional(readOnly = true)` guarantee no writes?** No. It is a hint that can affect flushing and connection behavior. It does not enforce a security boundary; application code must still be correct.

**Is an ORM always slower than raw SQL?** No. A well-tuned ORM query can be as fast as hand-written SQL, and raw SQL can be slower if it is poorly indexed. The difference is usually in the query shape and execution plan, not the API category.

**Can optimistic locking eliminate lost updates?** It detects them and forces a retry; it does not prevent the first conflict. Under high contention, many retries can waste work. Pessimistic locking or an atomic update may be more appropriate for hot rows.

**21. What is the difference between `@Version` and a database-level unique constraint for concurrency?**

`@Version` implements optimistic concurrency: it detects a stale update and causes a retry. A unique constraint prevents duplicate values or duplicate logical operations. They solve different problems. A version column does not prevent two requests from creating the same order; an idempotency key does. A unique constraint does not by itself resolve a lost update; a version check or an atomic update does.

**Follow-up:** Can both be used together?**

**Follow-up answer:** Yes. A payment workflow might use a unique idempotency key to prevent duplicate charges and a version column to serialize state transitions. Each mechanism protects a different invariant; combining them is common.

**22. How would you handle a database connection leak?**

Look for connections that are checked out and never returned: missing `finally` blocks, exceptions that skip cleanup, early returns, or transaction methods that throw after acquiring a connection. Connection-pool metrics showing a steady increase in active connections that do not return to idle are a strong signal. Thread dumps can show threads waiting for a connection while holding one. The fix is to use framework-managed transactions where possible and ensure resources are released on every path.

**Follow-up:** Is a connection leak the same as a transaction leak?**

**Follow-up answer:** They are related but not identical. A connection leak means a connection is not returned to the pool; a transaction leak means a transaction remains open, often holding locks. A transaction leak can lead to a connection leak, but a connection can also be held without a database transaction. Both should be treated as resource-management bugs.

**23. Why can an ORM hide a query's cost?**

The ORM translates object operations into SQL, often lazily and at unpredictable times. A single method call may trigger several queries; a relationship access may trigger another; a flush may issue updates. The developer sees high-level operations, not the SQL or the number of round trips. That abstraction is convenient, but it makes performance reasoning harder unless the generated queries are visible.

**Follow-up:** How can you make the ORM's behavior more transparent?**

**Follow-up answer:** Enable SQL logging in development, use query statistics or a profiler, and inspect the execution plan for the generated statements. Add explicit fetch strategies or projections for known hot paths. The goal is not to distrust the ORM; it is to make the cost visible enough to manage.

**24. What is the difference between optimistic and pessimistic locking in terms of user experience?**

Optimistic locking lets users work without waiting for a lock; if they conflict, they may see a retry or a conflict message. Pessimistic locking blocks other writers, so a user may wait longer but is less likely to have their work rejected. The better experience depends on contention and the cost of the operation. A short form may tolerate an optimistic retry; a high-value inventory reservation may prefer a brief pessimistic wait.

**Follow-up:** Can optimistic locking cause a user to lose work?**

**Follow-up answer:** It can if the application discards the user's changes after a conflict. A well-designed system reloads the latest state, explains the conflict, and lets the user reconcile or retry. The lock strategy is not the only factor; the UI and error handling determine whether the experience is acceptable.

**25. How would you test that a transaction is truly atomic?**

Inject a failure between statements — for example, force an exception on the second insert — and verify that the first insert is not visible afterward. Test the failure paths, not just the happy path: constraint violations, connection loss, and rollback after a savepoint. In a concurrent test, run two transactions that partially overlap and check that the database never exposes an intermediate state. The test should assert on committed state, not on the application's exception handling alone.
