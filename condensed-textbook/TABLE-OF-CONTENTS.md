# Table of Contents

## Front matter

- [Overview](README.md) — purpose, audience, and how this edition differs from the full textbook
- [How to use this book](HOW-TO-USE.md) — reading paths, chapter anatomy, and how to work the questions

## Part I — Operating Systems

The kernel, processes, scheduling, synchronization, memory, and the boundary between Java and the OS.

| Chapter | Covers |
| --- | --- |
| [1. Foundations and architecture](01-operating-systems/01-os-foundations.md) | What the OS manages, kernel vs. user space, system calls, interrupts, design variants |
| [2. Processes and threads](01-operating-systems/02-processes-and-threads.md) | PCB, states, context switching, thread models, concurrency vs. parallelism |
| [3. CPU scheduling](01-operating-systems/03-cpu-scheduling.md) | Metrics, FCFS/SJF/RR/priority, one worked example, real-world schedulers |
| [4. Synchronization](01-operating-systems/04-synchronization.md) | Critical sections, mutexes, semaphores, monitors, producer–consumer, readers–writers, philosophers |
| [5. Deadlocks](01-operating-systems/05-deadlocks.md) | Four conditions, prevention vs. avoidance vs. detection, Banker's algorithm, database deadlocks |
| [6. Memory management](01-operating-systems/06-memory-management.md) | Paging, TLB, page faults, replacement, thrashing, stack vs. heap |
| [7. I/O, files, and the JVM](01-operating-systems/07-io-files-and-jvm-memory.md) | Buffering, spooling, DMA, disk scheduling, file systems, leaks, GC |
| [8. Scenario review](01-operating-systems/08-os-scenario-questions.md) | Ten production-style incidents and what they reveal |

## Part II — Database Management Systems

Relational modeling, SQL, indexes, transactions, isolation, and the engineering decisions behind a backend.

| Chapter | Covers |
| --- | --- |
| [1. Relational fundamentals](02-databases/01-dbms-fundamentals.md) | Relations, keys, constraints, integrity, why a file system is not enough |
| [2. SQL](02-databases/02-sql.md) | DDL/DML/DQL/DCL/TCL, joins, subqueries, CTEs, window functions |
| [3. Normalization](02-databases/03-normalization.md) | 1NF → 2NF → 3NF → BCNF on one running example, and when to denormalize |
| [4. Indexing](02-databases/04-indexing.md) | B+ trees, clustered vs. non-clustered, composite and covering indexes, `EXPLAIN` |
| [5. Transactions and ACID](02-databases/05-transactions-and-acid.md) | Atomicity, durability, WAL, commit and rollback |
| [6. Isolation and concurrency](02-databases/06-concurrency-control.md) | Anomalies, isolation levels, MVCC, pessimistic vs. optimistic control |
| [7. Distributed operations](02-databases/07-distributed-and-operational-databases.md) | Replication, sharding, pooling, migrations, CAP |
| [8. Backend integration](02-databases/08-backend-data-engineering.md) | JDBC, JPA/Hibernate, N+1, `@Transactional`, `@Version`, idempotency |
| [9. Scenario review](02-databases/09-dbms-scenario-questions.md) | Ten practical failures and the reasoning that resolves them |

## Part III — Computer Networks

Layering, addressing, transport protocols, HTTP and TLS, name resolution, and service architecture.

| Chapter | Covers |
| --- | --- |
| [1. Fundamentals](03-networking/01-networking-fundamentals.md) | Topology, bandwidth vs. latency, packet switching |
| [2. Layering and encapsulation](03-networking/02-osi-and-tcp-ip.md) | OSI vs. TCP/IP, PDUs, routers vs. switches |
| [3. Addressing](03-networking/03-addressing-and-name-resolution.md) | IPv4/IPv6, CIDR, MAC, ARP, NAT, DHCP |
| [4. TCP and UDP](03-networking/04-tcp-and-udp.md) | Handshake and teardown, flow vs. congestion control, when UDP wins |
| [5. HTTP and TLS](03-networking/05-http-and-https.md) | Methods, status codes, HTTP/1.1–3, certificates, caching |
| [6. DNS and the request lifecycle](03-networking/06-dns-and-web-lifecycle.md) | Resolution, record types, the full path from URL to first byte |
| [7. Security and architecture](03-networking/07-security-and-architecture.md) | Firewalls, proxies, load balancers, CORS, sessions vs. JWT, WebSockets, CDNs |
| [8. Scenario review](03-networking/08-network-scenario-questions.md) | Ten incidents: timeouts, stale caches, certificate failures, connection drops |

## Part IV — Interview Drills

| Section | Contents |
| --- | --- |
| [A. Fifty core questions](04-interview-mastery/01-top-50-questions.md) | Fifteen OS, eighteen DBMS, seventeen network questions with short answers |
| [B. Tricky follow-ups](04-interview-mastery/02-tricky-follow-ups.md) | Twenty questions that test whether you know the boundaries of a claim |
| [C. Backend synthesis](04-interview-mastery/03-backend-synthesis.md) | How the three subjects combine in a request-handling path |
| [D. Mock interview](04-interview-mastery/04-mock-interview.md) | One timed mock with an evaluation rubric |
| [E. Revision sheets](04-interview-mastery/05-revision-sheets.md) | One-page tables per subject for final review |