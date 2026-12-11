# Seven-Day Interview Plan

A day-by-day schedule built on the condensed edition. It assumes **two focused hours a day** and one hard rule: every day ends with you explaining something aloud, not with something merely read.

## How each day is structured

| Block | Time | What happens |
| --- | --- | --- |
| Read | 15–25 min | One or two condensed chapters, straight through |
| Teach-back | 5 min | Close the book and deliver the chapter's interview answer from memory |
| Questions | 15–20 min | Attempt the chapter's questions before checking the answers |
| Drills | 30–40 min | Numerical or coding exercises, done on paper or a scratch editor |
| Notes | 10 min | Write down every point you hesitated on; this becomes your Day 7 review list |

If a block overruns, cut into the drills — never into the teach-back. The teach-back is the part that converts reading into retrievable knowledge.

## Day 1 — Operating systems: foundations, processes, scheduling

**Read:** OS Ch1 (p12), Ch2 (p14), Ch3 (p16).

**Focus:** kernel/user boundary and system calls; process states and context switching; the four scheduling metrics.

**Questions:** Ch1 Q1–Q5, Ch2 Q1–Q5, Ch3 Q1–Q5 — answer aloud before reading the answers.

**Drills (40 min):**
- Draw the process state diagram from memory and label every transition.
- Six scheduling problems: compute completion, waiting, turnaround, and response time for FCFS, SJF, SRTF, and round robin (two different quanta).
- One question on why SJF's average waiting time is optimal but unfair.

**Success check:** you can explain why a smaller time quantum improves response time while increasing overhead, without notes.

## Day 2 — Database fundamentals, SQL, transactions

**Read:** DBMS Ch1 (p29), Ch2 (p31), Ch5 (p37).

**Focus:** keys and constraints; query evaluation order and joins; ACID and the write-ahead log.

**Questions:** Ch1 Q1–Q5, Ch2 Q1–Q5, Ch5 Q1–Q5.

**Drills (40 min):**
- Write five queries from scratch: second-highest salary; rows appearing more than once; employees earning more than their manager; top three orders per customer using a window function; customers with no orders.
- Explain, in one paragraph, why the log must be flushed before the commit is acknowledged.

**Success check:** you can state the logical order of SQL clauses and explain why an alias works in `ORDER BY` but not `WHERE`.

## Day 3 — Networks: fundamentals, layering, addressing, transport

**Read:** CN Ch1 (p48), Ch2 (p50), Ch3 (p52), Ch4 (p54).

**Focus:** bandwidth vs. latency; encapsulation; subnetting; the TCP handshake and windowing.

**Questions:** Ch1 Q1–Q5, Ch2 Q1–Q5, Ch3 Q1–Q5, Ch4 Q1–Q5 (select the five that test mechanism).

**Drills (40 min):**
- Ten subnetting problems: given an address and prefix, state the network, broadcast, and usable range; then choose the minimum prefix that supports N hosts.
- Trace a TCP connection: list the segments in order, then explain what the third segment establishes.
- One problem on why the sender's rate is bounded by the smaller of the advertised and congestion windows.

**Success check:** you can compute a subnet's host count and explain the handshake without looking.

## Day 4 — Synchronization, deadlock

**Read:** OS Ch4 (p18), Ch5 (p20).

**Focus:** mutual exclusion and condition variables; the four deadlock conditions and the recovery options.

**Questions:** Ch4 Q1–Q5, Ch5 Q1–Q5.

**Drills (40 min):**
- Two Banker's algorithm problems: given a claim matrix and available resources, decide whether each request is safe.
- One wait-for graph: identify the cycle and name a victim.
- One design question: how would you break a deadlock risk in a bounded buffer with two condition variables?

**Success check:** you can explain why the predicate inside a condition-variable wait must be re-checked in a loop.

## Day 5 — Normalization, indexing, isolation

**Read:** DBMS Ch3 (p33), Ch4 (p35), Ch6 (p39).

**Focus:** 1NF → BCNF on one running example; B+ tree behavior and composite-index ordering; anomalies and isolation levels.

**Questions:** Ch3 Q1–Q5, Ch4 Q1–Q5, Ch6 Q1–Q5.

**Drills (40 min):**
- Five functional-dependency problems: compute closures, identify candidate keys, and normalize a table to 3NF.
- Five query-to-index problems: given `WHERE` and `ORDER BY` clauses, propose an index and justify the column order.
- One write-skew scenario: describe the anomaly and the isolation level that prevents it.

**Success check:** you can justify a composite index's column order from the query, not from habit.

## Day 6 — Memory, I/O, distributed operations, backend integration

**Read:** OS Ch6 (p22), OS Ch7 (p24), DBMS Ch7 (p41), DBMS Ch8 (p43).

**Focus:** paging and replacement; buffering/DMA/file systems; replication, sharding, pooling; ORM and transaction boundaries.

**Questions:** Ch6 Q1–Q5, Ch7 Q1–Q5, Ch7 DBMS Q1–Q5, Ch8 Q1–Q5.

**Drills (40 min):**
- Three page-replacement problems: FIFO, LRU, and optimal on the same reference string; count faults and explain the difference.
- One replication scenario: a write succeeds on the primary; a read replica returns the old value. Explain why and name two fixes.
- One code-reading exercise: a method annotated `@Transactional` that calls another annotated method in the same class — what happens, and why?

**Success check:** you can explain why an LRU implementation is approximated rather than exact, and why a self-invocation bypasses a transaction annotation.

## Day 7 — Web: HTTP, TLS, DNS, security

**Read:** CN Ch5 (p56), Ch6 (p58), Ch7 (p60).

**Focus:** method semantics and status codes; the URL-to-page lifecycle; proxies, CORS, sessions vs. tokens.

**Questions:** Ch5 Q1–Q5, Ch6 Q1–Q5, Ch7 Q1–Q5.

**Drills (40 min):**
- Trace one cold page load stage by stage, naming the protocol used at each stage and where a failure would surface.
- Compare session cookies and JWTs on revocation, scaling, and exposure; give one scenario where each is the better choice.
- One CORS scenario: a request succeeds from `curl` but fails in the browser — explain both observations.

**Success check:** you can draw the request lifecycle from URL to first byte and point to the exact stage where a given symptom appears.

## Where the drills fit

The plan deliberately keeps the explanatory reading in condensed form and pushes repetition into drills. If the numerical work feels slow, do three problems rather than six — the mechanism matters more than volume, and the questions already test recognition.

## Week two, or evenings

Part IV of the condensed edition (p65–77) is not scheduled above because it is review material, not new content: the fifty-question bank, the tricky follow-ups, the backend synthesis, one timed mock, and the one-page revision sheets. A sensible use is:

- **Day 7 evening:** skim the revision sheets for OS, DBMS, and networks.
- **Day 8 (or two evenings):** take the timed mock without notes, then read the rubric and score yourself honestly.
- **Before the interview:** re-read only the revision sheet of the subject you feel weakest in.

## If you fall behind

Protect the sequence, not the volume. The dependencies are: processes before scheduling; scheduling before synchronization; transactions before isolation; layering before addressing; addressing before transport. If you miss a day, move its questions to the next morning and drop that day's drills — do not skip ahead to a chapter that assumes the previous one.