# Section E — Mock Interviews

These mocks are simulations, not scripts. In a real interview, the interviewer will adapt to your answers. Use the model answers as benchmarks for completeness, not as text to recite. After each mock, score yourself against the evaluation criteria and identify the one or two weakest mechanisms to review.

A useful rule for all three mocks: **answer the question that was asked, then add one layer of depth.** If asked "what is a thread?", do not begin with a lecture on scheduling. Define it, contrast it with a process, mention shared memory, and stop. If the interviewer follows up, go deeper.

## E.1 Beginner mock: fundamentals and vocabulary

**Format:** 20–25 minutes. The interviewer is testing clarity, basic definitions, and whether you can reason without jargon.

### Question 1 — Program versus process

**Model answer:** A program is a file containing instructions and data. A process is a running instance of that program. The OS creates a process by loading the program, allocating an address space, and establishing execution state. Two copies of the same program can run as two separate processes with independent memory.

**Follow-up:** What happens to a process's memory when it exits?

**Model answer:** The OS reclaims its virtual address space and physical frames. Shared pages may remain mapped by other processes, but the process's private mappings are destroyed. Open file descriptors are closed, and the parent is notified of the exit status.

### Question 2 — Process states

**Model answer:** A process can be newly created, ready to run, currently running, blocked waiting for an event, or terminated. The ready/running distinction is about CPU availability; the blocked state is about a dependency such as I/O or a lock. A blocked process is not consuming CPU while it waits.

**Follow-up:** Can a process be both ready and blocked?

**Model answer:** Not in the usual model. A process that is waiting for an event is blocked; when the event occurs, it moves to ready and waits for a CPU. Some systems have more granular states, but the essential distinction remains.

### Question 3 — Threads versus processes

**Model answer:** Threads share the process's address space, heap, file descriptors, and other resources, while each thread has its own stack, registers, and program counter. Processes are isolated from one another by the kernel's virtual-memory mappings. Threads communicate easily through shared memory, but that also makes data races possible.

**Follow-up:** Why does a thread need its own stack?

**Model answer:** Each thread has its own call chain and local variables. A shared stack would mix return addresses and frames from different execution paths, making normal function calls impossible.

### Question 4 — Race condition

**Model answer:** A race condition occurs when the result depends on the interleaving of operations on shared mutable state. A typical example is two threads incrementing a counter: both read the same old value, both add one, and one result is lost. The fix is to make the entire read-modify-write atomic, using a lock, an atomic class, or a database transaction, depending on the scope.

**Follow-up:** Would declaring the counter `volatile` fix it?

**Model answer:** No. `volatile` provides visibility and ordering, but `counter++` is still a compound operation. Two threads can still lose an update. You need an atomic increment or mutual exclusion.

### Question 5 — Mutex versus semaphore

**Model answer:** A mutex is a lock with ownership: the thread that acquires it releases it, and it provides exclusive access. A semaphore is a counter with atomic wait and signal operations; it can represent multiple permits and does not inherently track ownership. A binary semaphore can provide mutual exclusion, but its signaling semantics are different from a mutex.

**Follow-up:** Give a use case for a counting semaphore.

**Model answer:** A connection pool with ten database connections can be modeled with a counting semaphore initialized to ten. Each thread acquires a permit before checking out a connection and releases it afterward. The semaphore limits simultaneous checkouts without storing the connections itself.

### Question 6 — Deadlock conditions

**Model answer:** The four necessary conditions are mutual exclusion, hold and wait, no preemption, and circular wait. They are necessary but not sufficient. A classic example is two threads each holding one lock and waiting for the other's lock. Prevention breaks one condition, such as imposing a global lock order; detection finds the cycle and aborts a victim.

**Follow-up:** Is waiting for a slow database query a deadlock?

**Model answer:** Not by itself. It is lock contention or a slow dependency. A deadlock requires a cycle of waits in which no participant can proceed. If one transaction holds a lock while waiting for a query, other transactions may wait for a long time, but the situation is not necessarily a deadlock.

### Question 7 — Virtual memory

**Model answer:** Virtual memory gives each process a private logical address space. The MMU translates virtual pages to physical frames using page tables, and the OS can keep only part of a process's pages in RAM. Pages not resident are loaded on demand from a backing store. This provides isolation, relocation, and the illusion of a large contiguous address space.

**Follow-up:** Is virtual memory the same as swap?

**Model answer:** No. Swap is one backing-store mechanism for moving pages out of RAM. Virtual memory is the address-space abstraction; a system can use virtual memory with little or no swap, and swap can exist without a full virtual-memory design.

### Question 8 — Page fault

**Model answer:** A page fault is a trap raised when a process accesses a page that is not currently mapped or not present in memory. The kernel's handler validates the access, loads the page if needed, updates the page table, and resumes the instruction. A minor fault may not require disk I/O; a major fault does.

**Follow-up:** Is a page fault always an error?

**Model answer:** No. Demand paging, copy-on-write, and lazy allocation use page faults as normal mechanisms. An invalid access is a fault that indicates a protection violation or an unmapped address.

### Question 9 — File system versus DBMS

**Model answer:** A file system organizes bytes into named files and manages blocks, metadata, and permissions. A DBMS adds a data model, declarative queries, record-level constraints, transactional concurrency control, and recovery. A DBMS often uses the file system as its storage layer, but it provides guarantees that the file system alone does not.

**Follow-up:** Why not store database tables as ordinary files?**

**Model answer:** You could, but you would have to implement indexing, locking, crash recovery, and query execution yourself. A DBMS provides those mechanisms as a tested foundation and lets the storage layout change without changing application queries.

### Question 10 — Primary and foreign keys

**Model answer:** A primary key uniquely identifies rows in a table and is typically non-null. A foreign key is a column or set of columns that references a candidate key in another table, enforcing referential integrity. The foreign key prevents an order from referencing a customer that does not exist, subject to the configured delete and update actions.

**Follow-up:** Can a foreign key be null?

**Model answer:** Yes, if the column is nullable. A null foreign key means there is no reference; it does not mean a reference to a null row.

### Question 11 — Indexes

**Model answer:** An index is a secondary structure that maps key values to row locations, allowing the database to avoid scanning the entire table for selective queries. A B-tree index keeps keys ordered and supports equality and range predicates. Indexes speed reads but add storage and write-maintenance cost.

**Follow-up:** Why not index every column?

**Model answer:** Every index must be updated on writes, consumes disk and memory, and can slow insert-heavy workloads. Indexing every column creates a maintenance burden without necessarily improving read performance. Indexes should be chosen based on query patterns.

### Question 12 — Transactions

**Model answer:** A transaction is a unit of work that commits entirely or rolls back entirely. It groups multiple statements so that a failure does not leave a partially applied state. ACID describes the guarantees: atomicity, consistency, isolation, and durability. The database implements atomicity and durability with transaction logs and recovery.

**Follow-up:** What is the difference between COMMIT and ROLLBACK?

**Model answer:** `COMMIT` makes the changes durable and visible according to the isolation rules. `ROLLBACK` aborts the transaction and undoes its changes. A savepoint allows a partial rollback within a transaction without discarding the whole unit.

### Evaluation criteria

- Definitions are accurate and concise.
- The candidate distinguishes concepts that are often conflated: process/thread, mutex/semaphore, virtual memory/swap, index/table.
- Examples are concrete but not rambling.
- The candidate admits uncertainty rather than inventing details.
- Answers connect mechanisms to consequences, not just labels.

## E.2 Intermediate mock: mechanisms and trade-offs

**Format:** 35–45 minutes. The interviewer expects precise reasoning, some quantitative thinking, and the ability to discuss production implications.

### Question 1 — Scheduling metrics and round-robin

**Model answer:** Waiting time measures time in the ready queue; turnaround time includes execution; response time measures the delay until first execution. Round robin gives each process a time slice and improves response time, but a small quantum increases context-switch overhead. The right quantum balances responsiveness against the cost of switching.

**Follow-up:** Why can round robin have a worse average waiting time than SJF?

**Model answer:** SJF optimizes average waiting time when burst times are known by finishing short jobs first. Round robin optimizes fairness and response time, not average waiting time. A long job may receive many turns while short jobs wait their turn, which can increase the average.

### Question 2 — MVCC and locking

**Model answer:** MVCC keeps multiple row versions so readers can see a consistent snapshot without blocking writers. Writers still coordinate conflicting updates with row-level locks. PostgreSQL uses MVCC for visibility and row locks for write conflicts; a `SELECT ... FOR UPDATE` explicitly serializes a read-modify-write sequence.

**Follow-up:** If readers do not block writers, why do deadlocks still occur?

**Model answer:** Deadlocks involve writers waiting for locks held by other writers, not readers waiting for snapshots. Two transactions can acquire row locks in different orders and wait on each other. MVCC does not remove that cycle; the database detects it and aborts a victim.

### Question 3 — Isolation anomalies

**Model answer:** A dirty read sees uncommitted data. A non-repeatable read sees the same row change between reads. A phantom read sees a new row appear in a repeated query. PostgreSQL's `READ COMMITTED` prevents dirty reads but allows later statements to see new commits; `REPEATABLE READ` gives a stable snapshot; `SERIALIZABLE` prevents write skew and may abort transactions.

**Follow-up:** Why is `REPEATABLE READ` not the same as `SERIALIZABLE`?

**Model answer:** Snapshot isolation can allow write skew: two transactions read overlapping data, each writes a different row, and their combined result violates an invariant. Serializable isolation detects such conflicts and ensures an equivalent serial execution, often by aborting one transaction.

### Question 4 — Composite indexes and query plans

**Model answer:** An index on `(customer_id, created_at)` can efficiently serve queries that filter by customer and order by date. It generally cannot serve a query that filters only by `created_at`, because the leading column is not constrained. The leftmost-prefix rule describes the efficient access path; the optimizer may still choose a full index scan, but that is often not selective enough.

**Follow-up:** How would you diagnose a query that ignores a useful index?

**Model answer:** Inspect `EXPLAIN ANALYZE`, check estimated versus actual rows, verify that the predicate is sargable, and confirm that the index matches the query's columns and operators. Stale statistics or a low-selectivity predicate may explain why the optimizer prefers a sequential scan.

### Question 5 — The N+1 problem

**Model answer:** An ORM loads a collection of parent entities with one query, then issues a separate query for each parent's lazy relationship. The result is N additional queries. It can be fixed with a join fetch or entity graph, batch fetching, or a projection that queries only the needed columns. Eager loading every relationship is usually a blunt instrument because it over-fetches data.

**Follow-up:** Why can a join fetch produce duplicate parent rows?

**Model answer:** If a parent has multiple children, the join produces one row per child. The ORM may deduplicate entities in memory, but the database still processes the extra rows. For large collections, a projection or a separate batched query may be more efficient.

### Question 6 — `@Transactional` and self-invocation

**Model answer:** Spring's `@Transactional` works through a proxy. When a public method is called on a Spring-managed bean, the proxy begins a transaction before the method and commits or rolls back afterward. If a method calls another `@Transactional` method on the same object, the call bypasses the proxy, so the inner annotation does not start a new transaction. The inner method runs in the outer transaction, or in no transaction if there is no outer boundary.

**Follow-up:** When does Spring roll back by default?

**Model answer:** By default, Spring rolls back on unchecked runtime exceptions and errors, not on checked exceptions that escape normally. The annotation can be configured with `rollbackFor` to include specific checked exceptions. This is a policy choice: some checked exceptions represent recoverable conditions, while others should abort the transaction.

### Question 7 — Flow control versus congestion control

**Model answer:** Flow control protects the receiver's buffer; the receiver advertises a window that limits the sender. Congestion control protects the network; the sender adjusts its congestion window based on loss and delay signals. Both can limit the sender, but they answer different questions: "Can the receiver keep up?" versus "Is the network congested?"

**Follow-up:** Why can TCP not simply send as fast as possible?**

**Model answer:** Sending faster than the network can carry causes queues to build, latency to rise, and eventually loss. Congestion control reduces the sending rate when loss is detected, allowing queues to drain and sharing capacity fairly with other flows.

### Question 8 — HTTP/2 head-of-line blocking

**Model answer:** HTTP/2 multiplexes streams over one TCP connection, so a slow response does not block the application-level ordering of other streams. However, TCP delivers a single ordered byte stream; a lost TCP segment can block all later bytes, including frames for other streams. This is transport-level head-of-line blocking. HTTP/3 over QUIC gives streams independent reliability and ordering, reducing that problem.

**Follow-up:** Does HTTP/2 remove the need for parallel connections?**

**Model answer:** In principle, one connection can carry many streams, so browsers need fewer parallel connections. In practice, connection management, server behavior, and legacy infrastructure still matter. The benefit is not simply "one connection instead of six"; it is the ability to multiplex without application-level blocking.

### Question 9 — DNS resolution and caching

**Model answer:** The browser typically asks a recursive resolver. The resolver checks its cache; on a miss, it queries the root, then the top-level domain, then the authoritative server for the name. The authoritative answer includes a TTL, and the resolver caches it. The browser or operating system may also cache the result. A cached answer can avoid the entire hierarchy.

**Follow-up:** Why can a DNS change take time to propagate?

**Model answer:** Caches hold the old answer until its TTL expires. Different resolvers and networks may see different TTLs or cache states, so propagation is not instantaneous. A shorter TTL speeds propagation but increases query load.

### Question 10 — JWT revocation

**Model answer:** A stateless JWT remains valid until it expires unless the verifier checks additional state. To support immediate revocation, the application can maintain a revocation list, use a token version or session identifier checked against the database, or rotate signing keys. A common compromise is short-lived access tokens plus refresh tokens that can be revoked. The trade-off is between stateless verification and centralized control.

**Follow-up:** Why is a JWT not automatically more secure than a session cookie?

**Model answer:** Both are credentials. A JWT can be stolen, replayed, or accepted with a misconfigured verification algorithm. A session cookie can be stolen too, but it can be revoked server-side. Security depends on storage, transport, expiration, rotation, and verification—not on the token format.

### Evaluation criteria

- The candidate explains mechanisms, not just names.
- Trade-offs are explicit: consistency versus availability, latency versus throughput, statelessness versus revocation.
- Numerical or timeline reasoning is accurate.
- Production implications are considered: retries, monitoring, migrations, and failure modes.
- The candidate can move between database, network, and application layers without losing the thread.

## E.3 Product-company mock: system reasoning and debugging

**Format:** 50–60 minutes. This mock combines fundamentals with a realistic system-design scenario. The interviewer is looking for structured problem-solving, clear assumptions, and the ability to reason under ambiguity.

### Question 1 — Design an order-placement flow

**Prompt:** Design the backend for placing an order in an e-commerce system. The service must create the order, reserve inventory, and coordinate with a payment provider. Explain the transaction boundaries and how you handle failures.

**Model answer:** I would separate the flow into distinct steps with explicit states. The request enters an API gateway or load balancer and reaches an order service. The service validates the request and opens a short database transaction to create the order and its line items and to reserve inventory. The inventory reservation uses a conditional update or a row lock so that the total reserved quantity never exceeds available stock. The transaction commits, producing an `order_pending_payment` state. The payment step uses an idempotency key and calls the provider; its outcome updates the order state to `paid`, `payment_failed`, or `requires_review`. I would not hold the database transaction open while waiting for the provider. A reconciliation process handles timeouts and unknown outcomes.

**Follow-up:** What if the payment succeeds but the database update fails?

**Follow-up answer:** The order may be paid but not marked paid. The reconciliation process queries the provider using the payment identifier or idempotency key and updates the order state. This is why the payment record should store the provider's transaction reference and why retries must be idempotent.

**Follow-up:** How do you prevent overselling?

**Follow-up answer:** The reservation step must be atomic. A conditional update (`quantity >= requested`) or an explicit row lock ensures that concurrent reservations cannot exceed stock. A unique constraint or a reservation table can enforce the same invariant. The application should not rely on a read followed by a separate write.

### Question 2 — Diagnose a latency spike

**Prompt:** A service's p99 latency jumps from 200 ms to 5 seconds during a traffic spike. CPU utilization is 40%, and average latency is only 300 ms. What do you investigate?

**Model answer:** The gap between average and p99 suggests a small fraction of requests are waiting on something. I would check queue depths for thread pools, database connection pools, and downstream clients; lock contention; garbage-collection pauses; and network or DNS latency. A queue that is near saturation can produce a long tail even when average utilization looks moderate. I would also check whether a retry storm is amplifying load.

**Follow-up:** How would you confirm the bottleneck?**

**Follow-up answer:** Distributed traces and metrics can show where time is spent. If threads are blocked waiting for a database connection, the connection-pool wait time will spike. If GC pauses align with the latency tail, GC logs will show it. If a downstream dependency is slow, traces will show a long client-side span. The fix follows the evidence: scale or reduce the downstream pressure, bound queues, add caching, or shed load.

### Question 3 — Duplicate payment under retry

**Prompt:** A client submits a payment request, times out, and retries. The server may have processed the first request. How do you prevent double charging?

**Model answer:** The client sends an idempotency key with the payment request. The server stores the key and the payment result in the same database transaction that creates the payment record, with a unique constraint on the key. A retry with the same key returns the stored result instead of creating a new payment. If the external provider supports idempotency keys, the server passes the same key through. The payment state machine and reconciliation process handle the case where the provider accepted the charge but the response was lost.

**Follow-up:** Why is a unique constraint better than an application-level "check then insert"?**

**Follow-up answer:** The check and insert are not atomic; two concurrent requests can both check, see no payment, and both insert. A unique constraint makes the duplicate impossible at the storage layer, and the application handles the constraint violation as a replay. This is a database-enforced invariant rather than a race-prone convention.

### Question 4 — Database deadlock

**Prompt:** Two checkout transactions update the same two inventory rows in opposite order. The database aborts one with a deadlock error. What do you do?

**Model answer:** Treat the aborted transaction as a retryable conflict. Roll it back, wait briefly with backoff, and retry with a deterministic lock order. The retry must be idempotent, especially if a payment request was already sent. In the longer term, access rows in a consistent order, keep transactions short, and reduce the set of rows locked by one transaction. Deadlock detection is a safety net; consistent ordering is the prevention.

**Follow-up:** Could you simply increase the deadlock timeout?

**Follow-up answer:** A longer timeout may let a temporary wait clear, but it does not break a true cycle. It only delays detection and recovery, and it may allow more transactions to join the wait. The real fix is to remove the cycle or reduce its probability.

### Question 5 — Capacity spike and overload

**Prompt:** A backend receives a sudden tenfold traffic spike. The service remains up but latency degrades. How should it behave?

**Model answer:** The system should protect itself rather than accept unlimited work. Bounded queues, load shedding, rate limiting, and prioritized traffic can keep critical requests responsive. If the bottleneck is a database, adding application instances may not help; it may increase contention. A circuit breaker can stop calls to a failing dependency, and retries should be bounded and jittered to avoid a retry storm. The goal is to fail fast for a subset of requests rather than degrade everyone.

**Follow-up:** How do you decide which requests to reject?

**Model answer:** Rejecting or deferring low-priority work — analytics, batch jobs, noncritical background updates — protects interactive traffic. The decision should be explicit and observable, with metrics for rejected requests and a clear client-facing error such as `429` or `503`. Silent drops are usually worse than an honest rejection.

### Question 6 — Unauthorized data access

**Prompt:** A security review finds that one endpoint returns order details for any order ID, regardless of the authenticated user. How would you fix it, and what else should change?

**Model answer:** The immediate fix is to scope every query by the authenticated principal or tenant: `WHERE order_id = ? AND customer_id = ?`, or a row-level security policy. The endpoint should also return `404` or `403` consistently and avoid leaking whether another user's order exists. Beyond the fix, I would add authorization tests, centralize ownership checks in the data-access layer, and review similar endpoints. Hiding links in the UI is not authorization; the server must enforce it.

**Follow-up:** Why might `404` be preferable to `403` in some cases?**

**Follow-up answer:** Returning `404` avoids confirming that a resource exists but belongs to someone else. That can reduce enumeration and privacy leaks. The trade-off is less informative errors for legitimate users. The right choice depends on the threat model and the application's API conventions.

### Question 7 — Schema migration during a rolling deployment

**Prompt:** You need to add a non-null column to a large production table while old and new application versions are running simultaneously. How do you approach it?

**Model answer:** Use an expand-contract migration. First add the column as nullable or with a safe default, deploy code that writes it, backfill existing rows in small batches, then switch reads to the new column, and finally apply the `NOT NULL` constraint once all writers populate it. Each step should be backward-compatible with the previous application version. I would test lock duration and rollback on a production-like copy, and avoid a long table rewrite during a peak traffic period.

**Follow-up:** Why not add the column with a default in one statement?**

**Model answer:** Some databases can do that efficiently, but others rewrite the table or hold an exclusive lock. Even when the metadata operation is fast, the backfill and constraint validation can be expensive. The safe approach depends on the database engine and the table size; the expand-contract pattern avoids coupling the deployment to a single risky operation.

### Question 8 — Network partition between services

**Prompt:** Two services communicate synchronously. A network partition causes one service to time out. How should the caller behave?

**Model answer:** The caller should use a bounded timeout, treat the outcome as unknown rather than assuming failure, and avoid an immediate tight retry loop. If the operation is idempotent, a retry with the same key may be safe after a backoff; if it is not, the caller needs a reconciliation path. A circuit breaker can stop calls during the outage, and a bulkhead can prevent the failing dependency from exhausting the caller's resources. The response may be a degraded experience rather than a hard failure.

**Follow-up:** Why is a timeout not a definitive error?**

**Follow-up answer:** A timeout means the caller did not receive a response within the deadline. The server may have processed the request and failed to transmit the response. Treating a timeout as "not done" can lead to duplicate side effects; treating it as "done" can lose a legitimate operation. The application needs an idempotency or status mechanism to resolve the ambiguity.

### Evaluation criteria

- The candidate states assumptions before designing.
- The design separates concerns: API boundary, transaction boundary, external-service boundary, and asynchronous processing.
- Failure modes are discussed explicitly, not as an afterthought.
- The candidate distinguishes "at most once," "at least once," and "exactly once" effects.
- The candidate can reason about observability, capacity, and security without changing the subject.
- The candidate acknowledges trade-offs and avoids claiming that a single technology solves every problem.

## E.4 How to run a productive mock

Record the session if possible, then review it against three questions: Did I answer the actual question? Did I explain the mechanism, not just the label? Did I connect the mechanism to a consequence? One of those is usually the highest-leverage improvement.

Avoid memorizing entire answers. The best preparation is a set of causal models you can recombine. If you understand the relationship between a page fault, a thread block, and a database lock, you can answer unfamiliar questions by tracing the dependency rather than searching for a memorized paragraph.
