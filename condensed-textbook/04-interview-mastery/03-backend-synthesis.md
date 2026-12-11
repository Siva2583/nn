# Section C — Backend Synthesis

Interviews rarely ask about TCP or transactions in isolation; they ask what happens when a user clicks "pay". This section traces one request end to end and marks where each discipline's guarantees apply.

## The path of a request

1. **Name resolution.** The browser resolves `api.example.com` through a resolver, which may answer from cache. If the record is stale or the resolver is slow, the delay appears before any connection exists.
2. **Connection.** A TCP handshake establishes a connection; if a keep-alive connection exists, this step is skipped.
3. **TLS.** For HTTPS, the client validates the certificate chain and negotiates keys. A misconfigured chain fails here, before HTTP exists.
4. **Request.** The client sends method, path, headers, and body. Redirects add round trips; cookies or tokens add headers.
5. **Edge.** A load balancer or reverse proxy selects a backend, possibly after checking health or rate limits.
6. **Application.** The request is parsed, authenticated, authorized, and mapped to business logic.
7. **Transaction.** The application opens a transaction, executes statements, and commits — or rolls back on error.
8. **Query execution.** The planner chooses an access path; an index may satisfy a predicate, or the engine scans.
9. **Durability.** The commit record reaches the write-ahead log; the data page may be written later.
10. **Response.** The result is serialized, possibly with caching headers, and returned through the same path in reverse.

## Where each subject enters the picture

| Stage | Discipline | Typical failure |
| --- | --- | --- |
| Resolution | Networking | Stale or slow DNS; negative caching |
| Connection | Networking | SYN loss, port exhaustion, MTU issues |
| TLS | Networking | Expired certificate, hostname mismatch |
| Edge | Networking | Misconfigured health checks, CORS blocking reads |
| Application | OS + backend | Thread-pool starvation, blocking calls |
| Transaction | Databases | Deadlock, serialization failure, lock contention |
| Query | Databases | Missing index, stale statistics, N+1 |
| Commit | Databases | Slow fsync, WAL contention |
| Response | Networking | Large payload, compression choices |

## A worked failure

A user reports that a payment succeeded but the confirmation page never loaded. The likely chain: the client timed out waiting, retried, and the retry created a duplicate charge; or the server committed and the response was lost. The database shows one committed transaction; the payment provider shows two. The fix is not in the network — it is an idempotency key plus a retry policy, with the outbox pattern if the confirmation must be published reliably.

The diagnostic discipline is the same in every layer: identify the boundary where the guarantee stops, then measure at that boundary.

## Synthesis questions

**1. A request is slow but the database query is fast. Where do you look?** — Connection establishment, TLS, thread-pool wait, or lock contention in the application.

*Follow-up:* How do you distinguish them? — Server-side timing spans per stage; a thread dump shows blocked threads.

**2. Why can increasing load make a system slower per request?** — Queueing delay grows nonlinearly as utilization approaches saturation; contention for locks and connection pools compounds it.

*Follow-up:* What is the theoretical relationship? — Little's law links concurrency, arrival rate, and latency.

**3. Where would you place a cache in this path?** — Before the database for read-heavy data, at the edge for static assets, or in the application for computed values — each with its own invalidation problem.

*Follow-up:* What breaks first when the cache is stale? — User trust; correctness must be bounded explicitly.

**4. What does a transaction boundary protect against?** — Partial writes and interleaving anomalies; it does not protect against logical errors or external side effects.

*Follow-up:* What covers the gap? — Idempotency, retries, and reconciliation.