# Section A — Fifty Core Questions

Fifteen operating-system, eighteen database, and seventeen networking questions, ordered roughly from foundational to integrative. Answers are written to be spoken aloud; each is followed by one follow-up that tests depth.

## Operating systems

**1. What is a process, and how does it differ from a thread?** — A process owns an address space and resources; a thread is a schedulable unit within it that shares that space. Threads avoid the cost of address-space setup but share failure modes.

*Follow-up:* What does the kernel schedule? — Threads, not processes.

**2. What happens during a context switch?** — The kernel saves the outgoing thread's registers and stack pointer, updates accounting, and restores another thread's state. The register save is small; cache and TLB disturbance is the real cost.

*Follow-up:* Why can a switch hurt throughput? — The next thread's working set is no longer hot.

**3. What is a system call, and why is it expensive?** — A deliberate trap into the kernel that validates arguments and switches privilege mode. The mode switch, validation, and cache pollution make it far costlier than an ordinary function call.

*Follow-up:* How would you reduce syscall overhead? — Batch operations or use asynchronous interfaces such as `io_uring`.

**4. Explain the difference between mutex, semaphore, and monitor.** — A mutex provides ownership-based exclusion; a semaphore is a permit counter usable for signaling; a monitor bundles a lock with condition variables.

*Follow-up:* When is a semaphore the wrong tool? — When you need mutual exclusion with ownership semantics; a mutex expresses intent more clearly.

**5. What is a race condition?** — A correctness bug whose outcome depends on timing. A data race is the narrower case of unsynchronized concurrent access with at least one write.

*Follow-up:* Why doesn't `volatile` fix `count++`? — It guarantees visibility of that access, not the atomicity of load-add-store.

**6. What are the four necessary conditions for deadlock?** — Mutual exclusion, hold and wait, no preemption, circular wait.

*Follow-up:* Which one is easiest to break in practice? — Circular wait, via global resource ordering.

**7. What is virtual memory?** — A per-process abstraction mapping virtual addresses to physical frames, allowing isolation, sparse allocation, and demand loading.

*Follow-up:* What is a page fault? — A trap for a non-resident page; the kernel loads it and restarts the instruction.

**8. What is thrashing?** — Performance collapse when the combined working set exceeds available frames, so the system spends its time paging.

*Follow-up:* What is the remedy? — Reduce runnable processes or add memory; adding CPU does not help.

**9. What is DMA?** — A controller transfers data between memory and a device without the CPU copying bytes, signaling completion with an interrupt.

*Follow-up:* What correctness concern does it introduce? — Memory ordering and cache coherence between CPU and device.

**10. How does a generational garbage collector work?** — Objects are allocated young; most die young, so minor collections are cheap; survivors are promoted, with occasional major collections.

*Follow-up:* Why not collect everything at once? — Full collections are expensive; frequency trades pause time against throughput.

**11. What is the difference between a thread's stack and the heap?** — The stack holds frames, locals, and return addresses and grows predictably; the heap holds objects with arbitrary lifetimes and is shared.

*Follow-up:* Why is stack overflow a crash rather than a reallocation? — The stack has a fixed mapping; exhausting it hits an unmapped guard page.

**12. What is a kernel thread versus a user-level thread?** — Kernel threads are scheduled by the OS and visible to it; user-level threads are managed in libraries and are invisible to the scheduler.

*Follow-up:* What is the trade-off? — User-level threads are cheap but cannot exploit multiple cores without kernel support.

**13. How would you diagnose a CPU-bound versus I/O-bound workload?** — Compare CPU utilization with wait time; a CPU-bound workload saturates cores, an I/O-bound one blocks on devices or network.

*Follow-up:* Why does the distinction matter? — It determines whether to add cores, optimize the algorithm, or reduce blocking.

**14. What is copy-on-write?** — Sharing pages between processes until one writes, at which point a private copy is made.

*Follow-up:* Where is it used? — `fork()` and snapshot-style duplication.

**15. What is a page-table walk?** — The MMU following page-table levels to translate a virtual address; the TLB caches recent results to avoid repeating it.

*Follow-up:* What happens on a TLB miss? — The hardware or kernel walks the table and refills the TLB.

## Databases

**1. What is a primary key, and why does it matter?** — A minimal unique identifier for a row; it anchors indexing, replication, and references.

*Follow-up:* Can a table have no primary key? — Technically yes, but it loses a stable identity and complicates updates.

**2. Explain normalization in one sentence.** — Structuring tables so that each fact is stored once and update anomalies are prevented.

*Follow-up:* Which form removes transitive dependencies? — Third normal form.

**3. What is a functional dependency?** — A rule that equal values in X imply equal values in Y.

*Follow-up:* How is it used in normalization? — It identifies which columns belong together and which must move to another table.

**4. What is a B+ tree, and why is it used for indexes?** — A balanced tree with high fan-out and linked leaves, giving logarithmic lookup and efficient range scans.

*Follow-up:* Why not use a hash index for everything? — Hashing supports equality but not ordered range scans.

**5. Clustered versus non-clustered index?** — A clustered index defines physical row order (one per table); a non-clustered index stores keys plus pointers.

*Follow-up:* Why does that matter for range queries? — Clustered ranges read adjacent pages; non-clustered ranges may jump around the heap.

**6. What is the leftmost-prefix rule?** — A composite index on `(a, b)` supports predicates on `a` and on `(a, b)`, but not on `b` alone.

*Follow-up:* How do you fix a query that filters on `b`? — Add an index leading with `b`, or a partial index for that query.

**7. What is a covering index?** — An index containing every column a query needs, allowing an index-only scan.

*Follow-up:* What is the trade-off? — Larger index and more write amplification.

**8. What does `EXPLAIN ANALYZE` tell you?** — The chosen plan, estimated versus actual row counts, and measured timings.

*Follow-up:* Why compare estimates with actuals? — Large divergence signals stale statistics or a bad cost model.

**9. Define ACID.** — Atomicity (all or nothing), consistency (valid states), isolation (concurrent transactions do not corrupt each other's view), durability (committed changes survive crashes).

*Follow-up:* Which property is implemented by the write-ahead log? — Durability, with atomicity aided by undo records.

**10. Why must the log be flushed before a commit is acknowledged?** — Otherwise a crash after acknowledgement could lose the commit, violating durability.

*Follow-up:* Can the data page still be unwritten at commit time? — Yes; recovery replays the log and applies the change.

**11. What is a dirty read?** — Reading another transaction's uncommitted data, which may be rolled back.

*Follow-up:* Which isolation level prevents it? — Read committed and stronger.

**12. What is MVCC?** — Multi-version concurrency control: writers create new versions, readers see a consistent snapshot, avoiding read–write blocking.

*Follow-up:* What does it cost? — Version retention, cleanup overhead, and commit-time conflict detection.

**13. What is write skew?** — Two transactions read overlapping data and write disjoint rows, breaking an invariant that neither individually violates.

*Follow-up:* Example — two on-call doctors each conclude the other is present and both go off duty.

**14. How do optimistic and pessimistic locking differ?** — Optimistic assumes few conflicts and validates at commit; pessimistic locks up front and waits.

*Follow-up:* When is pessimistic preferable? — When conflicts are frequent and retry cost is high.

**15. What is a shard key?** — The column that determines which node owns a row.

*Follow-up:* What makes a bad shard key? — Low cardinality or monotonic growth, which concentrates load.

**16. What is replication lag?** — The delay between a write on the leader and its visibility on a follower.

*Follow-up:* How do you handle read-after-write? — Route those reads to the leader for a bounded window.

**17. What is the N+1 problem?** — Loading N parents and then issuing one query per parent for its children, producing N+1 round trips.

*Follow-up:* How do you fix it? — A batched `IN` query or a fetch join.

**18. What does `@Transactional` actually control?** — The boundary within which statements share a transaction and commit or roll back together.

*Follow-up:* Why can it silently do nothing? — Self-invocation bypasses the Spring proxy that applies the annotation.

## Networks

**1. What is the difference between bandwidth and latency?** — Bandwidth is capacity (bits per second); latency is delay (time per round trip). They are independent constraints.

*Follow-up:* Which one limits a small request? — Latency, because the transfer completes after at least one round trip.

**2. Why does TCP use a three-way handshake?** — To establish bidirectional state and agree on sequence numbers, confirming both endpoints can send and receive.

*Follow-up:* What does the third segment accomplish? — It acknowledges the server's sequence number and confirms the client received the SYN-ACK.

**3. What is the difference between flow control and congestion control?** — Flow control protects the receiver's buffer; congestion control protects the network from overload.

*Follow-up:* Which window limits the sender? — The smaller of the advertised window and the congestion window.

**4. Why does TCP terminate with four segments?** — Each direction closes independently; one FIN/ACK pair cannot signal both ends' completion.

*Follow-up:* What is TIME_WAIT for? — Discarding late duplicates and preventing old segments from confusing a new connection.

**5. When is UDP the right choice?** — When timeliness matters more than completeness, when multicast is needed, or when the application implements its own reliability.

*Follow-up:* Give an example — DNS queries, VoIP, live video, or QUIC underneath HTTP/3.

**6. What is encapsulation?** — Wrapping payload in the control information each protocol layer needs, from HTTP message to TCP segment to IP packet to frame.

*Follow-up:* Why is it useful? — Each layer can add its own semantics without changing the layers above or below.

**7. What does an IP address identify?** — A network interface, not a process; a port is needed to reach a specific service.

*Follow-up:* What happens at NAT? — Addresses (and often ports) are rewritten, with state kept to reverse the translation.

**8. How does ARP work?** — A host broadcasts a request for an IP-to-MAC mapping; the owner replies, and the sender caches the result.

*Follow-up:* Why is it local only? — ARP operates within the broadcast domain; remote delivery goes through a router.

**9. What is the difference between HTTP/1.1, HTTP/2, and HTTP/3?** — HTTP/1.1 uses one request at a time per connection with keep-alive; HTTP/2 multiplexes streams over binary framing; HTTP/3 runs over QUIC to avoid TCP-level head-of-line blocking.

*Follow-up:* Do the semantics change? — No; methods, status codes, and headers remain.

**10. How does TLS authenticate a server?** — The server presents a certificate chain; the client validates it against trusted roots and checks that it matches the hostname.

*Follow-up:* What protects the payload after that? — Encrypted and integrity-protected records using negotiated keys.

**11. What is DNS?** — A delegated naming system that maps names to records such as addresses, with caching governed by TTLs.

*Follow-up:* Why do changes take time to propagate? — Cached answers remain valid until their TTL expires.

**12. What is CORS?** — A browser mechanism by which a server declares which origins may read its responses.

*Follow-up:* Is it authorization? — No; it constrains browser reads, not server-side access.

**13. What is a WebSocket?** — A persistent, full-duplex channel established by an HTTP upgrade, with its own framing.

*Follow-up:* How does it differ from SSE? — SSE is one-way over HTTP; WebSockets are bidirectional and support binary frames.

**14. What is a load balancer?** — A component that distributes requests across backends, at layer 4 (connections) or layer 7 (HTTP-aware routing).

*Follow-up:* What does it not fix? — A bottleneck shared by all backends, such as a single slow database.

**15. Why can a session survive a server restart?** — If the session store is external (database or shared cache), restarting an instance does not destroy it.

*Follow-up:* What is the alternative? — Sticky sessions, which reduce flexibility and complicate failover.

**16. What is a TTL in DNS?** — The number of seconds a resolver may cache a record.

*Follow-up:* How does it interact with failover? — Long TTLs delay failover; short TTLs increase query load.

**17. Why does HTTP/3 use UDP?** — QUIC over UDP avoids TCP's shared byte stream, allowing independent streams and faster handshake behavior.

*Follow-up:* What does that not change? — The need for reliability, congestion control, and encryption, which QUIC provides.