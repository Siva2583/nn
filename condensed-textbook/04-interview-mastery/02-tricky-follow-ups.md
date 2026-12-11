# Section B — Twenty Tricky Follow-Ups

These questions test boundaries: whether you know where a claim stops being true. Each answer names the limit explicitly.

## Operating systems

**1. Is a context switch cheaper than a syscall?** — Not necessarily. Both involve mode changes and cache disturbance; a syscall additionally validates arguments and performs work. A bare switch can be cheaper, but the difference is workload-dependent.

*Follow-up:* What makes a switch expensive in practice? — Cache and TLB pollution, not the saved registers.

**2. Can a deadlock occur with a single thread?** — Not in the classic sense: a cycle requires at least two participants. A single thread can block forever on a condition that never becomes true, which is starvation or livelock, not deadlock.

*Follow-up:* Give an example — waiting on a queue that only another thread would fill.

**3. Does virtual memory require swap?** — No. Demand paging works with anonymous memory backed by zero pages and file-backed mappings; swap adds an overflow area for pages not otherwise backed.

*Follow-up:* What happens without swap under memory pressure? — Anonymous pages cannot be evicted, so the kernel may reclaim file-backed pages and then invoke the OOM killer.

**4. Is a larger page size always better?** — Larger pages reduce table overhead and improve TLB reach, but waste memory for small allocations and can increase I/O granularity.

*Follow-up:* What is internal fragmentation? — Unused space inside an allocated page-sized unit.

## Databases

**5. Does a primary key guarantee no duplicates under concurrency?** — Yes, within a transactionally consistent engine: the uniqueness check is enforced atomically, so the second insert fails rather than both succeeding.

*Follow-up:* What if the application checks uniqueness first? — The check is not atomic; two transactions can both pass it, so the constraint must live in the database.

**6. Can an index make a query slower?** — Yes: if the planner chooses it wrongly, or the query returns a large fraction of the table and random lookups cost more than sequential reads.

*Follow-up:* What makes estimates wrong? — Stale statistics, skewed data, or correlated columns.

**7. Is isolation level the same as consistency?** — No. Isolation governs which interleavings are visible; consistency concerns invariants and constraints. A serializable transaction can still violate a business rule.

*Follow-up:* Give an example — a serializable transfer that debits one account and credits another correctly, but against a rule that forbids overdrafts.

**8. Does MVCC eliminate deadlocks?** — No. It removes read–write conflicts, but two writers updating the same rows still contend, and cycles among write locks remain possible.

*Follow-up:* What does MVCC change? — Readers no longer block writers, which removes many lock cycles.

**9. Is a connection pool always beneficial?** — Usually, but not unconditionally: an oversized pool exhausts database resources, and an undersized one queues requests.

*Follow-up:* How do you size it? — From measured concurrency and service time, not from CPU count.

**10. Can a transaction span an external API call safely?** — It can, but holding database locks across a network round trip is usually a mistake; the transaction should be short and the external effect recorded separately.

*Follow-up:* What is the safer pattern? — Commit the database change, then publish or call the external system with retries and idempotency.

## Networks

**11. Does TCP guarantee delivery within a deadline?** — No. It guarantees eventual delivery under normal conditions, with unbounded delay possible if the path fails.

*Follow-up:* How do applications bound it? — Application-level timeouts and retries.

**12. Is UDP always lower latency than TCP?** — Not inherently. UDP removes handshake and congestion-control behavior, but path delay dominates; TCP's overhead is small relative to a cross-continental round trip.

*Follow-up:* When does UDP actually win? — When retransmission delay would be worse than the loss, as in real-time media.

**13. Can HTTP/2 eliminate head-of-line blocking entirely?** — No. It removes blocking between streams at the application layer, but TCP's ordered byte stream still stalls all streams on a lost segment.

*Follow-up:* What changes with HTTP/3? — QUIC gives streams independent delivery, so loss affects only the streams whose packets were lost.

**14. Is CORS a security feature?** — Partially. It protects the browser's same-origin boundary; it does not protect a server from non-browser clients, and it does not replace authorization.

*Follow-up:* What does a wildcard origin with credentials imply? — Browsers reject that combination; a server reflecting arbitrary origins effectively disables the boundary.

**15. Does DNS provide load balancing?** — It can return different addresses per query, but answers are cached and clients may reuse the first one; it is coarse-grained compared with a dedicated load balancer.

*Follow-up:* What limits failover speed? — TTLs and client caching of negative or positive answers.

**16. Is a JWT encrypted?** — Not by default; it is signed and base64url-encoded, so its claims are readable by anyone who holds it.

*Follow-up:* What protects confidentiality? — Transport encryption (TLS) or a separate encrypted token format.

**17. Can a session cookie be revoked?** — Yes, if the server keeps the session record and deletes it; the cookie is merely the identifier.

*Follow-up:* What if the cookie holds a self-contained token? — Revocation then requires a denylist or key rotation.

**18. Does a load balancer improve throughput?** — It can, by adding capacity and spreading load, but only if the backends have independent resources; a shared bottleneck remains.

*Follow-up:* What bottleneck is common? — A single primary database or a shared lock.

**19. Is packet loss always bad?** — For throughput-oriented traffic, yes; for real-time media, dropping a late packet may be preferable to delaying the whole stream for a retransmission.

*Follow-up:* How does TCP respond? — It reduces its congestion window, which can make latency worse for everyone sharing the path.

**20. Does a larger MTU always help?** — It reduces header overhead and per-packet processing, but increases the cost of loss and requires path support; fragmentation avoidance matters more than size.