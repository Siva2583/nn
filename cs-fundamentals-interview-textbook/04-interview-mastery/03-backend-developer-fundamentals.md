# Section C — Backend Developer CS Fundamentals

Backend engineering is where the three subjects meet. A single HTTP request may involve a TCP connection, a thread pool, a database transaction, a cache, and an external service. The interviewer does not usually test these subjects in isolation for a backend role; they test whether you can trace a request across layers and reason about where latency, inconsistency, or failure comes from.

This section synthesizes the material into a backend-oriented mental model.

## C.1 The lifecycle of a request

A typical request enters through a load balancer or reverse proxy, reaches an application server, is routed to a handler, acquires a worker thread, performs some computation, accesses a database or cache, calls an external service, and writes a response. At every step, resources are finite:

- The load balancer has a limited number of concurrent connections.
- The application server has a thread pool or event loop with bounded capacity.
- The database has a connection pool, locks, and a buffer cache.
- The external service has its own rate limits and latency profile.

A backend engineer's job is not to maximize any single resource but to keep the whole pipeline within its service-level objectives. A request can be slow because the CPU is busy, because a thread is waiting for a database connection, because a lock is held, because a remote service is slow, or because the response is large. The symptom — high latency — does not identify the layer.

A useful diagnostic habit is to ask where the time is spent and what queue the request is waiting in. Is the request waiting for a thread? A connection? A lock? A network round trip? A CPU? Each queue has different remedies. Adding CPU does not help a request waiting on a lock. Adding threads does not help if every thread is waiting on a database connection pool. Caching helps only if the data is read-heavy and the staleness is acceptable.

## C.2 Concurrency in the backend

Backend concurrency happens at several levels:

- **OS threads** are scheduled onto CPU cores.
- **Application threads** are managed by a thread pool or event loop.
- **Database sessions** execute queries and may hold locks.
- **Network connections** are multiplexed or kept alive.
- **Distributed work** may be split across services.

These levels interact. A thread pool of 200 threads does not create 200 times the database capacity; if each thread holds a connection while waiting, the pool can exhaust the database's connection limit. A non-blocking event loop can handle many connections, but a CPU-bound operation blocks all work on that loop. A reactive stack can improve scalability for I/O-bound workloads, but it does not remove the need for bounded downstream resources.

A key backend principle is to **bound every queue**. Unbounded queues convert a load spike into latency and memory pressure. A bounded queue plus a rejection policy — return `429`, shed load, or block briefly — makes the system's limits explicit. The same principle applies to thread pools, connection pools, retry queues, and in-flight request limits.

## C.3 Transactions and consistency

A backend service often needs a transaction to group several database operations. The transaction boundary should match the business invariant, not an arbitrary method call. For example, an order placement transaction might create the order and its line items; payment authorization may be a separate step with its own state machine. Combining unrelated operations into one long transaction increases lock duration and the chance of contention. Splitting them too far can leave partial state that needs a compensating workflow.

The database's isolation level determines what concurrent transactions can observe. `READ COMMITTED` is a reasonable default for many services, but it is not a universal correctness guarantee. A read-modify-write sequence can lose updates unless it uses an atomic update, a conditional write, or an explicit lock. Optimistic locking with a version column is often a good fit for user-edited records; pessimistic locking is often better for high-contention counters or scarce inventory. The choice should be based on the conflict rate and the cost of a retry, not on a preference for "no locks."

Consistency also extends beyond the database. A payment service may need to coordinate a database record, an external payment provider, and a message queue. A single local transaction cannot make all three atomic. Patterns such as the outbox, saga, and reconciliation exist because distributed consistency is hard. The backend engineer's task is to make failures explicit and recoverable rather than to pretend that a single `COMMIT` can cover every system.

## C.4 Networking and failure handling

Backend services depend on networks, and networks fail in specific ways: connections can be refused, reset, timed out, or silently dropped; DNS can return stale answers; TLS handshakes can fail; load balancers can route to a slow instance. A timeout is not evidence that an operation did not happen. It is a boundary on waiting. The application must decide whether a failed request is safe to retry, and if so, how to make the retry idempotent.

Retries should be bounded and jittered. Immediate, aggressive retries can amplify an outage: every client retries at once, the service remains overloaded, and the retry storm makes recovery harder. Exponential backoff with jitter spreads the load. Circuit breakers can stop calls to a failing dependency for a period, allowing it to recover; bulkheads can isolate resource pools so that one dependency does not consume the entire application's capacity. These patterns are not substitutes for fixing the underlying problem, but they prevent cascading failure.

Security is part of the same lifecycle. Authentication establishes identity; authorization decides access. Transport security protects data in transit; it does not protect against injection, broken access control, or a compromised server. A backend service should validate input at the boundary, enforce authorization on every sensitive operation, use parameterized queries, and treat error messages as potentially sensitive. Security failures are often logical rather than cryptographic: a correctly encrypted endpoint can still leak another user's data if an object identifier is guessed and the query does not scope by tenant or owner.

## C.5 Observability and operations

A backend service that cannot be observed cannot be operated. Metrics, logs, and distributed traces answer different questions. Metrics show aggregate behavior — request rate, error rate, latency percentiles, queue depth, connection-pool usage, database wait time. Logs provide detail about individual events, but high-volume logging can be expensive and can accidentally capture sensitive data. Traces follow a request across service boundaries and reveal where time was spent.

The most useful backend metrics are often queue metrics rather than CPU metrics. Thread-pool queue length, database connection-pool wait time, retry counts, and circuit-breaker state can predict saturation before it becomes a user-visible outage. Tail latency matters: an average that looks healthy can hide a small percentage of very slow requests. Percentile-based dashboards — p50, p95, p99 — are usually more informative than a single mean.

Operational discipline also includes safe deployments. A schema migration should be backward-compatible so that old and new application versions can coexist during a rolling deployment. A load balancer should drain connections before an instance is removed. A feature flag can separate deployment from release. These practices are not separate from CS fundamentals; they are how the fundamentals of concurrency, transactions, and networking appear in production.

## C.6 A backend interview answer template

When asked a broad backend question, a useful structure is:

1. **State the invariant or requirement.** What must not happen? For example, "two requests must not both reserve the last unit."
2. **Identify the layers involved.** Is the risk in the application's shared memory, the database, the network, or the external service?
3. **Choose the narrowest mechanism that enforces the invariant.** A unique constraint may be better than an application check; a conditional update may be better than a long lock; an idempotency key may be better than an immediate retry.
4. **Explain the failure mode.** What happens under concurrency, timeout, crash, or partial failure?
5. **Mention the trade-off.** What does the mechanism cost in latency, throughput, complexity, or availability?

This structure keeps the answer from becoming a list of technologies. It also demonstrates the judgment that senior backend interviews reward: knowing not only how a mechanism works, but when not to use it.
