# Section D — A Timed Mock Interview

Forty-five minutes, five questions, no notes. Say your answer aloud; the follow-ups are where depth is tested. The rubric at the end is the same one an interviewer would apply.

## Question 1 — Processes and threads (8 minutes)

"A service handles requests with a fixed pool of worker threads. Under load, latency rises sharply even though the CPU is only half utilized. Explain what might be happening and how you would confirm it."

**Expected points:** pool exhaustion and queueing; blocked threads waiting on I/O or locks; queue depth growing while CPU stays idle; Little's law explaining latency growth.

**Follow-up:** "Would adding more threads help?" — Only if the bottleneck is parallelizable work; if threads block on a shared resource, more threads increase contention.

## Question 2 — Synchronization (8 minutes)

"Two threads increment a shared counter, and the final value is lower than expected. Diagnose it, then design a correct fix and explain its cost."

**Expected points:** read-modify-write is not atomic; lost updates; fix with atomic increment or a lock; cost is contention and reduced parallelism; `volatile` alone is insufficient.

**Follow-up:** "When would a lock be preferable to an atomic?" — When the update spans multiple fields that must change together.

## Question 3 — Transactions and isolation (10 minutes)

"Two users can simultaneously book the last seat. Describe the failure, then compare two designs: a conditional update and a `SELECT ... FOR UPDATE`."

**Expected points:** read-then-write race; conditional update is atomic and avoids holding locks; `FOR UPDATE` serializes but holds the lock longer; both prevent overselling; isolation level matters.

**Follow-up:** "What if the seat is released on timeout?" — An expiry job must decrement stock, and reservations need a status column to avoid double release.

## Question 4 — Networking (8 minutes)

"An API works from `curl` but fails in the browser with a CORS error. Explain what is happening, and why it is not a server-side authorization problem."

**Expected points:** browser enforces CORS; `curl` ignores it; the server likely processed the request; preflight for custom headers; CORS constrains browser reads, not access control.

**Follow-up:** "What would you check first?" — Response headers and the request's method/headers; then whether the endpoint needs to return `Access-Control-Allow-*` for `OPTIONS`.

## Question 5 — Synthesis (11 minutes)

"A payment request times out on the client, the server reports success, and the user retries. Walk me through what happens at each layer, and design the fix end to end."

**Expected points:** timeout does not imply failure; retry creates duplicate side effects; idempotency key; transaction boundary; outbox for downstream notification; monitoring for duplicate attempts.

**Follow-up:** "How would you prove the fix works?" — Replay the same key and verify a single charge; test with a simulated lost response.

## Evaluation rubric

| Dimension | Weak | Competent | Strong |
| --- | --- | --- | --- |
| Mechanism | States outcomes without cause | Explains the mechanism correctly | Explains mechanism and trade-offs |
| Precision | Uses terms loosely | Uses terms accurately | Distinguishes near-synonyms precisely |
| Failure modes | Misses the obvious failure | Names the main failure | Anticipates secondary failures |
| Communication | Jargon-heavy or vague | Clear and structured | Clear, concise, and prioritized |
| Follow-ups | Repeats the initial answer | Extends correctly | Extends with a new angle or example |

A competent candidate answers four of five cleanly with accurate mechanisms. A strong candidate does the same and, on follow-ups, introduces a trade-off or a concrete example without being prompted.