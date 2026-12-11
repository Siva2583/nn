# Section A — Top 100 Most Important CS Fundamentals Questions

This section is a consolidation exercise, not a replacement for the chapters. The questions are ordered roughly from foundational to integrative. Use them for active recall: cover the answers, explain each concept aloud, then check for precision and missing follow-ups.

## Operating Systems (1–35)

**1. What is the difference between a program and a process?**

A program is a passive executable or set of instructions on disk. A process is a running instance with its own virtual address space, kernel bookkeeping, and resources. Multiple processes can run the same program, each with independent memory and state.

**2. What is a thread, and how does it differ from a process?**

A thread is an execution context inside a process. Threads share the process's address space, heap, and open resources, but each has its own stack, registers, and program counter. Processes are isolated from one another; threads are not.

**3. What is a process control block (PCB)?**

The PCB is the kernel's internal record for a process. It stores the process's identity, scheduling state, CPU context, memory-management information, and owned resources. The kernel uses it to save and restore the process's execution state.

**4. What are the main process states?**

A process is created (`new`), eligible to run (`ready`), executing (`running`), waiting for an event (`blocked` or `waiting`), or finished (`terminated`). The distinctions matter because a ready process needs CPU time, while a blocked process needs an external event.

**5. What is a context switch?**

A context switch is the kernel saving one execution context and restoring another so the CPU can run a different thread or process. It involves register state, scheduler bookkeeping, and often changes to virtual-memory mappings and TLB entries. It is not free; frequent switches can hurt cache locality and throughput.

**6. Why is a context switch more expensive than a function call?**

A function call stays within one execution context and usually one address space. A context switch may change which thread is running, update scheduler data structures, switch stacks, and alter the memory-translation context. Cache and TLB effects can add further cost.

**7. What is the difference between a user-level thread and a kernel-level thread?**

A user-level thread is managed by a runtime library and is not individually visible to the OS scheduler. A kernel-level thread is managed by the OS and can be independently dispatched, including onto different cores. User-level threads can be cheap but may block together; kernel-level threads provide true parallelism but cost more to create and switch.

**8. What is concurrency, and how does it differ from parallelism?**

Concurrency is overlapping progress: multiple tasks make progress during the same period. Parallelism is literal simultaneous execution, typically on multiple cores. A single-core system can be concurrent through interleaving; parallelism requires hardware capable of executing multiple instruction streams at once.

**9. What is a race condition?**

A race condition is a correctness bug whose outcome depends on the relative timing of operations on shared mutable state. Two threads may read the same value, both compute an update, and one update overwrites the other. The bug is not necessarily a missing lock; it is a violation of the invariant that the program assumes.

**10. What are the three requirements for a correct critical-section solution?**

Mutual exclusion: at most one thread is in the critical section at a time. Progress: if no thread is inside and someone wants to enter, the system cannot remain stuck. Bounded waiting: a waiting thread cannot wait indefinitely while others repeatedly enter.

**11. What is the difference between a mutex and a semaphore?**

A mutex provides exclusive ownership of a lock; the thread that locks it normally unlocks it. A semaphore is a counter with atomic wait and signal operations; it does not inherently track ownership and can represent multiple permits. A binary semaphore may look like a mutex, but its signaling semantics are different.

**12. What is a monitor?**

A monitor combines mutual exclusion with condition variables. Only one thread can be active inside the monitor at a time, and threads can wait for a condition while releasing the monitor lock. Java's `synchronized` plus `wait`/`notify` is monitor-like.

**13. How does the producer-consumer problem illustrate synchronization?**

Producers add items to a bounded buffer; consumers remove them. Consumers must not read an empty buffer, producers must not overwrite a full one, and concurrent access to the buffer's internal state must be protected. A bounded blocking queue encapsulates the locking and condition signaling.

**14. What are the four necessary conditions for deadlock?**

Mutual exclusion, hold and wait, no preemption, and circular wait. They are necessary but not sufficient: a system can satisfy all four and still avoid deadlock through timing or scheduling.

**15. How do deadlock prevention, avoidance, and detection differ?**

Prevention designs the system so at least one necessary condition cannot hold. Avoidance examines requests and grants them only if the resulting state remains safe, as in the Banker's algorithm. Detection allows deadlock to occur, identifies a cycle, and then recovers by terminating or preempting a victim.

**16. What is the difference between deadlock and starvation?**

Deadlock is a closed cycle of waiting in which no participant can proceed. Starvation is a fairness failure in which a runnable thread is repeatedly denied resources while others make progress. A starved thread may eventually run; a deadlocked thread cannot until an external intervention breaks the cycle.

**17. What is the Banker's algorithm?**

The Banker's algorithm is a deadlock-avoidance technique. The OS knows each process's maximum future resource claim, maintains current allocations and available resources, and grants a request only if a safe completion sequence still exists. It requires advance knowledge of maximum needs and is more of a conceptual model than a universal implementation.

**18. What is virtual memory?**

Virtual memory is an abstraction that gives each process a private address space that may be larger than physical RAM. Pages not currently resident are stored on disk or another backing store and loaded on demand. It provides isolation, relocation, and demand paging; it is not unlimited free memory.

**19. What is a page fault?**

A page fault occurs when a process accesses a page that is not currently mapped or not present in physical memory. The CPU traps to the OS, which checks the access, loads the page if necessary, updates the page table, and resumes the instruction. Minor faults may not require disk I/O; major faults do.

**20. What is a TLB?**

The translation lookaside buffer is a small hardware cache of recent virtual-to-physical page translations. A TLB hit avoids a page-table walk. A TLB miss is not necessarily a page fault; the page may still be resident in memory.

**21. What is the difference between paging and segmentation?**

Paging divides memory into fixed-size pages and frames, eliminating external fragmentation but introducing internal fragmentation and page-table overhead. Segmentation divides memory into variable-sized logical segments, which match program structure but can suffer from external fragmentation. Modern systems use paging as the primary mechanism, sometimes with segmentation-like protections.

**22. What is internal fragmentation? What is external fragmentation?**

Internal fragmentation is unused space inside an allocated block, such as the tail of a partially used page. External fragmentation is free memory split into holes too small to satisfy a request. Paging eliminates external fragmentation; it does not eliminate internal fragmentation.

**23. Compare FIFO and LRU page replacement.**

FIFO evicts the oldest loaded page, regardless of recent use. It is simple but can exhibit Belady's anomaly. LRU evicts the least recently used page, which approximates optimal behavior in many workloads but requires recency tracking. Practical systems often use clock-style approximations of LRU.

**24. What is thrashing?**

Thrashing is a state in which the system spends most of its time servicing page faults and moving pages rather than executing useful instructions. It often occurs when too many processes compete for too little physical memory, so each process's working set is only partially resident. The symptom is a high page-fault rate with poor effective throughput.

**25. What is the difference between the stack and the heap?**

The stack stores function-call frames, local variables, and return addresses; it grows and shrinks in a last-in, first-out pattern. The heap stores dynamically allocated objects whose lifetimes are not tied to a single call. Stack allocation is usually fast; heap allocation involves a runtime allocator and may later require garbage collection.

**26. What is a system call?**

A system call is a controlled request from user space to the kernel to perform an operation that requires privilege or kernel-managed state. It crosses a protection boundary, switches stacks and modes, and validates arguments. It is not an ordinary function call, and it has measurable overhead.

**27. What is the difference between an interrupt and an exception?**

An interrupt is typically an asynchronous hardware event, such as a timer or network arrival. An exception is a synchronous event caused by the instruction stream, such as a page fault or an invalid access. A trap is a deliberate software-generated exception, often used to enter the kernel for a system call.

**28. Why does the kernel run in a separate privilege mode?**

Privilege separation lets the kernel validate requests, protect other processes' memory, and manage hardware without trusting user code. If every program could execute privileged instructions or modify page tables, one bug or malicious program could compromise the entire machine.

**29. What is a monolithic kernel?**

A monolithic kernel implements most core services — scheduling, memory management, file systems, networking, and drivers — in one privileged kernel address space. It can be fast because internal calls are cheap, but a bug in one subsystem can corrupt the whole kernel.

**30. What is a microkernel?**

A microkernel keeps the privileged core small and moves services such as file systems and device drivers into user-space servers that communicate through IPC. This can improve fault isolation, but message passing adds overhead and complexity. Real systems often blend monolithic and microkernel ideas.

**31. What are waiting time, turnaround time, and response time?**

Waiting time is the time a process spends ready to run but not running. Turnaround time is the elapsed time from arrival to completion. Response time is the time from arrival to the first CPU execution. They measure different aspects of scheduling performance.

**32. Compare FCFS, SJF, and round-robin scheduling.**

FCFS runs processes in arrival order and is simple but vulnerable to the convoy effect. SJF runs the shortest job first and minimizes average waiting time when burst times are known, but it can starve long jobs. Round robin gives each process a time slice, improving response time and fairness at the cost of context-switch overhead.

**33. What is priority aging?**

Aging gradually increases the priority of a process that has waited a long time. It prevents low-priority processes from starving indefinitely. The rate of increase must be tuned to avoid excessive preemption or priority oscillation.

**34. How does the JVM's garbage collector relate to OS memory management?**

The JVM's GC reclaims unreachable Java objects inside the managed heap. The OS manages physical pages for the whole process, including native memory, thread stacks, and code caches. A GC pause is not the same as a page fault or swapping; the two memory managers operate at different levels.

**35. What is a memory leak in a managed language?**

A memory leak is a retention bug: the program keeps references to objects it no longer needs, so they remain reachable from the GC roots. A static cache that grows without bound, an unremoved listener, or a thread-local value that outlives its request can cause this. The GC cannot reclaim reachable objects, even if they are logically garbage.

## Databases (36–70)

**36. What is a DBMS, and why is it more than file storage?**

A DBMS manages shared persistent data with a logical data model, a query language, integrity constraints, concurrency control, and recovery. A file system stores bytes and manages blocks; it does not enforce record-level relationships or provide transactional isolation. The DBMS uses the file system or a storage engine underneath, but adds substantial logic above it.

**37. What is the relational model?**

The relational model represents data as relations — tables of tuples with attributes — and uses keys and constraints to define identity and integrity. SQL is a practical language for querying and modifying relational data, but the model itself is a mathematical abstraction. SQL implementations add behavior such as `NULL` semantics and type coercion.

**38. What is the difference between a primary key and a foreign key?**

A primary key uniquely identifies rows within a table and is typically non-null. A foreign key is a column or set of columns in one table that references a candidate key in another table, enforcing referential integrity. A primary key answers "which row is this?"; a foreign key answers "which row does this relate to?"

**39. What is a candidate key, and how does it differ from a super key?**

A candidate key is a minimal set of attributes that uniquely identifies each tuple. A super key is any set of attributes that uniquely identifies tuples, including sets with unnecessary extra attributes. Every candidate key is a super key; not every super key is minimal.

**40. What is a composite key?**

A composite key is a key made of two or more columns that together uniquely identify a row. It is common in junction tables for many-to-many relationships. The column order also matters for composite indexes, because it determines the index's leading column.

**41. What are the main categories of SQL statements?**

DDL defines or changes schema (`CREATE`, `ALTER`, `DROP`). DML modifies data (`INSERT`, `UPDATE`, `DELETE`). DQL commonly refers to `SELECT`. DCL manages privileges (`GRANT`, `REVOKE`). TCL manages transaction boundaries (`COMMIT`, `ROLLBACK`, `SAVEPOINT`). The categories are useful vocabulary, though some statements blur the boundaries.

**42. What is the difference between WHERE and HAVING?**

`WHERE` filters individual rows before grouping; `HAVING` filters groups after aggregation. An aggregate function such as `SUM(x) > 10` belongs in `HAVING`, not `WHERE`, because aggregate values do not exist at the row level.

**43. What does GROUP BY do?**

`GROUP BY` partitions rows into groups with the same values in the specified expressions and collapses each group into one output row. It does not guarantee output order; use `ORDER BY` for that.

**44. What is the difference between an inner join and a left outer join?**

An inner join returns only rows with matches on both sides. A left outer join returns all rows from the left table and matching rows from the right; unmatched right-side columns are null. The join type determines which unmatched rows survive.

**45. How does SQL handle NULL in comparisons and aggregates?**

`NULL` represents unknown or missing data, not zero. Comparisons with `NULL` produce unknown, so `x = NULL` is not true; use `IS NULL`. Most aggregate functions ignore null inputs, `COUNT(*)` counts rows, and `COUNT(column)` counts non-null values. `SUM` over an empty set is null unless coalesced.

**46. What is a correlated subquery?**

A correlated subquery references columns from the outer query and is evaluated in the context of each outer row. It can express per-row existence or comparison logic, but it may execute repeatedly; the optimizer sometimes rewrites it as a join.

**47. What is a CTE?**

A common table expression is a named temporary result set introduced with `WITH`. It improves readability and can be referenced by the following query. A CTE is not necessarily materialized; the optimizer may inline it or compute it separately.

**48. What is the difference between UNION and UNION ALL?**

`UNION` combines results and removes duplicate rows; `UNION ALL` concatenates results and preserves duplicates. `UNION` therefore has a deduplication cost. Both require compatible column counts and types.

**49. When is EXISTS preferable to IN?**

`EXISTS` tests for the presence of at least one matching row and is often clearer for existence checks. `IN` compares a value against a list; with a nullable subquery, `NOT IN` can produce unexpected empty results because of three-valued logic. `NOT EXISTS` is usually the safer anti-join pattern.

**50. What is a window function?**

A window function computes a value across a set of rows related to the current row, defined by the `OVER` clause, without collapsing those rows. It is useful for rankings, running totals, and comparisons with neighboring rows. It differs from `GROUP BY`, which reduces many rows to one per group.

**51. What is the difference between ROW_NUMBER, RANK, and DENSE_RANK?**

`ROW_NUMBER` assigns a unique sequential number within each partition, breaking ties arbitrarily unless the order is deterministic. `RANK` gives tied rows the same rank and leaves gaps. `DENSE_RANK` gives tied rows the same rank without gaps.

**52. Why normalize a database schema?**

Normalization reduces redundant storage and prevents update, insertion, and deletion anomalies. It separates independent facts into relations with their own keys, so an update occurs in one authoritative place. The goal is data integrity and schema clarity, not necessarily maximum query speed.

**53. What is the difference between 2NF and 3NF?**

2NF removes partial dependencies: a non-key attribute must not depend on only part of a composite candidate key. 3NF removes transitive dependencies: a non-key attribute should not depend on another non-key attribute. Both build on 1NF's requirement of atomic values.

**54. What is BCNF, and how does it differ from 3NF?**

BCNF requires every determinant of a nontrivial functional dependency to be a candidate key. It is stricter than 3NF and handles some relations with overlapping candidate keys that 3NF can still permit. A BCNF decomposition can sometimes make a dependency harder to enforce, so it is not an automatic mandate.

**55. When is denormalization appropriate?**

Denormalization is appropriate when read performance or query simplicity justifies controlled duplication, such as precomputed summaries, reporting tables, or immutable read models. The duplicated data must have a defined synchronization or refresh strategy; otherwise it becomes stale and unreliable. Denormalization is a trade-off, not a failure of normalization.

**56. What is the purpose of an index?**

An index is a secondary data structure that maps key values to row locations, allowing the database to avoid a full table scan for selective queries. It speeds reads but adds storage and write-maintenance cost. The optimizer uses an index only when its estimated cost is lower than a sequential scan.

**57. How does a B-tree index support range queries?**

A B-tree keeps keys in sorted order across its nodes and leaves. A range predicate can seek to the first matching key and then scan forward through the ordered structure. A hash index, by contrast, is efficient for equality but not for ranges.

**58. What is the difference between a clustered and a non-clustered index?**

A clustered index organizes the table's rows in the order of the index key, so nearby keys tend to be stored nearby. A non-clustered index is a separate structure whose entries point to the table rows. PostgreSQL uses a heap plus separate indexes; its `CLUSTER` command reorders a table once, but it is not a continuously maintained clustered index.

**59. What is the leftmost-prefix rule?**

For an index on `(a, b, c)`, queries that constrain `a`, or `a` and `b`, or all three can use the index efficiently. A query that constrains only `b` or only `c` generally cannot seek a contiguous range in that index. The column order should reflect the most important query patterns.

**60. What is a partial index?**

A partial index indexes only the rows that satisfy a predicate, such as `WHERE status = 'active'`. It is smaller and cheaper to maintain than a full index, but the planner can use it only when the query's predicates imply the index predicate.

**61. What is index selectivity?**

Selectivity describes how narrowly a predicate filters rows. A highly selective predicate matches a small fraction of the table and often benefits from an index. A low-selectivity predicate matches a large fraction, where a sequential scan may be cheaper than many random lookups.

**62. Why can a sequential scan be faster than an index scan?**

A sequential scan reads pages in order and can exploit prefetching and sequential I/O. An index scan may require many random heap fetches, especially if the predicate matches a large fraction of the table. The optimizer compares estimated costs; a sequential scan is not automatically a sign of a missing index.

**63. What does EXPLAIN ANALYZE show?**

`EXPLAIN ANALYZE` executes a query and reports the actual plan, including node operations, estimated versus actual row counts, loop counts, and timing. It is useful for diagnosing performance problems, but it should be used carefully because it runs the query. `EXPLAIN` alone shows the plan without executing it.

**64. What is a transaction?**

A transaction is a logical unit of work that the database treats as indivisible. Either all of its effects commit and become visible according to the isolation rules, or none of them do. Transactions allow multi-step operations such as transferring money or placing an order to be reasoned about as a single unit.

**65. What does each letter in ACID mean?**

Atomicity prevents partial effects. Consistency preserves the schema's and business's invariants. Isolation prevents concurrent transactions from interfering in ways the application does not expect. Durability ensures that committed changes survive a crash. The properties are related but distinct; a database can be strong in one dimension and weaker in another.

**66. What is the difference between COMMIT and ROLLBACK?**

`COMMIT` makes the transaction's changes durable and visible according to the database's rules. `ROLLBACK` aborts the transaction and undoes its changes. A savepoint allows a partial rollback within a transaction without discarding the entire unit of work.

**67. What are the four standard isolation levels?**

Read Uncommitted permits dirty reads. Read Committed prevents dirty reads but allows non-repeatable and phantom reads. Repeatable Read provides a stable snapshot and prevents non-repeatable reads; in the SQL standard, phantoms may still be possible. Serializable guarantees an outcome equivalent to some serial execution. Implementations vary; PostgreSQL's `REPEATABLE READ` is snapshot isolation and its `SERIALIZABLE` uses serializable snapshot isolation.

**68. What is a dirty read? A non-repeatable read? A phantom read?**

A dirty read observes uncommitted data that may later be rolled back. A non-repeatable read occurs when the same row returns different values on repeated reads because another transaction committed a change. A phantom read occurs when a repeated query returns a different set of rows because another transaction inserted or deleted matching rows.

**69. What is MVCC?**

Multi-version concurrency control keeps multiple versions of a row so that readers can see a consistent snapshot without blocking writers. Writers create new versions rather than overwriting old ones in place. PostgreSQL uses MVCC; old versions are eventually reclaimed by vacuum. MVCC reduces reader-writer blocking but does not eliminate the need for write coordination or explicit locks.

**70. What is the difference between optimistic and pessimistic locking?**

Pessimistic locking acquires a lock before the read-modify-write sequence, preventing other writers from changing the row. Optimistic locking reads a version, attempts an update conditioned on that version, and retries if the update affects zero rows. Pessimistic locking avoids wasted retries under contention; optimistic locking avoids long-held locks under low contention.

## Computer Networks (71–100)

**71. What is the difference between the OSI and TCP/IP models?**

OSI is a seven-layer reference model that divides communication into application, presentation, session, transport, network, data link, and physical layers. TCP/IP is the pragmatic four-layer architecture of the internet: application, transport, internet, and link/network access. OSI provides a vocabulary for classifying functions; TCP/IP describes the actual protocol stack. Real protocols often span or combine layers.

**72. What is encapsulation?**

Encapsulation is the process of wrapping data in the control information of each protocol layer as it moves down the stack. A TCP segment is wrapped in an IP packet, which is wrapped in an Ethernet frame, which is transmitted as bits. At the receiver, decapsulation removes each layer's header and passes the payload upward. Encapsulation is not encryption.

**73. What is the difference between TCP and UDP?**

TCP provides a connection-oriented, reliable, ordered byte stream with flow and congestion control. UDP provides connectionless datagrams with no delivery, ordering, or congestion guarantees. TCP adds overhead and state; UDP leaves those responsibilities to the application or a protocol built above it.

**74. Explain the TCP three-way handshake.**

The client sends a SYN with its initial sequence number. The server replies with SYN-ACK, acknowledging the client's sequence number and sending its own. The client sends ACK, acknowledging the server's sequence number. Both sides then have established connection state and know the other side is reachable.

**75. What do TCP sequence numbers count?**

They count bytes in the byte stream, not messages or segments. The acknowledgement number indicates the next byte the receiver expects. This is why TCP can reassemble data that arrives out of order, and why the application must add its own message framing.

**76. What is the difference between flow control and congestion control?**

Flow control protects the receiver from being overwhelmed; the receiver advertises a window that limits how much data the sender may send. Congestion control protects the network from excessive traffic; the sender adjusts its congestion window based on loss and delay signals. Both limit the sender, but for different reasons.

**77. How does TCP detect and recover from loss?**

TCP uses acknowledgements and timers. If an acknowledgement does not arrive, the sender retransmits the segment. Duplicate acknowledgements can trigger fast retransmit, and selective acknowledgements can identify missing ranges. TCP also uses sequence numbers to detect duplicates and reassemble out-of-order data.

**78. Why does TCP use a four-way termination?**

Each direction is closed independently. One side sends FIN to indicate it has finished sending; the other acknowledges and may still send its own data. When the second side is ready, it sends its own FIN, and the first side acknowledges. `TIME_WAIT` on the active closer helps handle late segments and prevents confusion with a new connection.

**79. When would you choose UDP?**

UDP is appropriate when low overhead and flexible delivery semantics matter: DNS queries, real-time media, games, telemetry, and protocols that implement their own reliability. It is also the substrate for QUIC. UDP is not "always faster"; it simply does not provide the guarantees TCP provides.

**80. What is the difference between an IP address and a MAC address?**

An IP address is a logical network-layer identifier that can be routed across networks. A MAC address is a link-layer identifier used within a local network segment. A host uses ARP to map a local IP address to a MAC address; routers forward packets by IP address and rebuild link-layer frames at each hop.

**81. How does ARP work?**

A host that knows a destination's IP address on the same subnet broadcasts an ARP request asking for the corresponding MAC address. The owner replies with its MAC address, and the sender caches the mapping. ARP is local to the broadcast domain and has no built-in authentication, which is why ARP spoofing is possible.

**82. What is NAT?**

NAT translates private IP addresses to a public address, often also translating port numbers, at a network boundary. It conserves public addresses and hides internal topology, and it creates stateful connection mappings. NAT is not a security protocol, and it can complicate protocols that embed addresses in their payloads.

**83. What is DHCP?**

DHCP dynamically assigns IP addresses, subnet masks, gateways, DNS settings, and lease durations. The common DORA exchange is Discover, Offer, Request, Acknowledge. DHCP simplifies endpoint configuration but does not provide authentication or guarantee that a device receives a particular address.

**84. How does DNS resolution work?**

A client typically asks a recursive resolver, which checks its cache and, if necessary, queries the DNS hierarchy iteratively: root, top-level domain, and authoritative server. The authoritative server returns the record and a TTL; the resolver caches the answer and returns it to the client. Caching at multiple levels reduces load and latency.

**85. What is the difference between an A record and a CNAME?**

An `A` record maps a name directly to an IPv4 address. A `CNAME` maps a name to another name, requiring an additional lookup. A `CNAME` cannot generally coexist with other records at the same name, and apex domains often use `A` or `AAAA` records instead.

**86. What is the difference between GET and POST?**

`GET` requests a representation and should be safe: it should not change state. `POST` submits data to a resource and may create a record or trigger a side effect; it is neither safe nor idempotent by default. A GET that mutates data violates the method's semantics.

**87. What do the 4xx and 5xx status classes mean?**

4xx codes indicate a client-side problem: malformed request, authentication failure, authorization failure, not found, conflict, or rate limiting. 5xx codes indicate that the server failed to fulfill a valid request, often due to an internal error, overload, or temporary unavailability. The distinction helps clients decide whether to retry, fix the request, or back off.

**88. What is the difference between safe and idempotent?**

A safe method does not intend to change server state. An idempotent method produces the same intended effect when repeated. `GET` is both safe and idempotent. `PUT` and `DELETE` are idempotent but not safe. `POST` is generally neither. Safety is about side effects; idempotency is about repetition.

**89. Why is HTTP described as stateless?**

HTTP does not require the server to retain session state between requests. Each request carries the information needed to process it. Applications can add state through cookies, tokens, or server-side sessions, but that is an application-level choice. Statelessness simplifies horizontal scaling because any instance can handle a request, provided shared state is available when needed.

**90. How do cookies relate to sessions?**

A cookie is a client-side storage and transport mechanism; a session is a server-side concept. The server may store an opaque session ID in a cookie and keep session data in a database or memory. Alternatively, the cookie may contain a signed token whose claims encode the session. The cookie itself is not the state; it is the carrier.

**91. What are the main differences between HTTP/1.1, HTTP/2, and HTTP/3?**

HTTP/1.1 uses persistent connections and textual messages; pipelining is limited by ordered responses. HTTP/2 uses binary framing and multiplexes multiple streams over one TCP connection, but TCP-level loss can still block the shared byte stream. HTTP/3 runs over QUIC/UDP and provides independent streams, reducing transport-level head-of-line blocking and supporting connection migration.

**92. What is HTTPS, and what does TLS provide?**

HTTPS is HTTP carried over TLS. TLS provides confidentiality through encryption, integrity through authenticated encryption or message authentication, and server authentication through certificates. It does not by itself make the application secure; it protects the transport channel.

**93. What is the difference between symmetric and asymmetric cryptography?**

Symmetric cryptography uses the same secret key for encryption and decryption and is efficient for bulk data. Asymmetric cryptography uses a public/private key pair for key exchange, signatures, or encryption of small values; it is slower. TLS uses asymmetric cryptography during handshake and authentication, then symmetric keys for the actual traffic.

**94. What is a digital certificate?**

A digital certificate binds a public key to an identity, typically a DNS name, and is signed by a certificate authority. Clients validate the certificate chain to a trusted root, check its validity dates, and verify that the hostname matches the subject alternative names. A certificate does not by itself guarantee that the server's application is trustworthy.

**95. What happens during a TLS handshake?**

The client and server negotiate protocol versions and cipher suites, authenticate the server (and optionally the client), and derive shared session keys. In TLS 1.3, the client sends a key share in its first message, the server responds with its parameters and certificate, and both sides exchange finished messages that verify the handshake. The result is a secure channel for application data.

**96. What happens between typing a URL and seeing a rendered page?**

The browser parses the URL, checks caches, resolves DNS if needed, establishes TCP, performs a TLS handshake for HTTPS, sends the HTTP request, waits for server processing, receives the response, and parses/renders it. Subresources may trigger additional requests. Many steps can be skipped or reused on subsequent visits.

**97. What is a CDN?**

A CDN places cached content or application endpoints in edge locations close to users. It can reduce latency, absorb traffic spikes, terminate TLS, and provide security services. A CDN introduces cache-consistency questions: a cached object may be stale after the origin changes, and invalidation is not necessarily instantaneous.

**98. What is the same-origin policy, and how does CORS relate to it?**

The same-origin policy is a browser security boundary: JavaScript from one origin generally cannot read responses from another origin. CORS is a controlled relaxation: the server sends headers that tell the browser which cross-origin requests are allowed. CORS is enforced by the browser and does not replace server-side authentication or authorization.

**99. What is the difference between authentication and authorization?**

Authentication establishes identity: who the principal is. Authorization determines what that principal may do. A request can be authenticated and still receive `403 Forbidden` because the user lacks permission. Conversely, authorization logic that trusts an unauthenticated client is unsafe.

**100. How do session-based authentication and JWT-based authentication differ?**

Session-based authentication stores session data server-side and sends an opaque identifier, usually in a cookie. It is easy to revoke but requires a shared session store for horizontal scaling. JWT-based authentication carries signed claims in the token, allowing stateless verification, but revocation is harder and claims can become stale. Many systems combine short-lived access tokens with revocable refresh tokens or server-side session checks.
