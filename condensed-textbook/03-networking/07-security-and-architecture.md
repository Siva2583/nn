# Chapter 7 — Security and Service Architecture

Modern web security is mostly about boundaries: where one trust domain ends and another begins. Firewalls, proxies, load balancers, CORS, and tokens are tools for drawing and enforcing those lines.

## The mechanism

A **firewall** enforces rules on traffic — addresses, ports, protocols — and, in its stateful form, tracks connections. A **web application firewall** inspects HTTP payloads for known attack patterns, but it is a filter, not a substitute for safe code.

**Proxies** act on behalf of one side. A **forward proxy** represents clients; a **reverse proxy** represents servers, terminating TLS, routing by path or host, caching static content, and hiding backend topology. A **load balancer** distributes requests across instances; layer-4 devices forward connections, layer-7 devices understand HTTP and can route by path or header.

**CORS** is a browser-enforced mechanism: a server opts in to cross-origin reads by sending headers such as `Access-Control-Allow-Origin`, and non-simple requests trigger a preflight `OPTIONS`. Crucially, CORS restricts what browser JavaScript can read; it does not protect the server from non-browser clients, and it is not authorization.

**Authentication** establishes identity; **authorization** decides what that identity may do. **Sessions** keep state server-side and carry an identifier in a cookie, which makes revocation straightforward. **JWTs** are self-contained signed tokens: verification is local and cheap, but revocation is difficult because the server does not consult shared state by default.

**WebSockets** upgrade an HTTP connection into a persistent, full-duplex channel with its own framing. **Server-Sent Events** stream one-way updates over HTTP with automatic reconnection. The choice depends on directionality and message volume: request–response polling, one-way push, or bidirectional messaging.

## Where it breaks

CORS misconfigurations expose data to other origins without fixing authorization; a permissive `Access-Control-Allow-Origin: *` combined with credentials is a serious error. Stateless JWTs outlive logout unless revocation is engineered in. WebSocket connections are long-lived and stateful, which complicates load balancing, autoscaling, and graceful deploys. And a reverse proxy that caches responses can serve stale content after a deployment unless cache keys or invalidation are handled.

## Interview answer

"Security architecture is mostly about trust boundaries. A firewall or network policy limits which flows reach a service; a reverse proxy or load balancer terminates TLS, routes requests, and hides backends. CORS is a browser-side read policy, not server-side authorization. Authentication establishes identity — sessions via server-side state, or JWTs via signed claims — while authorization decides permissions and must be enforced on the server for every sensitive action. Long-lived channels such as WebSockets trade simplicity of connection management for stateful infrastructure: they must be drained on deploy, balanced per connection, and protected with heartbeats."

## Traps

- **"CORS blocks the request."** The browser may send it and hide the response; the server still receives it.
- **"A JWT proves the user is logged in."** It proves the token was issued by a trusted party and is unmodified; it does not prove the user is still active.
- **"A load balancer removes bottlenecks."** If all backends share a slow database, distributing requests increases contention.

## Key terms

- **Preflight** — the `OPTIONS` request browsers send before a cross-origin request with non-simple headers.
- **Revocation** — invalidating a credential before its natural expiry.
- **Graceful drain** — stopping new connections while finishing existing ones during deploys.
- **Heartbeat** — periodic traffic that detects dead peers on long-lived connections.

## Questions

**1. Why can a browser block a response while the server still processes the request?** — CORS is applied client-side after the response arrives; the server has already executed the handler.

*Follow-up:* What does that imply for authorization? — The server must enforce it; CORS is not an access-control mechanism.

**2. How can a JWT be revoked?** — Short expiry plus a revocation list or token-version check, or a server-side session that remains authoritative.

*Follow-up:* What is the trade-off? — Reintroducing shared state reduces the statelessness that motivated tokens.

**3. Why are WebSockets harder to scale than HTTP requests?** — A request releases its resources when done; a socket stays open and consumes memory and file descriptors for its lifetime.

*Follow-up:* How do teams handle deploys? — Connection draining, heartbeats, and reconnect logic on the client.

**4. What is the difference between a reverse proxy and a load balancer?** — A reverse proxy handles server-side request routing; a load balancer distributes across backends. Many products provide both, which is why the terms overlap.

**5. Why is a shared session store often needed?** — Multiple instances must validate the same session; without shared state, a request may land on an instance that does not know the user.