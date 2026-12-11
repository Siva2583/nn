# Table of Contents

## Front Matter

- [Reader's Guide: How to Use This Book](HOW-TO-USE.md)
- [The Interview Answer Framework](INTERVIEW-FRAMEWORK.md)

## Part I — Operating Systems

The operating system is the layer that turns physical hardware into a usable, protected, shared execution environment. These chapters explain what the kernel actually does with processes, CPUs, memory, and devices, and why those decisions show up in Java applications.

### Chapter 1 — OS Foundations and Architecture

[OS Foundations and Architecture](01-operating-systems/01-os-foundations.md)

- What an operating system is, and what it is not
- Why an OS is necessary: multiplexing, isolation, abstraction, and policy
- Kernel space and user space
- System calls and the boundary between libraries and the kernel
- User mode, kernel mode, and the privilege transition
- Interrupts, exceptions, traps, and deferred work
- Monolithic, microkernel, hybrid, and exokernel designs
- What the OS manages: CPU, memory, devices, files, and protection
- Interview traps: "the OS manages memory" is not yet an explanation

### Chapter 2 — Processes, Threads, and Concurrency

[Processes, Threads, and Concurrency](01-operating-systems/02-processes-and-threads.md)

- Program versus process versus thread
- The process control block and kernel bookkeeping
- Process states and transitions
- Process creation, termination, and zombie/orphan processes
- Context switching and its costs
- Threads: shared address space, private stacks, registers, and thread-local state
- User-level, kernel-level, and hybrid threading models
- Multicore execution and the difference between concurrency and parallelism
- Java's platform threads and virtual threads in context
- Interview traps: "a thread is lighter than a process" needs qualification

### Chapter 3 — CPU Scheduling

[CPU Scheduling](01-operating-systems/03-cpu-scheduling.md)

- Why the CPU needs a scheduler
- Preemptive versus non-preemptive scheduling
- Dispatcher latency, time slices, and the run queue
- First-Come, First-Served (FCFS)
- Shortest Job First (SJF) and Shortest Remaining Time First (SRTF)
- Round Robin and the effect of the time quantum
- Priority scheduling, starvation, and aging
- Waiting time, turnaround time, and response time
- Worked Gantt-chart examples
- Real schedulers: Linux CFS, Windows priorities, and Java thread scheduling
- Scheduling algorithm comparison table

### Chapter 4 — Process Synchronization and Classic Problems

[Process Synchronization and Classic Problems](01-operating-systems/04-synchronization.md)

- Race conditions and the critical-section problem
- Mutual exclusion, progress, and bounded waiting
- Atomic operations and compare-and-swap
- Mutexes and ownership
- Semaphores: binary and counting
- Monitors and condition variables
- The producer-consumer problem
- The readers-writers problem
- The dining-philosophers problem
- Java synchronization primitives and `java.util.concurrent`
- Synchronization patterns in backend services
- Common misconceptions about locks

### Chapter 5 — Deadlocks

[Deadlocks](01-operating-systems/05-deadlocks.md)

- What deadlock means and what it does not mean
- The four necessary conditions
- Deadlock prevention by breaking a condition
- Deadlock avoidance and the Banker's algorithm
- Resource-allocation graphs and wait-for graphs
- Deadlock detection
- Recovery: rollback, preemption, and process termination
- Deadlock versus starvation and livelock
- Deadlocks in databases and backend services
- Lock ordering, timeouts, and bounded waits
- Worked Banker's-algorithm example

### Chapter 6 — Memory Management

[Memory Management](01-operating-systems/06-memory-management.md)

- The memory hierarchy and locality of reference
- Logical addresses, physical addresses, and the MMU
- Contiguous allocation and fragmentation
- Internal versus external fragmentation
- Paging and page tables
- Segmentation and its relationship to paging
- The translation lookaside buffer (TLB)
- Virtual memory and demand paging
- Page faults: minor, major, and invalid
- Page replacement: FIFO, LRU, optimal, and clock-style approximations
- Thrashing and the working-set idea
- Stack, heap, and the runtime's view of memory
- Interview traps: virtual memory is not "fake RAM"

### Chapter 7 — I/O, Files, Caches, and Java Memory

[I/O, Files, Caches, and Java Memory](01-operating-systems/07-io-files-and-jvm-memory.md)

- Cache memory, cache lines, and locality
- Write-through, write-back, and coherence at a high level
- Buffering and spooling
- Direct memory access (DMA)
- Disk scheduling basics: FCFS, SSTF, SCAN, and C-SCAN
- File-system metadata, inodes, directories, and journaling
- Permissions, immutability, and why files are not just byte arrays
- Memory leaks in managed runtimes
- Garbage collection fundamentals
- The JVM memory model: heap, stacks, metaspace, and native memory
- Why GC pauses and heap sizing matter in production

### Chapter 8 — Operating-System Scenario Questions

[Operating-System Scenario Questions](01-operating-systems/08-os-scenario-questions.md)

Fifteen end-to-end scenarios that combine process, thread, scheduling, synchronization, memory, and production-Java reasoning.

## Part II — Database Management Systems

A database is not simply a file with a query language. It is a transactional, concurrent, recoverable storage engine with a declarative query interface. These chapters build from the relational model to the behavior of a production PostgreSQL-backed Spring Boot service.

### Chapter 1 — DBMS Fundamentals and the Relational Model

[DBMS Fundamentals and the Relational Model](02-databases/01-dbms-fundamentals.md)

- What a DBMS is and what responsibilities it owns
- Why a file system is not enough
- Database architecture: query processor, storage manager, buffer manager, and transaction manager
- Schemas, catalogs, and data independence
- Relations, tuples, attributes, and keys
- Candidate, primary, super, foreign, and composite keys
- Constraints and integrity
- Relational versus non-relational databases
- ACID-adjacent concepts introduced at the right level

### Chapter 2 — SQL Fundamentals

[SQL Fundamentals](02-databases/02-sql.md)

- SQL's declarative nature and the categories DDL, DML, DQL, DCL, and TCL
- `SELECT`, `FROM`, `WHERE`, `GROUP BY`, `HAVING`, and `ORDER BY`
- Aggregate functions and NULL semantics
- Joins: inner, left, right, full, self, and cross
- Subqueries, correlated subqueries, and CTEs
- `UNION` versus `UNION ALL`
- `EXISTS` versus `IN`
- Window functions and ranking
- `ROW_NUMBER`, `RANK`, and `DENSE_RANK`
- Practical PostgreSQL query patterns

### Chapter 3 — Normalization

[Normalization](02-databases/03-normalization.md)

- Why schema design matters before query tuning
- Functional dependencies and candidate keys
- Insertion, update, and deletion anomalies
- First, second, and third normal forms
- Boyce-Codd normal form
- A single order-entry example taken step by step
- Denormalization and controlled duplication
- When to normalize and when to denormalize

### Chapter 4 — Indexing and Query Execution

[Indexing and Query Execution](02-databases/04-indexing.md)

- What an index is, and what problem it solves
- B-trees and B+ trees: structure, height, and range scans
- Clustered versus non-clustered indexes
- Primary-key indexes and secondary indexes in PostgreSQL
- Composite indexes and the leftmost-prefix rule
- Unique, partial, expression, and covering indexes
- Selectivity and cardinality
- Index scans versus sequential scans
- `EXPLAIN` and `EXPLAIN ANALYZE`
- When an index hurts: writes, low selectivity, bloat, and maintenance
- A practical query-optimization workflow

### Chapter 5 — Transactions and ACID

[Transactions and ACID](02-databases/05-transactions-and-acid.md)

- What a transaction is and why atomicity matters
- The ACID properties, explained individually
- Commit, rollback, and savepoints
- The transaction lifecycle inside a database
- Write-ahead logging and crash recovery
- Durability versus replication
- Isolation versus consistency
- Real transaction examples from payments and inventory

### Chapter 6 — Concurrency Control and Isolation

[Concurrency Control and Isolation](02-databases/06-concurrency-control.md)

- Lost updates, dirty reads, non-repeatable reads, and phantom reads
- The four standard isolation levels
- Transaction timelines for each anomaly
- PostgreSQL's implementation of `READ COMMITTED`, `REPEATABLE READ`, and `SERIALIZABLE`
- Pessimistic locking and optimistic concurrency control
- Shared and exclusive locks; row-level and table-level locking
- Deadlocks in transactional systems
- Multi-version concurrency control (MVCC)
- Snapshot isolation and serialization failures
- Choosing an isolation level for a workload

### Chapter 7 — Distributed and Operational Databases

[Distributed and Operational Databases](02-databases/07-distributed-and-operational-databases.md)

- Replication and primary-replica topologies
- Read replicas, lag, failover, and read-after-write consistency
- Partitioning versus sharding
- Horizontal and vertical scaling
- Connection pooling
- Schema migrations
- Materialized views
- Stored procedures and triggers
- Backups, point-in-time recovery, and restore testing
- The CAP theorem and PACELC
- SQL versus NoSQL systems
- Eventual consistency and its practical consequences

### Chapter 8 — Backend Database Engineering

[Backend Database Engineering](02-databases/08-backend-data-engineering.md)

- How Spring Boot connects to PostgreSQL
- JDBC, `DataSource`, and connection pools
- Hibernate, JPA, and the ORM abstraction
- ORM versus raw SQL
- The N+1 query problem
- Lazy versus eager loading
- `@Transactional` semantics, propagation, and rollback rules
- Optimistic locking with `@Version`
- Pessimistic locking with `SELECT ... FOR UPDATE`
- Idempotency and duplicate-payment prevention
- Concurrency in e-commerce and payment workflows
- Maintaining consistency without distributed transactions

### Chapter 9 — Database Scenario Questions

[Database Scenario Questions](02-databases/09-dbms-scenario-questions.md)

Fifteen end-to-end scenarios covering inventory, payments, reporting, migrations, replication, and concurrency.

## Part III — Computer Networks

A network request is a sequence of agreements: an address is found, a connection is established, bytes are framed, and an application protocol interprets them. These chapters follow that sequence from the physical link to the browser's rendering pipeline.

### Chapter 1 — Networking Fundamentals

[Networking Fundamentals](03-networking/01-networking-fundamentals.md)

- What a computer network is
- Why networking exists: resource sharing, communication, and distributed systems
- LAN, MAN, and WAN
- Network topologies and their trade-offs
- Client-server and peer-to-peer architectures
- Bandwidth, latency, and throughput
- Packet switching versus circuit switching
- The difference between a protocol and a product

### Chapter 2 — The OSI and TCP/IP Models

[The OSI and TCP/IP Models](03-networking/02-osi-and-tcp-ip.md)

- Why layered models exist
- The seven OSI layers and their responsibilities
- The four-layer TCP/IP model
- Protocols and data units at each layer
- Encapsulation and decapsulation
- A complete request traced through the layers
- OSI versus TCP/IP: useful abstraction versus historical model
- Common layer-confusion traps

### Chapter 3 — IP Addressing, MAC, ARP, NAT, and DHCP

[IP Addressing, MAC, ARP, NAT, and DHCP](03-networking/03-addressing-and-name-resolution.md)

- IPv4 addresses and header basics
- IPv6 and why it exists
- Public, private, static, and dynamic addressing
- Subnet masks and CIDR notation
- MAC addresses and the data-link layer
- ARP and same-subnet delivery
- Default gateways and routing at a conceptual level
- NAT and port forwarding
- DHCP and lease behavior
- Switches versus routers
- Interview traps about "the IP address of a website"

### Chapter 4 — TCP and UDP

[TCP and UDP](03-networking/04-tcp-and-udp.md)

- Connection-oriented versus connectionless transport
- The TCP three-way handshake
- Sequence numbers, acknowledgements, and byte streams
- TCP headers and the difference between ports and sockets
- Flow control and sliding windows
- Congestion control: slow start, AIMD, and modern algorithms
- Retransmission and timeout behavior
- The four-way connection termination and `TIME_WAIT`
- TCP reliability and its costs
- UDP's guarantees and deliberate omissions
- TCP versus UDP comparison
- When to choose each protocol

### Chapter 5 — HTTP and HTTPS

[HTTP and HTTPS](03-networking/05-http-and-https.md)

- HTTP as a request-response application protocol
- Methods, safety, and idempotency
- Status-code families and common codes
- Headers, request bodies, and response bodies
- Cookies, sessions, and statelessness
- HTTP/1.1 persistent connections and head-of-line blocking
- HTTP/2 multiplexing, binary framing, and HPACK
- HTTP/3, QUIC, and why UDP returns to the web
- HTTPS, TLS, and the difference between SSL and TLS
- Symmetric and asymmetric cryptography
- Certificates, certificate authorities, and the TLS handshake
- REST APIs and Spring Boot controllers

### Chapter 6 — DNS and the Web Request Lifecycle

[DNS and the Web Request Lifecycle](03-networking/06-dns-and-web-lifecycle.md)

- What DNS is and why a naming layer is necessary
- Recursive and iterative resolution
- The resolver cache and TTLs
- Common DNS record types: A, AAAA, CNAME, MX, TXT, and NS
- The complete sequence from typing a URL to rendering a page
- Browser caching, service workers, and conditional requests
- CDN behavior and edge caching
- Where time is spent in a typical request
- Diagnostic tools and mental models

### Chapter 7 — Security, Proxies, Scaling, and Real-Time Communication

[Security, Proxies, Scaling, and Real-Time Communication](03-networking/07-security-and-architecture.md)

- Firewalls and network security boundaries
- Forward proxies versus reverse proxies
- Load balancers and traffic-management policies
- VPNs and encrypted tunnels
- The same-origin policy and CORS
- Authentication versus authorization
- Session-based authentication
- JWT: structure, signing, claims, and revocation
- Rate limiting and abuse prevention
- WebSockets and server-sent events
- REST versus WebSockets
- CDNs and edge delivery

### Chapter 8 — Network Scenario Questions

[Network Scenario Questions](03-networking/08-network-scenario-questions.md)

Fifteen end-to-end scenarios covering slow APIs, DNS failures, TLS, load balancing, WebSockets, and production troubleshooting.

## Part IV — Interview Mastery

### Section A — Top 100 Most Important CS Fundamentals Questions

[Top 100 Questions](04-interview-mastery/01-top-100-questions.md)

The highest-value questions across operating systems, databases, and networking, with concise but complete answers.

### Section B — Top 50 Tricky Follow-Up Questions

[Tricky Follow-Ups](04-interview-mastery/02-tricky-follow-ups.md)

Questions designed to test whether you understand the mechanism rather than only the definition.

### Section C — Backend Developer CS Fundamentals

[Backend Developer Fundamentals](04-interview-mastery/03-backend-developer-fundamentals.md)

A synthesis of the three subjects for backend engineering: request handling, persistence, concurrency, networking, and failure modes.

### Section D — Project-Based Interview Connections

[Project Connections](04-interview-mastery/04-project-interview-connections.md)

How to explain Spring Boot, PostgreSQL, React, REST APIs, JWT authentication, transactions, locking, and idempotency through the fundamentals in this book.

### Section E — Mock Interviews

[Mock Interviews](04-interview-mastery/05-mock-interviews.md)

Three complete mock interviews: beginner, intermediate, and product-company level. Each includes questions, expected answers, follow-ups, and evaluation criteria.

### Section F — Final Revision Sheets

[Revision Sheets](04-interview-mastery/06-revision-sheets.md)

One-page summaries for operating systems, databases, and networking, designed for active recall rather than passive rereading.

---

## Suggested reading paths

**Time-constrained interview preparation:** Read the revision sheets first, then the chapters on processes/threads, synchronization, transactions, indexing, TCP, HTTP, and DNS. Use the scenario banks to test integration.

**Backend-focused preparation:** Read all database chapters, especially indexing, transactions, isolation, and backend data engineering; then read the OS chapters on processes, concurrency, and memory; then the networking chapters on TCP, HTTP, DNS, and security.

**Strong-theory preparation:** Read linearly. The numerical scheduling examples, normalization walkthrough, isolation timelines, and network traces are designed to reward careful reading.
