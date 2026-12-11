# Section D — Project-Based Interview Connections

Interviewers often ask, "Tell me about a project you built," and then follow up on the technical decisions underneath it. The opportunity is not to list frameworks. It is to use your project as a concrete instance of the fundamentals in this book. A strong project story connects a business requirement to a mechanism, explains the trade-off, and acknowledges what would change under different constraints.

A useful rule: **do not invent architectural details.** If your project used a simple session cookie, do not claim it used JWTs. If it did not use a database transaction, do not imply it did. The interviewer may probe the exact choice. Instead, explain what your project actually did, why that choice was reasonable at the time, and what you would do differently with a larger scale or a stricter consistency requirement.

## D.1 A Spring Boot and PostgreSQL order-flow project

Suppose you built an e-commerce service with Spring Boot, PostgreSQL, REST endpoints, and a React frontend. You can use one order-placement flow to connect most of the backend fundamentals.

**The business flow:** a customer adds items to a cart, submits an order, and the system creates the order, reserves inventory, and records a payment intent.

**The HTTP layer:** the React client sends a `POST /orders` request with a JSON body. The request crosses the network as TCP segments; if the site is HTTPS, it is encrypted inside TLS. The load balancer or reverse proxy terminates TLS and forwards the request to an application instance. The controller deserializes the JSON and validates the request shape. Validation at this boundary prevents malformed data from reaching the business logic, but it is not a substitute for authorization or database constraints.

**The transaction layer:** the service method opens a database transaction. It inserts the order header, inserts one or more order-line rows, and updates inventory. If any step fails, the transaction rolls back. The transaction boundary should be short; it should not include a call to a slow external service or a wait for user input. The database's atomicity guarantees that the order and its lines are not partially committed.

**The concurrency layer:** two customers may try to buy the last item at the same time. A read-then-write sequence in Java is not sufficient, because both threads can read the same quantity before either updates it. A conditional update such as `UPDATE inventory SET quantity = quantity - 1 WHERE product_id = ? AND quantity >= 1` makes the reservation atomic. If the update affects zero rows, the service returns a conflict or a "no longer available" response. Alternatively, a pessimistic lock (`SELECT ... FOR UPDATE`) can serialize the decision, but it holds locks longer and can increase contention.

**The ORM layer:** if the project uses Spring Data JPA, the order and line entities are mapped to tables. A lazy `Order.items` relationship can cause an N+1 query if the code iterates over orders and accesses items one by one. A join fetch or an entity graph can load the relationship in the same query. If the order flow needs only a summary, a projection query may be simpler and more efficient than hydrating full entities.

**The consistency layer:** the order row and inventory update should either both commit or both roll back. If the payment provider is called after the database commit, a failure in the payment call leaves an order in an unpaid state; that is an application workflow problem, not a database transaction problem. A state machine (`pending_payment`, `paid`, `cancelled`) makes the intermediate state explicit. An idempotency key on the payment request prevents a client retry from creating a second charge.

**The interview explanation:** "The order endpoint is transactional: it creates the order and reserves inventory in one database transaction. The inventory reservation uses a conditional update so that two concurrent requests cannot both take the last unit. The payment call happens after the transaction and uses an idempotency key; the order state machine records whether the payment succeeded. I would not hold the database transaction open while waiting for the payment provider."

That answer connects HTTP, transactions, concurrency, and external-service boundaries without pretending that one mechanism solves all of them.

## D.2 A React, REST, and JWT authentication project

Suppose you built a React single-page application that authenticates users and calls a REST API. The authentication design is the richest part of the story.

**The browser side:** React sends an `Authorization` header or a cookie with each request. The browser enforces the same-origin policy; if the API is on a different origin, the server must send appropriate CORS headers. React's fetch or Axios client does not bypass the browser's security model. A failed authentication request should be handled as an application state, not merely a generic network error.

**The token side:** if the project uses JWTs, the client stores the token and attaches it to requests. The server verifies the signature and claims before authorizing the request. A JWT is not encrypted by default; it should not contain sensitive data. If the project stores tokens in `localStorage`, explain that this is convenient but exposes them to JavaScript-based attacks; an `HttpOnly` cookie reduces that risk but introduces CSRF considerations. If the project uses opaque session cookies instead, explain that the server looks up the session and can revoke it immediately.

**The authorization side:** authentication alone is not enough. A request to `GET /orders/1001` must verify that the authenticated user owns or is otherwise permitted to access that order. A common bug is to trust an order ID from the client and query it without a tenant or owner predicate. The database query is the enforcement point; hiding a button in React is not security.

**The interview explanation:** "The React app sends the user's token with each request. The API verifies the token and then checks ownership at the data-access layer, because the UI cannot enforce authorization. I would not put sensitive data in the JWT payload, and I would prefer short-lived access tokens with a revocation strategy for logout or compromised sessions."

This answer shows that you understand the difference between transport security, authentication, and authorization. It also acknowledges the limits of the chosen design.

## D.3 A real-time dashboard with WebSockets

Suppose you built a dashboard that displays live updates. A WebSocket connection can push events from the server to the browser without repeated polling. The interview conversation can connect this to several fundamentals.

**Connection lifecycle:** the WebSocket begins as an HTTP upgrade request, then becomes a persistent TCP connection. A proxy or load balancer must support long-lived connections and must not close them too aggressively. The client needs reconnection logic; a dropped TCP connection does not preserve the application's notion of a session.

**Message delivery:** TCP provides reliable, ordered delivery over the connection, but application-level acknowledgements may still be needed if the client must know that a message was processed. If the server sends updates faster than the client can render them, backpressure matters; an unbounded queue on the client can exhaust memory. A common design coalesces or batches updates.

**Scaling:** many open WebSocket connections consume memory and file descriptors. A load balancer may need sticky routing or a shared pub/sub layer so that a message published by one server instance reaches clients connected to another. This is a distributed-systems problem, not just a protocol choice.

**The interview explanation:** "The WebSocket gives us server-initiated updates without polling. The hard parts are reconnection and fan-out: if the event is published on one instance, all connected clients need to receive it, so we need a shared message bus or a routing layer. I would also add application-level acknowledgements for events that must be processed exactly once."

That explanation treats WebSockets as one component in a system rather than as a magic real-time switch.

## D.4 A mapping table for project stories

| Project feature | Fundamentals to invoke | A useful follow-up |
|---|---|---|
| Spring Boot REST controller | HTTP semantics, status codes, validation, CORS | Why did you return `201` instead of `200`? |
| PostgreSQL transaction | ACID, isolation, rollback, locking | What happens if two requests update the same row? |
| JPA repository | ORM, N+1, lazy loading, query planning | How many queries does this endpoint issue? |
| JWT login | Authentication, token integrity, revocation | How do you handle logout or a compromised token? |
| Session cookie | HTTP state, cookies, session store | How do you scale sessions across instances? |
| Optimistic `@Version` | Lost updates, compare-and-set, retries | What do you do when `OptimisticLockException` occurs? |
| `SELECT ... FOR UPDATE` | Pessimistic locking, deadlocks | How long do you hold the lock? |
| Idempotency key | Exactly-once effects, retries, timeouts | Where is the key stored atomically with the result? |
| React fetch | Browser security, CORS, HTTP caching | Why does the browser block this response? |
| WebSocket | TCP, framing, backpressure, reconnection | What happens when the connection drops mid-message? |
| Docker/deployment | Process isolation, environment, networking | How does the application discover the database? |

## D.5 Handling gaps honestly

You will not remember every detail of a project, and interviewers respect honesty more than invention. If a follow-up asks about a mechanism you are unsure of, say what you know and separate observation from inference:

> "In the version I worked on, the database connection was managed by the framework's pool; I did not tune the pool size myself. I understand the trade-off — a larger pool can increase concurrency but also increases database pressure — but I would need to inspect the configuration to explain the specific setting."

That answer is stronger than a fabricated detail. It also gives the interviewer a chance to explore the part of the system you understand well. The goal is not to claim omniscience; it is to demonstrate a reliable way of reasoning about the system.
