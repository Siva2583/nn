# Chapter 7 — Distributed and Operational Databases

## 7.1 Why a single database node is not always enough

A single PostgreSQL instance can serve a large amount of traffic. It can use multiple CPU cores, a substantial buffer pool, and fast local storage. But some workloads eventually outgrow a single node's write throughput, storage capacity, or availability requirements. Scaling a database is not simply "adding servers." It changes the consistency, operational, and application-design assumptions.

This chapter covers the mechanisms that appear when a database becomes distributed or operationally demanding: replication, partitioning, sharding, connection pooling, migrations, materialized views, stored procedures, backups, and the CAP theorem. The goal is not to turn you into a database administrator, but to help you understand what each mechanism buys and what it costs.

## 7.2 Replication

**Replication** copies data from one database node to another. A common topology is a **primary-replica** setup: one primary accepts writes, and one or more replicas receive copies of the primary's changes. Replicas can serve read-only queries, provide geographic proximity, or act as failover targets.

Replication can be **asynchronous** or **synchronous**. In asynchronous replication, the primary commits a transaction and sends the change to replicas in the background. The primary does not wait for replica acknowledgement, so commit latency is lower, but a replica may lag behind. In synchronous replication, the primary waits for one or more replicas to acknowledge the change before committing. This reduces the window in which a committed transaction is missing from a replica, but it increases commit latency and couples availability to the replica's health. Semi-synchronous replication is a common middle ground: the primary waits for at least one replica, not necessarily all.

### Read replicas and replication lag

A read replica is not a snapshot that is instantly current. Replication lag means a query on the replica can return an older version of the data than the primary. This creates several practical anomalies:

- **Read-after-write inconsistency:** a client writes a new record to the primary and immediately reads it from a replica, but the replica has not received the change yet.
- **Monotonic read violations:** a user reads a newer value from one replica and then an older value from another replica.
- **Causality confusion:** a report that joins data from two replicas at different points in time may produce results that never existed on the primary.

Applications can mitigate these issues by routing read-after-write queries to the primary, using session stickiness, or reading a replica only after a delay. None of those is a substitute for understanding that replication is asynchronous by default. A replica is a scale and availability tool, not a magical consistent copy.

### Failover and split brain

If the primary fails, a replica can be promoted to primary. **Failover** is the process of redirecting writes to the new primary. A safe failover requires fencing the old primary so that it cannot continue accepting writes; otherwise, two nodes may both believe they are primary, producing a **split brain**. Split brain is dangerous because each side may accept conflicting writes, and merging them later can be difficult or impossible. A robust failover design combines health checks, a consensus or quorum mechanism, and a fencing step that isolates the old primary.

A standby that is merely "running" is not necessarily ready to promote. It needs to have applied enough of the replication stream, to have the correct configuration, and to have a safe path to becoming the sole writer. Operational readiness is as important as the database's internal promotion mechanism.

## 7.3 Partitioning and sharding

**Partitioning** and **sharding** both split data into smaller pieces, but they operate at different scopes.

**Partitioning** divides a table within a single database into smaller physical or logical parts. A table might be partitioned by date range, by a hash of a customer ID, or by a list of regions. The database can then prune partitions that are not relevant to a query. For example, a query for orders from January can scan only the January partition if the table is partitioned by month. Partitioning can improve query performance, make maintenance easier, and reduce the size of indexes. It is usually transparent to the application: the query still refers to the table as a whole.

**Sharding** distributes data across multiple database servers. Each shard holds a subset of the rows, and the application or a routing layer must decide which shard to query. Sharding is often used to overcome the write throughput or storage limits of a single node. Unlike partitioning within one database, sharding changes the topology: a query that needs data from multiple shards may require a scatter-gather operation, a cross-shard join, or a distributed transaction. The routing key is critical. If most queries filter on a field that is not the shard key, they may need to query every shard.

### Choosing a shard key

A good shard key distributes data evenly and aligns with common access patterns. A poor shard key can create a **hot shard** where one tenant, region, or time period receives most of the traffic. Sharding also complicates operations: rebalancing data, adding a new shard, and maintaining foreign-key relationships across shards are much harder than in a single-node database. Many systems defer sharding until a single node is genuinely unable to handle the workload, because sharding is a long-term architectural commitment.

### Cross-shard queries

A join across shards is not impossible, but it is expensive. The database may need to fetch rows from multiple nodes and combine them in the application or a coordinator. Aggregations across shards require merging partial results. Transactions that span shards require a distributed transaction protocol or a carefully designed compensating workflow. The application may need to denormalize data to avoid cross-shard joins. These costs are why sharding is often a last resort rather than a default scaling strategy.

## 7.4 Horizontal and vertical scaling

**Vertical scaling** means adding resources to a single machine: more CPU, more memory, faster disks, or a larger instance. It is operationally simple and often improves performance without changing the application. It has limits: the largest available machine may be insufficient, and downtime may be required for a resize.

**Horizontal scaling** means adding more machines and distributing the workload. It is common for stateless application servers, where adding a node is straightforward. For databases, horizontal scaling is more complex because data must be partitioned or replicated, and consistency and query routing become harder. A system can scale its application tier horizontally while keeping a relatively small database tier; that is a common and often sensible architecture.

## 7.5 Connection pooling

A database connection is not a free object. Establishing one involves network round trips, authentication, protocol negotiation, and server-side state. Creating a new connection for every request can be expensive, especially under high concurrency. A **connection pool** maintains a set of reusable connections and hands them to application threads on demand.

A pool has several important properties:

- **Maximum size.** Too few connections can serialize requests; too many can overwhelm the database. The right size depends on the database's capacity, the workload's latency, and the application's concurrency.
- **Timeouts.** A request that waits too long for a connection should fail or back off rather than pile up indefinitely.
- **Idle management.** Connections may need to be closed or validated after long periods of inactivity.
- **Transaction boundaries.** A connection returned to the pool during a transaction can leak locks or leave session state behind. The application must return or close connections at the right point.

Connection pooling does not make a slow query fast; it hides connection-establishment overhead. If the database is the bottleneck, a larger pool may simply increase contention. A pool is a resource-management tool, not a scaling solution by itself.

## 7.6 Schema migrations

A **schema migration** is a controlled change to the database structure: adding a column, creating an index, changing a type, or splitting a table. In production, migrations are risky because they can lock tables, rewrite large amounts of data, or break old application versions that are still running during a rolling deployment.

A common pattern is **expand-contract**:

1. **Expand:** add the new column or structure in a backward-compatible way. Old code ignores it; new code may write it.
2. **Backfill:** populate the new column for existing rows in small batches, avoiding a long lock.
3. **Switch:** deploy code that reads and writes the new structure.
4. **Contract:** remove the old column or structure after no application version depends on it.

This pattern reduces the window of incompatibility. A migration should be tested on a production-like copy, estimated for lock duration, and paired with a rollback plan. Some changes are metadata-only; others rewrite the table. Understanding the difference is essential for safe deployments.

## 7.7 Materialized views

A **materialized view** stores the result of a query as a physical table. Unlike a normal view, which is a saved query definition, a materialized view is computed and persisted. It can be refreshed manually or on a schedule. Materialized views are useful for expensive aggregations, reporting queries, or read models that would otherwise scan and join large tables repeatedly.

The trade-off is freshness and maintenance. A materialized view is not automatically updated when the underlying data changes; it reflects the data at the time of its last refresh. A query that needs current data cannot simply read a stale materialized view. Refreshing a large materialized view can be expensive and may lock or compete with normal workloads. Some databases support incremental refresh or concurrent refresh; others require a full recomputation. The design must make the staleness bounds explicit.

## 7.8 Stored procedures and triggers

A **stored procedure** is a named program stored in the database and executed by the database engine. It can encapsulate complex operations, reduce network round trips, and enforce a consistent procedure across clients. A **trigger** is a procedure that runs automatically in response to events such as an insert, update, or delete.

These features can be useful, but they also concentrate logic in the database. Stored procedures can be harder to version, test, and debug than application code; they may create hidden coupling between services and the schema; and they can make the application's behavior less visible to a developer reading only the Java code. Triggers are especially easy to underestimate: a trigger can add latency, acquire locks, or fail a statement in ways that are not obvious from the application's code. Use them deliberately, document them clearly, and treat them as part of the system's behavior rather than as an implementation detail.

## 7.9 Backups and point-in-time recovery

A **backup** is a copy of the database that can be restored after data loss or corruption. Backups are not the same as replication. A replica protects against some hardware failures, but it can also replicate a logical error: if someone accidentally deletes a table, the deletion may be copied to the replica. A backup taken before the deletion is the recovery point.

A common backup strategy combines periodic full backups with incremental or log backups. **Point-in-time recovery (PITR)** uses backups plus a continuous archive of write-ahead logs to restore the database to a specific moment, such as the instant before an accidental deletion. The goal is to meet two operational targets:

- **RPO (recovery point objective):** how much data can be lost, measured in time.
- **RTO (recovery time objective):** how long recovery can take.

A backup that has never been restored is not a proven backup. Restore testing, monitoring, and documentation are part of the backup strategy, not optional extras.

## 7.10 The CAP theorem and PACELC

The **CAP theorem** says that during a network partition, a distributed system must choose between consistency and availability. If a node cannot communicate with the rest of the system, it can either refuse requests (preserving consistency) or serve requests with potentially stale data (preserving availability). The theorem is often summarized as "pick two of consistency, availability, and partition tolerance," but that phrasing can mislead: partition tolerance is not optional in a networked system, and the real question is what the system does when a partition occurs.

**PACELC** extends the idea: even without partitions, there is a trade-off between latency and consistency. A system that waits for replicas to acknowledge a write may be more consistent but slower; a system that acknowledges locally and replicates later is faster but can expose stale reads. These trade-offs are not abstractions; they determine user-visible behavior. A payment system may choose strong consistency and accept higher latency, while a social feed may choose availability and accept eventual consistency.

## 7.11 SQL versus NoSQL, and polyglot persistence

The SQL versus NoSQL debate is often framed as a binary choice. In practice, the categories overlap. Relational databases support JSON columns, horizontal scaling, and distributed deployments. NoSQL systems add query languages, secondary indexes, and transactions. The better question is: what access patterns, consistency requirements, scale, and operational constraints does this workload have?

A system may legitimately use several data stores: a relational database for transactional records, a search engine for full-text search, a cache for hot data, and an object store for documents or media. This is sometimes called **polyglot persistence**. The complexity is real — more moving parts, more consistency boundaries, more operational overhead — so use it when the benefits justify it. A single well-chosen database is often the better engineering decision.

## 7.12 Eventual consistency

**Eventual consistency** means that if writes stop, replicas will eventually converge to the same value, but there is no guarantee about how quickly. A read may return an older value while replication catches up. Eventual consistency is not a single behavior; it is a family of guarantees. Some systems provide **read-your-writes** consistency for a session, some provide monotonic reads, and some provide stronger ordering within a partition.

The practical question is what inconsistency the application can tolerate. A cache or a social feed may tolerate a brief delay. A balance inquiry or a payment confirmation may not. Eventual consistency can be a good choice for availability and latency, but it shifts complexity to the application: it must handle stale reads, conflicts, and reconciliation. Saying "the database is eventually consistent" is not enough; you need to know which operations are eventually consistent and what guarantees remain.

## 7.13 How to explain distributed databases in an interview

A concise answer might be:

> "Replication copies data to multiple nodes for read scalability, availability, or geographic distribution. Asynchronous replicas can lag, so read-after-write queries may need to go to the primary. Sharding distributes rows across servers to scale writes and storage, but it complicates joins, transactions, and rebalancing. Partitioning splits a table within one database and is often transparent to the application. Operational concerns include connection pooling, migrations, backups, and point-in-time recovery. The CAP theorem describes the consistency-versus-availability trade-off during a partition; PACELC adds the latency-versus-consistency trade-off in normal operation."

If the interviewer asks why sharding is hard, mention the routing key, cross-shard queries, distributed transactions, and the difficulty of rebalancing. If they ask about backups, distinguish replication from backup and explain the importance of restore testing.

## 7.14 Common misconceptions

**"A replica is a backup."** A replica can replicate accidental data loss or corruption. A backup is a separate copy that can be restored to a known point in time.

**"Synchronous replication means zero data loss under every failure."** It reduces the window, but failover, network partitions, and configuration errors can still produce data loss. The exact guarantee depends on the replication protocol and the failure model.

**"Partitioning and sharding are the same."** Partitioning usually splits a table within one database; sharding distributes data across separate database servers and changes query routing.

**"CAP means you must choose two of three."** Partition tolerance is generally unavoidable in a networked system; the real choice is how the system behaves during a partition. PACELC adds the latency-versus-consistency trade-off when there is no partition.

**"Eventual consistency means no consistency."** It means convergence over time, often with additional session guarantees. The practical question is which reads may be stale and for how long.

**"Stored procedures are always faster."** They can reduce round trips, but they also add coupling and operational complexity. Performance depends on the workload and the database engine.

**"A materialized view is always up to date."** It is refreshed on demand or on a schedule; its staleness must be understood by the application.

## 7.15 Key takeaways

- Replication improves read scalability and availability, but asynchronous replicas can lag and introduce read-after-write anomalies.
- Sharding scales data across servers at the cost of query routing, cross-shard joins, and operational complexity.
- Partitioning is a within-database technique that can improve pruning and maintenance without changing the application's view of the table.
- Connection pools reuse expensive connections but must be sized and managed carefully.
- Migrations should be backward-compatible and tested; expand-contract reduces deployment risk.
- Backups and replication serve different purposes; point-in-time recovery and restore testing are essential.
- CAP and PACELC describe trade-offs, not slogans; the right choice depends on the application's tolerance for staleness and latency.

## Chapter 7 question bank

### Basic

**1. What is database replication?**

Replication copies data from one database node to another. A common topology is a primary-replica setup: the primary accepts writes and sends changes to replicas, which can serve read-only queries or act as failover targets. Replication can improve read scalability, availability, and geographic distribution.

**Follow-up:** Is a replica a backup?**

**Follow-up answer:** No. A replica may replicate an accidental deletion or corruption. A backup is a separate copy that can be restored to a known point in time. Replication and backup solve different problems.

**2. What is the difference between synchronous and asynchronous replication?**

In asynchronous replication, the primary commits and sends changes to replicas in the background; it does not wait for replica acknowledgement. In synchronous replication, the primary waits for one or more replicas to acknowledge the change before committing. Synchronous replication narrows the window in which a committed transaction is missing from a replica, but it adds latency and couples availability to replica health.

**Follow-up:** Does synchronous replication eliminate all data loss?**

**Follow-up answer:** It reduces certain failure windows, but it does not eliminate every possible loss. Failover, network partitions, misconfiguration, and the exact acknowledgement protocol still matter. The guarantee depends on the system's failure model.

**3. What is replication lag?**

Replication lag is the delay between a change committed on the primary and that change becoming visible on a replica. A read sent to a lagging replica can return an older version of the data. Lag can vary with write volume, network conditions, and the replica's ability to apply changes.

**Follow-up:** Why is read-after-write consistency difficult with replicas?**

**Follow-up answer:** A client may write to the primary and immediately read from a replica that has not received the change yet. The system can route the read to the primary, wait for the replica to catch up, or accept a bounded staleness; each choice has trade-offs.

**4. What is partitioning?**

Partitioning divides a table into smaller pieces within a single database, often by date range, hash, or region. The database can prune partitions that are irrelevant to a query, reducing the amount of data scanned. Partitioning can also make maintenance easier and reduce the size of individual indexes.

**Follow-up:** Is partitioning the same as sharding?**

**Follow-up answer:** No. Partitioning usually stays within one database and remains transparent to the application. Sharding distributes data across separate database servers and requires routing logic; cross-shard queries and transactions become harder.

**5. What is sharding?**

Sharding distributes rows across multiple database servers, usually by a shard key. Each shard holds a subset of the data, and the application or a routing layer decides which shard to query. Sharding can scale writes and storage beyond a single node, but it complicates joins, transactions, rebalancing, and cross-shard consistency.

**Follow-up:** Why is the shard key so important?**

**Follow-up answer:** It determines how data is distributed and which queries can be served by a single shard. A poor shard key can create hot spots or force most queries to fan out across all shards.

**6. What is a connection pool?**

A connection pool maintains a set of reusable database connections and hands them to application threads on demand. It avoids the cost of establishing a new connection for every request and bounds the number of concurrent sessions. The pool size must be tuned; too small causes queuing, and too large can overwhelm the database.

**Follow-up:** Does a connection pool improve query performance?**

**Follow-up answer:** It reduces connection-establishment overhead, but it does not make a slow query faster. If the database is the bottleneck, a larger pool may simply increase contention.

**7. What is a schema migration?**

A schema migration is a controlled change to the database structure, such as adding a column, creating an index, or changing a type. In production, migrations must consider locks, table rewrites, backward compatibility with running application versions, and rollback plans. A migration that is safe in a test database can still be disruptive at production scale.

**Follow-up:** Why is backward compatibility important during a rolling deployment?**

**Follow-up answer:** Old and new application instances may run simultaneously. If new code expects a column that old code has not yet created, or old code writes a format new code cannot read, the deployment can fail. Expand-contract migrations keep the schema compatible at each step.

**8. What is a materialized view?**

A materialized view stores the result of a query as a physical table. It can be refreshed manually or on a schedule and is useful for expensive aggregations or read-heavy reporting queries. Unlike a normal view, it is not recomputed on every access.

**Follow-up:** What is the main trade-off?**

**Follow-up answer:** Staleness. A materialized view reflects the data at the time of its last refresh. The application must know and accept that delay; a materialized view is not a substitute for a live transactional read.

**9. What is a backup, and what is point-in-time recovery?**

A backup is a copy of the database that can be restored after data loss or corruption. Point-in-time recovery uses backups plus a continuous archive of write-ahead logs to restore the database to a specific moment, such as the instant before an accidental deletion. The goal is to meet recovery-point and recovery-time objectives.

**Follow-up:** Why is restore testing important?**

**Follow-up answer:** A backup that has never been restored is not proven. Restore tests reveal missing logs, incompatible formats, permission problems, and unexpected recovery times. The test should be performed regularly on a production-like environment.

**10. What is the CAP theorem?**

CAP says that during a network partition, a distributed system must choose between consistency and availability. If nodes cannot communicate, the system can either refuse requests to preserve consistency or serve potentially stale data to preserve availability. Partition tolerance is generally unavoidable in a networked system; the real question is how the system behaves when a partition occurs.

**Follow-up:** Does CAP mean a system must choose two of three properties?**

**Follow-up answer:** That shorthand can mislead. Partition tolerance is not optional in a distributed system; the meaningful choice is what the system does during a partition. PACELC extends the discussion to the latency-versus-consistency trade-off when there is no partition.

### Intermediate

**11. How does a read replica change the consistency model of an application?**

It introduces the possibility of stale reads. A query routed to a replica may return an older version of the data than the primary. The application must decide which reads can tolerate that staleness and which must go to the primary. Read-after-write flows, reports, and user-facing consistency checks are common places where replica lag becomes visible.

**Follow-up:** What is a common mitigation for read-after-write?**

**Follow-up answer:** Route the immediate read after a write to the primary, use a session token that identifies the latest committed sequence, or wait until the replica has caught up. Each approach adds complexity or latency; the right choice depends on how strongly the application requires read-your-writes.

**12. Why can sharding be harder than a schema migration?**

A schema migration changes the structure within one database; sharding changes the topology and the routing of data. Sharding requires choosing a shard key, handling cross-shard queries, rebalancing data, and dealing with distributed transactions. It affects application code and operational tooling, not just the schema. Once data is sharded, reversing the decision can be expensive.

**Follow-up:** When is sharding usually justified?**

**Follow-up answer:** When a single node's write throughput, storage, or availability cannot meet the workload, and simpler options — vertical scaling, read replicas, caching, or query optimization — have been exhausted. Sharding is a long-term architectural commitment, not a first response to slowness.

**13. How does a connection pool interact with transactions?**

A pooled connection may be returned to a transaction that remains open. If the application holds the connection while waiting on external work, the pool can run out of available connections even though no query is executing. The pool also must reset session state when a connection is reused. The practical rule is to keep transactions short and return connections promptly.

**Follow-up:** What happens if a connection is returned while a transaction is still open?**

**Follow-up answer:** The behavior depends on the pool and the driver. Some pools roll back or reset the connection; others may leave session state that affects the next borrower. Either way, it is fragile. The application should explicitly commit or roll back before returning the connection.

**14. How does a materialized view differ from a cache?**

A materialized view is a database object with a defined query and refresh semantics; it is part of the schema and can be queried like a table. A cache is a more general performance layer that may sit outside the database. Both can be stale, but a materialized view's staleness is usually explicit in its refresh policy, while a cache's invalidation may be implicit or application-specific.

**Follow-up:** Can a materialized view be transactionally consistent?**

**Follow-up answer:** It depends on the refresh mechanism. A full refresh may block or produce a snapshot; an incremental refresh may apply changes transactionally. The application should know the refresh semantics rather than assuming the view is always current.

**15. What does "eventual consistency" mean in practice?**

It means that if writes stop, replicas will eventually converge to the same value, but there is no guarantee about how quickly. A read may return an older value while replication catches up. Some systems add session guarantees such as read-your-writes or monotonic reads; others leave conflict resolution to the application.

**Follow-up:** Is eventual consistency always weaker than strong consistency?**

**Follow-up answer:** It is weaker in immediacy, but it can provide higher availability and lower latency. The right choice depends on whether the application can tolerate stale reads. A social feed and a payment balance have different requirements.

### Advanced

**16. How would you handle a failover where the old primary is still running?**

A safe failover must fence the old primary so it cannot continue accepting writes. Otherwise, two nodes may both believe they are primary, producing a split brain and conflicting updates. Fencing can involve a consensus quorum, a managed database's promotion mechanism, or infrastructure-level isolation. After failover, the application must reconnect to the new primary and reconcile any writes that were acknowledged before the failure.

**Follow-up:** Why is a heartbeat alone insufficient?**

**Follow-up answer:** A heartbeat can be delayed by a network partition; the old primary may appear dead to the new primary while still running. A timeout-based promotion without fencing can create two writers. The design needs a mechanism that prevents the old primary from accepting writes, not just a liveness check.

**17. How would you design a safe online schema change for a high-traffic table?**

Use an expand-contract sequence: add the new structure compatibly, deploy code that writes both old and new representations if necessary, backfill in batches, switch reads, and remove the old structure only after all consumers are updated. Avoid long exclusive locks and large table rewrites during peak traffic. Test the migration on a production-like copy and monitor replication lag and lock waits.

**Follow-up:** Why is "just use `ALTER TABLE`" not always sufficient?**

**Follow-up answer:** Depending on the database and the change, `ALTER TABLE` may rewrite the table, hold an exclusive lock, or invalidate indexes. Even a metadata-only change can be risky if the application's old and new versions disagree about the schema. The operational plan matters as much as the SQL statement.

**18. How would you reason about the trade-off between strong consistency and availability?**

Start with the business consequence of stale data and the consequence of unavailability. A payment authorization may require strong consistency; a content feed may tolerate eventual consistency. During a partition, the system must choose a behavior: reject requests, serve stale data, or queue writes for later. The choice should be explicit and tested, not accidental. Availability metrics and consistency guarantees are both part of the service-level objective.

**Follow-up:** Can a system provide both during a partition?**

**Follow-up answer:** Not in the general CAP sense: if the partition prevents communication, a node cannot both guarantee the latest committed value and remain available for every request. It can sometimes provide availability with bounded staleness or availability for a subset of operations. The precise trade-off depends on the protocol and the partition's scope.

**19. What is the difference between replication and consensus?**

Replication copies data to keep multiple copies; consensus is an agreement protocol that ensures replicas agree on a sequence of operations or a leader. A primary-replica system may use asynchronous replication, which does not by itself provide consensus. A consensus system can elect a leader and replicate a log with stronger safety guarantees, but it typically pays for that in latency and quorum requirements.

**Follow-up:** Why is consensus relevant to failover?**

**Follow-up answer:** Failover needs a decision about which node is the new primary. A consensus protocol can provide a safe, coordinated decision and fencing; a simple heartbeat timeout cannot distinguish a slow node from a failed one. The choice affects both availability and consistency.

**20. How would you evaluate whether a database migration is safe?**

Review the SQL and the database's locking behavior, test on a production-like copy, measure duration and lock waits, and identify the rollback path. Check whether the migration is backward-compatible with running application versions. During execution, monitor replication lag, error rates, and query latency. A migration is not safe merely because it succeeds in a test; it must be safe under the production workload and the deployment sequence.

**21. Why can a read replica improve read throughput but hurt write-heavy workloads?**

A replica adds a separate copy of the data and can serve read queries, reducing load on the primary. It does not increase the primary's write capacity; in fact, replication adds work to the primary and can increase network and disk load. If the workload is write-heavy, read replicas may provide little benefit while still adding operational complexity.

**Follow-up:** Can a replica ever reduce the primary's write load?**

**Follow-up answer:** Not directly. It can offload reads, which frees CPU and buffer-cache resources on the primary, but it does not remove the write itself. A read replica is not a write-scaling solution.

**22. What is the difference between a connection pool and a connection cache?**

A connection pool manages a bounded set of reusable connections and hands them to application threads, often with idle, wait, and timeout policies. A connection cache may simply retain recently used connections for reuse without the same admission control. The terms are sometimes used loosely, but a production pool is usually more than a cache: it enforces limits and lifecycle rules.

**Follow-up:** Why are connection limits important?**

**Follow-up answer:** Each database connection consumes server memory and process resources. An unbounded number of connections can overwhelm the database even if each query is fast. A bounded pool makes the application's concurrency limit explicit.

**23. How can a materialized view become stale in a way that causes a security problem?**

If authorization or tenant filtering is applied outside the materialized view, a stale or improperly refreshed view may expose data that should have been excluded. More commonly, a view that caches user-specific data without the right cache key can serve one user's rows to another. Staleness is usually a correctness issue, but it can become a security issue when cached data crosses tenant or authorization boundaries.

**Follow-up:** How would you prevent that?**

**Follow-up answer:** Keep authorization filters in the query that consumes the view, avoid materializing sensitive per-user data unless access is enforced, and define refresh and invalidation policies. A materialized view is not a security boundary.

**24. Why can a database backup be large but restoration slow?**

A backup may be compressed or deduplicated, making it smaller on disk, but restoration must decompress it, write pages, rebuild indexes, and replay logs. Restoration also competes for I/O and CPU with normal operations if it is performed online. The size of the backup file is not the same as the time required to recover.

**Follow-up:** How would you reduce the recovery time objective?**

**Follow-up answer:** Use incremental backups, maintain a warm standby, test restores regularly, and ensure the recovery procedure is automated. A faster restore also depends on storage throughput and the number of indexes that must be rebuilt.

**25. What does "database isolation" not protect against?**

It does not protect against application-level logic errors, missing authorization checks, or inconsistent business rules. It also does not make a slow query fast or prevent deadlocks. Isolation controls what transactions can observe and modify; correctness of the business operation still depends on schema constraints, transaction design, and application code.
