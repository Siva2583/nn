# Section E — Revision Sheets

One page per subject. Each table pairs a concept with the one-line fact that makes it usable under pressure.

## Operating systems

| Concept | The fact that matters |
| --- | --- |
| Process vs. thread | Process owns address space; thread is a schedulable unit sharing it |
| Context switch | Register save is cheap; cache/TLB disturbance is the cost |
| System call | Trap + validation + privilege change; far more expensive than a function call |
| Critical section | Mutual exclusion, progress, bounded waiting |
| Mutex vs. semaphore | Ownership vs. permit counting |
| Condition variable | Always re-check the predicate in a loop |
| Deadlock conditions | Mutual exclusion, hold-and-wait, no preemption, circular wait |
| Banker's algorithm | Grants only if a safe completion order remains |
| Page fault | Not an error: load the page, update the table, restart the instruction |
| TLB | Translation cache; a miss triggers a page-table walk |
| Thrashing | Working set exceeds frames; remedy is fewer runnable processes |
| DMA | Device moves data; CPU handles setup and completion interrupt |
| Journaling | Intent record before the metadata change; crash-safe recovery |
| Generational GC | Young objects die young; survivors are promoted |
| JVM memory | Heap, stacks, metaspace, code cache, direct buffers — only the first is the "heap" |

## Databases

| Concept | The fact that matters |
| --- | --- |
| Primary / foreign key | Identity plus referential integrity |
| 1NF → BCNF | Atomic values → no partial dependencies → no transitive dependencies → every determinant is a superkey |
| Update anomaly | Same fact stored twice; one copy changes, the other does not |
| B+ tree index | Logarithmic lookup plus ordered leaf traversal |
| Clustered index | Defines physical row order; one per table |
| Composite index | Leftmost-prefix rule governs which predicates can use it |
| Covering index | Query answered from the index alone; no heap fetch |
| Partial index | Indexes a subset; smaller and cheaper to maintain |
| ACID | Atomicity, consistency, isolation, durability — each with a different mechanism |
| WAL | Log written before the data page; basis for durability and recovery |
| Dirty read | Seeing uncommitted data that may be rolled back |
| Phantom read | New rows appearing under a previously evaluated predicate |
| Snapshot isolation | Stable read view; write–write conflicts still abort |
| Write skew | Disjoint writes breaking a shared invariant |
| Serialization failure | Correct abort under serializable control; retry the transaction |
| Replication lag | Follower visibility trails the leader's commit |
| Shard key | Determines placement; poor keys create hot partitions |
| N+1 | One query per parent instead of one batched query |
| Idempotency key | Makes retries safe by returning the original outcome |

## Networks

| Concept | The fact that matters |
| --- | --- |
| Bandwidth vs. latency | Capacity vs. delay; independent constraints |
| Bandwidth-delay product | Data in flight needed to saturate a link |
| Encapsulation | Layer-specific headers added on the way down |
| Router vs. switch | IP forwarding between networks vs. MAC forwarding within a network |
| TTL | Hop limit decremented per router; prevents loops |
| ARP | Local IPv4-to-MAC resolution; not routed |
| NAT | Address/port rewriting with state; not encryption |
| DHCP | Lease-based configuration; renews before expiry |
| TCP handshake | SYN, SYN-ACK, ACK; establishes bidirectional sequence state |
| Flow vs. congestion control | Receiver protection vs. network protection |
| TIME_WAIT | Discards late duplicates after close |
| UDP | Datagram service; boundaries preserved, no guarantees |
| HTTP methods | Safe vs. idempotent vs. neither; semantics are contractual |
| Status classes | 1xx/2xx/3xx/4xx/5xx; `401` vs. `403` |
| TLS | Handshake negotiates keys; certificate validates identity |
| DNS | Delegated hierarchy; TTL governs caching |
| CORS | Browser-side read policy; not authorization |
| WebSocket | Persistent full-duplex channel after an HTTP upgrade |

## Final checklist

Before an interview, confirm you can do all of the following without notes:

- Explain a page fault, a context switch, and a TCP retransmission in under a minute each.
- Name the four deadlock conditions and one practical way to break each.
- Given a schema, identify its key and at least one likely anomaly.
- Read an `EXPLAIN ANALYZE` output and name the access path.
- Explain why a commit is durable before the data page is written.
- Distinguish a serialization failure from a deadlock.
- Trace a URL from name resolution to first byte, naming each stage.
- Explain why a `401` is not a `403`, and why CORS is not authorization.
- Describe one way to prevent duplicate side effects on a retry.