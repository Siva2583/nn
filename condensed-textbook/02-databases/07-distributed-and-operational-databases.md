# Chapter 7 — Distributed and Operational Databases

Once data spans machines, the hard problems stop being query syntax and become consistency, coordination, and operations. Every decision here trades latency, availability, or simplicity.

## The mechanism

**Replication** copies data from one node to others. In leader–follower replication, writes go to the leader and propagate to followers, which serve reads. Synchronous replication waits for a follower acknowledgment before committing — stronger durability, higher write latency. Asynchronous replication returns immediately and risks losing recent commits on failover, in exchange for lower latency. The gap between commit and follower visibility is **replication lag**, which produces stale reads.

**Sharding** partitions rows across nodes by a **shard key**. It enables horizontal scale and isolates working sets, but queries that span shards become scatter-gather operations, and joins across shards are expensive or impossible. The shard key determines distribution quality: a monotonically increasing key concentrates new writes on one shard, while a high-cardinality, evenly distributed key spreads them.

**Partitioning** within a single database splits a table into ranges or lists, which helps pruning and maintenance (dropping an old partition is metadata work rather than mass deletion). It is not a scaling strategy by itself.

**Connection pooling** reuses database connections because establishing one is expensive relative to query time. A pool that is too small serializes requests; too large exhausts database resources. Sizing follows Little's law: concurrency equals arrival rate times service time.

**Schema migrations** on large tables are operational events. Adding a column with a default can rewrite the table; adding an index can lock writes. The safe pattern is expand-and-contract: add the new nullable structure, backfill in batches, switch reads, then remove the old path.

## Where it breaks

Read replicas answer stale reads after writes — the classic "I just saved it, why does the page show the old value" bug. Sharding breaks secondary indexes and cross-shard transactions, and a poor shard key creates a hot partition that no amount of hardware fixes. Online migrations that hold a long lock turn into a write outage. And CAP is routinely misquoted: during a network partition you choose consistency or availability, but outside a partition you can have both, which is why PACELC adds the latency trade-off.

## Interview answer

"Replication scales reads and adds redundancy, at the cost of lag and failover complexity. Sharding scales writes and data volume by partitioning rows, but it moves complexity into query routing and cross-shard operations. Partitioning is a maintenance tool more than a scaling one. Connection pooling amortizes connection setup, and migrations on large tables must be planned as online operations — expand, backfill, switch, contract. The consistency discussion is usually framed as CAP, but the more useful framing is PACELC: even without partitions, you still choose between latency and consistency."

## Traps

- **"Replicas are always consistent."** They are only as current as the replication channel allows.
- **"Sharding is just partitioning."** Partitioning splits storage; sharding splits ownership and often the query path.
- **"CAP says pick two of three always."** The trade-off is specifically about behavior during a partition.

## Key terms

- **Replication lag** — delay between a write and its visibility on followers.
- **Shard key** — the column that determines row placement.
- **Hot partition** — a shard receiving disproportionate traffic.
- **Expand-and-contract** — safe migration pattern for large tables.

## Questions

**1. Why can a read replica return stale data immediately after a write?** — Replication is asynchronous; the follower applies changes later than the leader committed them.

*Follow-up:* How do you fix read-your-writes? — Route the session's reads to the leader for a short window, or use a synchronous follower for that read.

**2. What makes a shard key bad?** — Low cardinality (few shards used) or monotonic growth (all new writes to one shard).

*Follow-up:* What is a common alternative? — A hash of the identifier, which spreads writes but complicates range queries.

**3. Why is adding an index not always a safe online operation?** — Depending on engine and version, it may lock writes or consume significant I/O; some systems build asynchronously.

*Follow-up:* How do you migrate safely? — Create concurrently where supported, monitor, and drop the old structure only after verification.

**4. What does PACELC add to CAP?** — It distinguishes the partition case from the normal case: even without partitions, systems trade latency against consistency.

*Follow-up:* Give an example — synchronous replication lowers availability risk but adds write latency.