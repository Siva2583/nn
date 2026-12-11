# Section B — Top 50 Tricky Follow-Up Questions

These questions are intentionally edge-case oriented. They test whether you can qualify a familiar answer instead of repeating a slogan. A good response often begins with "it depends on..." and then names the dependency precisely.

## Operating Systems

**1. Two threads update the same variable. What exactly can go wrong?**

If the update is a compound read-modify-write, one thread can overwrite the other's result, producing a lost update. Even a simple write can raise visibility issues: without synchronization or a language-level happens-before relationship, another thread may observe a stale value. The exact failure depends on the language and memory model; in Java, the Java Memory Model defines what `volatile`, synchronization, and atomics guarantee.

**2. Can a thread be safely killed while it is running?**

Not in the ordinary sense. Killing a thread at an arbitrary instruction can leave shared data structures in an inconsistent state, leave locks held, or interrupt a multi-step invariant. Cooperative cancellation or interruption with cleanup is usually safer. In Java, `Thread.stop()` is deprecated for exactly this reason; cancellation should be designed into the work rather than imposed asynchronously.

**3. What if a page-table entry pointed to the wrong physical frame?**

That would be a severe correctness or security failure. The process would read or write another process's data, or crash on invalid memory. The kernel must protect page tables from user modification and validate mappings. Hardware permission bits and the MMU enforce access, but they cannot detect a maliciously corrupted page table; kernel integrity is the foundation of virtual-memory isolation.

**4. Can virtual memory exceed physical memory plus swap?**

In principle, virtual address space can be much larger than physical RAM plus swap because not all pages need to be resident at once. The OS may use overcommit, backing pages with files, anonymous memory, or demand-zero pages. The practical limit is the address space, backing-store capacity, and the OS's overcommit policy. If the working set exceeds available memory, performance collapses or the process may be killed.

**5. Why can FIFO page replacement sometimes cause more faults with more frames?**

FIFO evicts the oldest page regardless of use. Adding frames changes the eviction order in a way that can remove pages that will be needed soon, producing Belady's anomaly. This is a property of the replacement policy, not evidence that more memory is harmful in general.

**6. Is LRU always the best replacement policy?**

No. LRU performs well when recent access predicts future access, but it can be expensive to implement exactly and can perform poorly for cyclic or adversarial access patterns. The optimal policy, which evicts the page whose next use is farthest away, is unknowable in practice. Real systems use approximations and workload-specific policies.

**7. Can deadlock occur with a single lock?**

A classic deadlock requires a cycle of waiting, so a single exclusive lock alone cannot create a cycle. However, a thread can hold a lock and wait for another resource, while another thread holds that resource and waits for the first lock; the cycle involves at least two resources or synchronization points. Nested locks, condition variables, and thread-pool dependencies can create cycles even when the application appears to use one obvious lock.

**8. Can a semaphore be used as a mutex?**

It can provide mutual exclusion if initialized to one and used with strict discipline, but it lacks the ownership semantics of a mutex. Any thread can signal a semaphore, so a signaling mistake can release a lock held by another thread. A mutex encodes who is allowed to release; a semaphore encodes a count.

**9. What happens when a thread pool's queue is unbounded?**

Requests may appear accepted immediately, but memory usage can grow without limit and latency can increase as queued work waits. The system loses backpressure: producers are not forced to slow down, and a burst can exhaust memory or delay critical requests. A bounded queue with a rejection or blocking policy makes the pressure visible.

**10. Does a context switch always flush the TLB?**

Not necessarily. Modern processors support address-space identifiers or tagged TLB entries that allow translations from multiple processes to coexist. A switch may invalidate some or all entries depending on the architecture and OS policy. The cost of a switch is not limited to the TLB; cache effects and scheduler overhead also matter.

**11. Can a process have more threads than CPU cores?**

Yes. Threads are a logical execution abstraction; the scheduler multiplexes them over time. Having more runnable threads than cores can improve utilization when threads block on I/O, but too many can increase contention and switching overhead. The right number depends on whether the workload is CPU-bound, I/O-bound, or mixed.

**12. Why not allocate all of a process's memory physically at startup?**

Physical memory is finite and shared. Allocating everything up front would waste memory for pages the program never touches and would make it harder to run many processes concurrently. Demand paging allocates frames as pages are referenced, allowing the OS to commit memory lazily and reclaim unused pages.

**13. What is the difference between a zombie process and an orphan process?**

A zombie is a terminated child whose parent has not yet reaped its exit status; it retains a small kernel entry. An orphan is a process whose parent has terminated; it is reassigned to another ancestor. A zombie is waiting to be collected; an orphan is still running but has lost its original parent.

**14. Can garbage collection and OS page reclaim interfere?**

They operate at different levels. The GC reclaims unreachable Java objects within the heap; the OS reclaims physical pages for the entire process. A GC pause may reduce allocation pressure, but it does not directly tell the OS which pages to evict. Conversely, the OS can reclaim a page containing Java objects without the JVM knowing; the objects remain logically intact when the page is faulted back in.

**15. Is a stack overflow always caused by infinite recursion?**

No. A large local allocation, a deeply nested but finite call chain, or a thread with a small stack limit can exhaust the stack. Recursion is a common cause, but the underlying issue is stack growth beyond the thread's reserved limit.

**16. What happens on a double free in a manual-memory language?**

The allocator may corrupt its free-list metadata, leading to overlapping allocations, crashes, or exploitable behavior. The error may not appear immediately; it can manifest much later. Managed runtimes avoid this class of bug by reclaiming memory automatically, though they introduce different retention and native-memory risks.

**17. Is a `volatile` flag sufficient for coordinating two threads?**

`volatile` provides visibility and ordering guarantees for that variable, but it does not make a compound operation atomic. A flag set with `volatile` can be appropriate for a simple shutdown signal, but a counter increment or a check-then-act sequence still needs synchronization or an atomic primitive.

## Databases

**18. Can an index make a query slower?**

Yes. An index adds I/O and maintenance overhead. If the optimizer chooses an index for a query that returns a large fraction of the table, the random heap accesses may cost more than a sequential scan. A poorly chosen index can also increase write amplification and memory pressure.

**19. Why might the optimizer choose a sequential scan despite a selective-looking predicate?**

The optimizer works from estimates. Statistics may be stale, the predicate may be less selective than it appears, or the query may need many columns not covered by the index. A sequential scan can also be cheaper on a small table or a storage device where random access is not much more expensive than sequential access.

**20. Can a unique index contain duplicate values?**

It cannot contain duplicate non-null key values. In many databases, multiple nulls are allowed because nulls are not considered equal for uniqueness purposes. PostgreSQL's default unique index permits multiple nulls; partial unique indexes or expression indexes can enforce different semantics.

**21. Is `NOT IN` always wrong?**

No. It is correct when the subquery result is known to contain no nulls and the comparison semantics are intended. The problem is that a nullable subquery can make `NOT IN` return no rows unexpectedly. `NOT EXISTS` is often clearer and avoids that trap, but `NOT IN` is not inherently incorrect.

**22. Does a LEFT JOIN plus IS NULL always identify missing rows?**

It does when the nullable column comes from the right table and the query does not introduce additional predicates that filter out the null rows. If you place a condition on the right table in the `WHERE` clause, you can accidentally turn the outer join into an inner join. The pattern is reliable when the predicate is applied carefully.

**23. Can normalization hurt performance?**

It can increase the number of joins required to reconstruct a view, and joins have cost. But normalization also reduces redundant updates and can improve cache behavior. The right question is whether the access pattern justifies a derived read model or an index; normalization is not inherently slow.

**24. Is denormalization always bad?**

No. Controlled duplication can improve read performance or simplify reporting. The danger is uncontrolled duplication with no synchronization. A materialized view, a summary table updated in the same transaction, or an immutable event projection can be a sound design.

**25. Does COMMIT guarantee that every replica has the data?**

No. Commit durability applies to the primary's durable log or storage, depending on the configuration. An asynchronous replica may lag. A synchronous replication setup can narrow the window, but the exact guarantee depends on the protocol and failure model.

**26. Can a transaction be rolled back after COMMIT?**

Not in the ordinary sense. Once commit is durable, the changes are part of the database state. A later compensating transaction can reverse a business effect, but that is a new transaction, not a rollback of the original. Some systems support administrative undo or point-in-time recovery, but those are different mechanisms.

**27. Does a higher isolation level eliminate all concurrency problems?**

No. Serializable prevents the classic anomalies under the database's model, but applications can still encounter deadlocks, serialization failures, retries, and business-level races. Isolation also does not protect against logical errors such as checking a condition outside the transaction and then acting on it.

**28. Can serializable transactions deadlock?**

Yes. Serializable isolation constrains the outcome, not the locking strategy. A serializable implementation may use locks or conflict detection; either can produce waits or aborts. Deadlocks are a separate failure mode from serialization anomalies.

**29. Is MVCC the same as serializable isolation?**

No. MVCC is a mechanism for maintaining versions and snapshots. Snapshot isolation, a common MVCC-based level, prevents many anomalies but can allow write skew. Serializability is a stronger correctness guarantee; PostgreSQL's serializable level adds conflict detection on top of MVCC.

**30. Can an index eliminate a sort?**

Sometimes. If an index provides the required order, the database can scan it in order and avoid a separate sort. This is more likely when the query's ordering matches the index's leading columns and the access path preserves that order. The optimizer may still choose a sort if it estimates that another plan is cheaper.

**31. Does `COUNT(*)` always use the smallest index?**

Not necessarily. The optimizer may choose a sequential scan or a particular index based on statistics and cost. On some systems, `COUNT(*)` can be answered from index metadata or a narrow index, but the planner is not obligated to do so.

**32. Can a trigger cause a deadlock?**

Yes. A trigger runs within the triggering transaction and may acquire additional locks or invoke code that waits on resources held by another transaction. That can create a lock cycle even though the original statement looked simple. Triggers can therefore turn a localized write into a distributed-looking concurrency problem.

**33. Is a materialized view always current?**

No. It reflects the data at the time of its last refresh. A refresh can be scheduled, manual, or incremental, but between refreshes the view may be stale. The application must know and accept that staleness.

**34. Can a foreign key hurt write performance?**

Yes. Each insert or update may require a lookup in the parent table, and parent deletes or updates may cascade or trigger checks. The cost is usually acceptable for data integrity, but high-volume workloads sometimes defer or disable enforcement and handle relationships in application code. That trade-off should be explicit.

## Computer Networks

**35. Is HTTPS always slower than HTTP?**

TLS adds handshake and cryptographic overhead, but modern hardware and TLS 1.3 reduce the cost, and HTTP/2 or HTTP/3 may improve multiplexing and latency. The comparison is not simply "HTTPS is slower"; it depends on the connection setup, cipher suite, session resumption, and network path.

**36. Does HTTP/2 always make a site faster?**

No. HTTP/2 can reduce connection overhead and improve multiplexing, but a single slow request, a large payload, or TCP-level head-of-line blocking can still dominate. Server and client implementation quality matter. HTTP/2 is not a substitute for optimizing the application or reducing response size.

**37. Does DNS always use UDP?**

No. Ordinary queries often use UDP because they are small and latency-sensitive, but DNS can use TCP for large responses, zone transfers, and some security extensions. DNS over HTTPS and DNS over TLS encapsulate DNS in other protocols. The transport choice depends on the query and the deployment.

**38. Does CORS prevent a request from being sent?**

Not necessarily. For a simple request, the browser may send it and then block the calling JavaScript from reading the response. For certain requests, the browser sends a preflight `OPTIONS` request first. CORS governs browser-side access to responses; it is not a server-side authorization mechanism.

**39. Is a JWT encrypted?**

A standard JWT is encoded and signed, not encrypted. The payload can be decoded by anyone who has the token. Signing provides integrity and authenticity, not confidentiality. If claims must be hidden, an additional encryption layer is needed.

**40. Can a cookie be secure without HTTPS?**

A cookie marked `Secure` is only sent over HTTPS, but issuing or relying on cookies without HTTPS still exposes them to interception and modification. `HttpOnly` protects against JavaScript access, not network eavesdropping. Secure cookies are one part of a broader transport-security strategy, not a replacement for TLS.

**41. Does TCP guarantee exactly-once delivery?**

No. TCP provides a reliable byte stream with retransmission, but duplicate segments can exist and the application may see repeated data if the connection is disrupted. Exactly-once semantics require application-level idempotency or a protocol designed for it. TCP's guarantee is closer to a reliable ordered stream than to exactly-once message delivery.

**42. Is UDP always lower latency than TCP?**

Not necessarily. UDP avoids TCP's handshake, acknowledgements, and congestion-control behavior, which can reduce overhead. But a UDP application may add its own reliability, retransmission, or congestion control, and network conditions affect both. Latency depends on the path and the protocol implementation, not on the transport label alone.

**43. Does NAT provide security?**

NAT provides some incidental protection because unsolicited inbound connections are not automatically forwarded, and it hides internal addresses. It is not authentication, encryption, or a firewall replacement. A service exposed through port forwarding still needs its own security controls.

**44. Can a load balancer fix a database bottleneck?**

No. A load balancer distributes requests across application instances, but if all instances share one slow database, the bottleneck remains. More application capacity can even increase database contention. The fix must address the database query, indexing, caching, or data model.

**45. Does a 401 response mean the client is unauthorized?**

Not in the everyday sense. `401 Unauthorized` means authentication is required or has failed; the client may need to provide valid credentials. `403 Forbidden` means the server understood the request but refuses to authorize it. The terminology is historically misleading, but the distinction is useful.

**46. Can a 500 error be caused by a client?**

A 500 indicates a server-side failure, but a client request can trigger a latent server bug, such as an unhandled edge case or an oversized input that exhausts memory. The classification describes where the failure surfaced, not who is morally responsible. A well-designed API might return 4xx for predictable client errors and reserve 5xx for genuine server faults.

**47. Does a DNS TTL guarantee immediate propagation after a change?**

No. TTL is a maximum caching lifetime. Resolvers may cache the old answer until their TTL expires, and some caches may behave differently. A shorter TTL reduces propagation delay but increases query volume. Operational DNS changes often require planning around both propagation and cache behavior.

**48. Is a WebSocket simply "HTTP with a persistent connection"?**

Not exactly. A WebSocket connection begins with an HTTP upgrade request, but after that it uses the WebSocket framing protocol over TCP, not repeated HTTP request-response exchanges. It provides full-duplex messaging with its own frame format, close semantics, and control frames. It is related to HTTP but not a variant of ordinary HTTP.

**49. Can a CDN cache personalized content safely?**

Only with careful configuration. If a response varies by user, cookie, authorization header, or tenant, the cache key must include the right dimensions, or the response must be marked private/uncacheable. A misconfigured CDN can serve one user's data to another. Caching personalization is a correctness and security problem, not just a performance optimization.

**50. Does TLS hide all metadata from network observers?**

No. TLS encrypts the application payload, but IP addresses, port numbers, packet sizes, timing, and often the server name via SNI remain visible. DNS queries may also be observable unless encrypted with DoH or DoT. TLS protects content, not every aspect of traffic metadata.
