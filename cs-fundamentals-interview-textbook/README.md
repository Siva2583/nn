# Computer Science Fundamentals for Software Engineering Interviews

### Operating Systems · Databases · Computer Networks

**A mechanism-first textbook for SDE, backend, Java, and full-stack interviews**

A single PDF edition of the complete book — all four parts, with a linked table of contents, PDF bookmarks, and page numbers — is available at [Computer-Science-Fundamentals-Interview-Textbook.pdf](Computer-Science-Fundamentals-Interview-Textbook.pdf). The Markdown chapters remain the source of truth; the PDF is generated from them. A shorter companion edition lives at [condensed-textbook/](../../condensed-textbook/README.md).

---

## About this book

Interview preparation for software engineering is not primarily a memory exercise. It is a test of whether you can reason from first principles when a question is unfamiliar. This book is therefore organized around *mechanisms*: why a component exists, what problem it solves, what happens inside it, where it breaks, and how it appears in real production systems.

It covers the three subjects that appear most often in CS fundamentals interviews:

- **Operating Systems** — processes, threads, scheduling, synchronization, deadlocks, memory, I/O, and the JVM's relationship to the OS.
- **Database Management Systems** — relational modeling, SQL, normalization, indexes, transactions, isolation, concurrency, replication, and backend integration.
- **Computer Networks** — layering, addressing, TCP and UDP, HTTP, TLS, DNS, and the architecture of modern web services.

The book assumes you can write code and have used a database or an API, but it does not assume you know what is happening underneath. Technical terms are defined when they first become important. Numerical examples, transaction timelines, ASCII diagrams, SQL, and Java/Spring Boot examples are used to make the mechanisms concrete.

## Who this book is for

This book is intended for:

- students and early-career engineers preparing for SDE or backend interviews;
- Java developers who want a deeper mental model of the JVM, threads, and persistence;
- full-stack developers who want to understand why a request is slow, why a transaction fails, or why a network call times out;
- practicing engineers who want a structured refresher rather than a collection of trivia.

You do not need to memorize every detail. The goal is to build a causal model you can reconstruct under pressure.

## How the book is organized

The book has four parts.

### Part I — Operating Systems

Seven chapters move from the boundary between user code and the kernel through processes, scheduling, synchronization, deadlocks, memory management, and the I/O/file/GC topics that interviewers connect to Java.

### Part II — Databases

Eight chapters cover the relational model and SQL, normalization, indexing and query execution, transactions, isolation and concurrency, distributed database concepts, and the way Spring Boot, JDBC, Hibernate/JPA, and PostgreSQL fit together in backend applications.

### Part III — Computer Networks

Seven chapters cover the network fundamentals, the OSI and TCP/IP models, addressing and name resolution, TCP and UDP, HTTP and HTTPS, the full URL-to-render lifecycle, and the security/architecture layer used by modern web services.

### Part IV — Interview Mastery

This final part consolidates the material: a 100-question high-yield bank, 50 tricky follow-ups, a backend-specific synthesis, project-based explanations, three mock interviews, and concise revision sheets.

Every technical chapter ends with a question bank containing:

- 10 basic questions;
- 10 intermediate questions;
- 5 advanced or tricky questions.

Each question includes a direct answer, a plain-English explanation, a likely follow-up, and the answer to that follow-up. The subject-level scenario banks then ask you to combine several concepts at once, which is closer to how real interviews unfold.

## A note on examples

Examples use **Java**, **Spring Boot**, **PostgreSQL**, **REST APIs**, and **React** where those examples make the mechanism clearer. They are not meant to say that other languages or databases work differently in principle. The important part is the underlying invariant: a process has a kernel-managed execution context, a transaction has an isolation boundary, a request crosses a protocol stack, and so on.

PostgreSQL is used as the reference relational database because its behavior is explicit and well documented. Where an implementation detail matters, the text says so. In particular, PostgreSQL's `REPEATABLE READ` is snapshot isolation, not full serializability, and its `SERIALIZABLE` level uses serializable snapshot isolation with possible serialization failures.

## A note on theory versus production

Interview answers often blur two different questions:

1. **What does the textbook model say?**
2. **What does this particular production system actually do?**

Both matter. A clean theoretical answer can be wrong if it ignores implementation details; an implementation anecdote can be wrong if it ignores the invariant. This book consistently separates the two. When an implementation detail is important, it is labeled as such.

## How to read a chapter

Each chapter follows a rough arc:

1. **The problem** — what limitation or failure mode motivated the topic.
2. **The mechanism** — the internal steps and data structures.
3. **The trade-off** — what the mechanism costs, optimizes, or assumes.
4. **A concrete example** — usually Java, SQL, or a network trace.
5. **Interview framing** — how to explain the idea in plain, confident language.
6. **Question bank** — basic, intermediate, and advanced questions with follow-ups.

You do not have to read linearly. If you are preparing for a specific interview, use the table of contents and the revision sheets at the end of each subject as a map, then read the chapters that cover the gaps.

---

*This book is deliberately mechanism-heavy. If a sentence feels too detailed, ask what invariant it protects. That question is usually the key to the interview answer.*
