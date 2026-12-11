# Section F — Final Revision Sheets

These sheets are for active recall, not passive rereading. Cover the right-hand column, explain the mechanism aloud, then check. The goal is to make the causal chain automatic: problem → mechanism → consequence → failure mode.

## F.1 Operating Systems

### The core mental model

An OS is a privileged resource manager and protection boundary. It multiplexes CPU time, physical memory, and devices; it presents abstractions such as processes, files, and sockets; and it enforces isolation using hardware privilege levels. The kernel runs in kernel mode; applications run in user mode. A system call is the controlled transition between them.

### Processes and threads

| Concept | Key distinction |
|---|---|
| Process | Own virtual address space, PCB, resources; isolated from other processes |
| Thread | Shared address space within a process; private stack, registers, program counter |
| Context switch | Save/restore execution context; may change address-space mappings |
| PCB | Kernel bookkeeping for identity, state, CPU context, memory, resources |
| Blocking vs spinning | Blocked thread yields the CPU; spinning consumes CPU while waiting |

A process's shared memory is both an advantage and a hazard: threads can communicate cheaply, but shared mutable state requires synchronization.

### Scheduling

The scheduler chooses among runnable threads. FCFS is simple but susceptible to the convoy effect. SJF minimizes average waiting time under idealized knowledge of burst lengths; SRTF is its preemptive form. Round robin provides bounded response time through time slices. Priority scheduling encodes importance but needs aging to avoid starvation. Waiting time, turnaround time, and response time measure different things.

### Synchronization and deadlock

A race condition is a timing-dependent correctness bug. Mutual exclusion protects a critical section, but the solution must also make progress and avoid starvation. A mutex has ownership; a semaphore is a counter-based signaling primitive. Monitors combine a lock with condition variables. Deadlock requires mutual exclusion, hold-and-wait, no preemption, and circular wait. Prevention breaks a condition; avoidance checks safety before granting; detection finds a cycle and recovery terminates or preempts a victim.

### Memory

Virtual addresses are translated to physical frames by the MMU using page tables; the TLB caches recent translations. Paging uses fixed-size pages, eliminating external fragmentation but introducing internal fragmentation and translation overhead. Demand paging loads pages on use; page faults are the mechanism. Replacement policies approximate the unknowable future: FIFO is simple, LRU approximates recency, optimal is a benchmark, and clock-style algorithms are practical approximations. Thrashing occurs when page-fault handling dominates execution.

### I/O, files, and Java memory

Caches exploit locality; buffers decouple producers and consumers; DMA moves bulk data without per-word CPU copying. File systems provide names, metadata, permissions, and crash consistency, not merely raw bytes. In Java, the GC reclaims unreachable heap objects; a memory leak is a retention bug, not a failure of the collector. The JVM heap, thread stacks, metaspace, code cache, and native memory are distinct regions.

### Rapid recall

- Why is a thread not simply a lightweight process?
- What happens when a thread blocks on a mutex?
- Why can more threads reduce throughput?
- What are the four deadlock conditions?
- What is the difference between a page fault and a TLB miss?
- Why can a page fault be normal?
- What is the difference between internal and external fragmentation?

## F.2 Database Management Systems

### The relational model

A relation is a table of tuples with attributes. A candidate key is a minimal set of attributes that uniquely identifies a tuple; the primary key is the chosen identity; a foreign key references another relation and enforces referential integrity. Constraints encode invariants: uniqueness, not-null, check, and referential integrity. The relational model separates logical structure from physical storage.

### SQL mental model

`FROM` and joins produce candidate rows; `WHERE` filters rows; `GROUP BY` collapses them into groups; `HAVING` filters groups; `SELECT` computes output; window functions compute across related rows without collapsing them; `ORDER BY` sorts; `LIMIT` paginates. `NULL` is unknown, not zero. `COUNT(*)` counts rows; `COUNT(column)` counts non-null values. `UNION` deduplicates; `UNION ALL` does not. `NOT IN` is dangerous with nullable subqueries; `NOT EXISTS` is usually the safer anti-join.

### Normalization

1NF: atomic values, no repeating groups. 2NF: no partial dependency on part of a composite key. 3NF: no transitive dependency of non-key attributes on other non-key attributes. BCNF: every determinant is a candidate key. Normalization prevents update, insertion, and deletion anomalies. Denormalization is a deliberate read-performance trade-off that requires a synchronization or refresh strategy.

### Indexing

A B-tree index keeps keys ordered and supports equality, range, and prefix access. A composite index follows the leftmost-prefix rule: `(a, b, c)` helps queries on `a`, `(a, b)`, or `(a, b, c)`, not generally `b` alone. Partial indexes cover a subset of rows; covering indexes can allow index-only scans; expression indexes match functions. Selectivity determines whether an index lookup beats a sequential scan. `EXPLAIN ANALYZE` reveals actual rows, loops, and timing.

### Transactions and isolation

Atomicity prevents partial commits; consistency preserves invariants; isolation controls interference; durability survives crashes. `COMMIT` makes changes durable; `ROLLBACK` undoes them; savepoints allow partial rollback. PostgreSQL's `READ COMMITTED` gives each statement a fresh snapshot; `REPEATABLE READ` gives a stable transaction snapshot; `SERIALIZABLE` detects serialization conflicts and may abort a transaction. MVCC reduces reader-writer blocking but does not eliminate write locks or write skew.

### Concurrency and backend integration

Pessimistic locking waits for a lock; optimistic locking detects a stale version and retries. PostgreSQL's MVCC is not the same as optimistic concurrency control, although both can prevent lost updates. In Spring Boot, `@Transactional` defines a local transaction boundary through a proxy; self-invocation bypasses it. The N+1 problem arises when lazy relationships are accessed one row at a time. Idempotency keys and unique constraints prevent duplicate side effects when clients retry after timeouts.

### Rapid recall

- What is the difference between a candidate key and a super key?
- Why can `NOT IN` return no rows?
- When is a sequential scan preferable to an index scan?
- What does `REPEATABLE READ` guarantee in PostgreSQL, and what does it not guarantee?
- Why can a lost update occur even inside a transaction?
- What is the difference between MVCC and optimistic locking?

## F.3 Computer Networks

### The layered model

The OSI model is a seven-layer reference: application, presentation, session, transport, network, data link, physical. The TCP/IP model is the internet's practical architecture: application, transport, internet, and link/network access. Encapsulation adds headers as data moves down the stack; decapsulation removes them at the receiver. Routers forward IP packets between networks; switches forward Ethernet frames within a local network.

### Addressing

IP addresses are logical network-layer identifiers; MAC addresses are link-local identifiers. A host uses ARP (IPv4) or Neighbor Discovery (IPv6) to map a local IP to a link-layer address. Destinations outside the local subnet go to the default gateway. NAT translates private addresses to a public address at a boundary; DHCP assigns addresses and configuration dynamically. DNS maps names to addresses through a hierarchical, cached system.

### TCP

TCP provides a connection-oriented, reliable, ordered byte stream. The three-way handshake exchanges initial sequence numbers and establishes connection state. Sequence numbers count bytes; acknowledgements indicate the next expected byte. Flow control protects the receiver; congestion control protects the network. Retransmission recovers lost segments. Termination closes each direction, and `TIME_WAIT` protects the active closer. TCP does not preserve message boundaries; the application must add framing.

### UDP and QUIC

UDP provides connectionless datagrams with no delivery, ordering, or congestion guarantees. It is useful for low-overhead, real-time, multicast, or application-managed reliability scenarios. QUIC builds reliability, congestion control, multiplexed streams, and integrated TLS on top of UDP; HTTP/3 uses QUIC. UDP is not inherently "better" or "faster"; it is a different set of guarantees.

### HTTP and HTTPS

HTTP is a stateless request-response protocol. GET is safe and should not mutate state; PUT and DELETE are idempotent; POST is neither safe nor idempotent in general. Status codes communicate outcome classes; headers carry metadata, caching, authentication, and content negotiation. HTTP/1.1 uses persistent connections; HTTP/2 adds binary framing and multiplexing over TCP; HTTP/3 uses QUIC streams. HTTPS is HTTP over TLS, which provides confidentiality, integrity, and server authentication through a certificate chain and hybrid cryptography.

### DNS and the web lifecycle

A browser may consult its cache, a service worker, the operating-system resolver, or a recursive DNS resolver before opening a connection. DNS resolution walks from the root through the TLD to the authoritative server unless a cache answers first. The browser then establishes TCP, performs a TLS handshake for HTTPS, sends the HTTP request, waits for server processing, and renders the response. CDNs can serve cached content from an edge, reducing latency but introducing cache-staleness questions.

### Security and architecture

The same-origin policy is a browser security boundary; CORS relaxes it for cross-origin reads but does not replace server-side authorization. Authentication establishes identity; authorization determines permitted actions. Sessions are revocable but require server-side state; JWTs are portable and stateless but harder to revoke. Firewalls, reverse proxies, load balancers, and WAFs operate at different layers and solve different problems. WebSockets provide full-duplex communication; SSE provides simpler one-way streaming.

### Rapid recall

- Why does TCP need a three-way handshake?
- What is the difference between flow control and congestion control?
- Why can HTTP/2 still suffer from head-of-line blocking?
- What does TLS authenticate, and what does it not protect?
- Why can a DNS change take time to propagate?
- What is the difference between a forward proxy and a reverse proxy?

---

## Final self-check

Before an interview, choose five concepts from different sections and explain each one in three sentences: what it is, why it exists, and one consequence or failure mode. Then choose one scenario from each subject and walk through the diagnosis aloud. If you can do that without notes, you have the flexible understanding this book is trying to build. Memorized definitions are useful only when they support that kind of reasoning.
