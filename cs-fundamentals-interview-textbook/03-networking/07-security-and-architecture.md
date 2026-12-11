# Chapter 7 — Security, Proxies, Scaling, and Real-Time Communication

## 7.1 Security boundaries and firewalls

A **firewall** enforces rules about which network traffic is allowed or denied. Firewalls can operate at different layers. A packet-filtering firewall examines IP addresses, ports, and protocols. A stateful firewall tracks active connections and allows return traffic for an established session. A **next-generation firewall** may inspect application-layer payloads or use threat intelligence. A **web application firewall (WAF)** focuses on HTTP traffic and patterns associated with attacks such as SQL injection or cross-site scripting.

A firewall is not a complete security strategy. It cannot fix an authentication flaw, a vulnerable dependency, or a misconfigured application. It can reduce the attack surface and segment networks, but security also depends on secure coding, patching, identity and access management, monitoring, and incident response. A default-deny rule set is a common starting point: allow only the traffic that is explicitly required, and log denials.

### Network segmentation

**Segmentation** divides a network into zones with different trust levels. A public web tier, an application tier, and a database tier may have different firewall rules between them. The database should not accept connections directly from the internet; it should accept them only from the application tier on a specific port. Segmentation limits lateral movement if an attacker compromises a host. It is a network-layer control that complements application authentication and authorization.

## 7.2 Proxies: forward and reverse

A **proxy** is an intermediary that forwards requests between clients and servers. Proxies can add caching, filtering, authentication, logging, or protocol translation. The direction of the proxy determines its role.

A **forward proxy** acts on behalf of the client. The client is configured to send requests to the proxy, and the proxy forwards them to the destination. From the destination's perspective, the request appears to come from the proxy. Forward proxies are common in corporate networks for content filtering, caching, and privacy. They can also introduce latency and complicate end-to-end security if the proxy terminates or inspects TLS.

A **reverse proxy** acts on behalf of the server. Clients connect to the reverse proxy as if it were the origin server; the proxy forwards requests to one or more backend servers. A reverse proxy can terminate TLS, route by path or host, compress responses, cache static content, and hide the internal topology. Nginx, HAProxy, Envoy, and cloud load balancers often provide reverse-proxy functionality.

The distinction is about which side the proxy represents, not about the direction of the bytes. Both forward and reverse proxies see traffic; the difference is who initiates the connection and who the proxy is protecting or presenting.

### TLS termination

A reverse proxy often terminates TLS: the client completes the TLS handshake with the proxy, and the proxy establishes a separate connection to the backend, which may be plain HTTP inside a trusted network. This centralizes certificate management and offloads cryptographic work, but it means the backend sees plaintext. If the internal network is not trusted, the proxy-to-backend connection may itself use TLS. The security boundary moves from the origin server to the proxy and its configuration.

## 7.3 Load balancers

A **load balancer** distributes incoming requests across multiple backend servers. It improves capacity, availability, and sometimes latency by routing to a healthy or nearby instance. Load balancers can operate at different layers:

- A **layer-4 load balancer** forwards TCP or UDP connections based on addresses and ports. It is protocol-agnostic and can distribute connections without understanding HTTP.
- A **layer-7 load balancer** understands HTTP and can route by path, host, header, or cookie. It can terminate TLS, rewrite requests, and inspect responses.

Common distribution strategies include round-robin, least-connections, weighted routing, and consistent hashing. **Health checks** remove unhealthy servers from rotation. **Sticky sessions** route a client to the same backend, which can be useful for stateful applications but reduces flexibility; stateless services and shared session stores are usually preferable. A load balancer improves availability only if the backends are genuinely independent and the health checks are meaningful. If every backend shares a single failing database, the load balancer cannot make the system healthy.

## 7.4 VPNs and encrypted tunnels

A **VPN (Virtual Private Network)** creates an encrypted tunnel between a client or network and a remote endpoint. A remote-access VPN lets a user reach a private network as if they were locally connected; a site-to-site VPN connects two networks. VPNs protect traffic from eavesdropping on the untrusted path, but they do not make the endpoint trustworthy and they do not provide anonymity by themselves. The VPN provider or enterprise gateway can see the traffic after decryption. A VPN is also not the same as a TLS connection: TLS protects a specific application connection end to end, while a VPN protects a broader network path and may carry many protocols.

## 7.5 Same-origin policy and CORS

The **same-origin policy (SOP)** is a browser security boundary. Two URLs have the same origin if they share the same scheme, host, and port. A page loaded from `https://app.example.com` is treated as belonging to that origin; JavaScript on the page generally cannot read responses from `https://api.example.com` or `http://app.example.com:8080` without explicit permission. The policy prevents a malicious page from reading data from an unrelated site using the user's cookies.

**CORS (Cross-Origin Resource Sharing)** is a controlled relaxation of the SOP. A server can send headers such as `Access-Control-Allow-Origin` to permit a browser to read its responses from another origin. For requests that are not considered "simple," the browser may send a preflight `OPTIONS` request to check whether the actual request is allowed. CORS is enforced by the browser, not by the server's authorization logic; a non-browser client can ignore CORS entirely.

A common misconception is that CORS prevents requests from being sent. In many cases, the browser sends the request and the server processes it, but the browser blocks the response from being read by the requesting JavaScript. CORS is about reading the response, not about server-side access control. It also does not replace authentication or authorization; it only governs browser-side cross-origin access.

## 7.6 Authentication and authorization

**Authentication** answers "who are you?" It establishes a principal's identity, typically through passwords, multi-factor authentication, certificates, or federated identity protocols. **Authorization** answers "what are you allowed to do?" It determines whether an authenticated principal can perform a specific action on a resource. The two are related but distinct: a user can be authenticated successfully and still receive a `403 Forbidden` response because they lack permission.

A common security mistake is to conflate authentication with authorization. A valid session or token proves identity; it does not imply access to every endpoint. Authorization decisions should be enforced server-side on every request, ideally with centralized policy logic, and should not rely on the client hiding UI elements. A user who can manipulate a request can attempt actions that the interface does not show; the server must reject unauthorized operations.

### OAuth 2.0 and OpenID Connect

OAuth 2.0 is an authorization framework that lets an application obtain limited access to a user's resources on another service without receiving the user's password. OpenID Connect (OIDC) is an identity layer built on OAuth 2.0 that provides an authentication assertion. These protocols are common in "Sign in with Google" flows. They are easy to misuse: OAuth tokens are not a generic login mechanism, and an access token for one service should not be treated as a session cookie for another. For many first-party web applications, a simple session cookie or a carefully designed token scheme is simpler and less error-prone than introducing a full federation protocol.

## 7.7 Session-based authentication

In a **session-based** authentication model, the server creates a session after a successful login and stores session data server-side. The client receives a session identifier, usually in a cookie:

```http
Set-Cookie: session_id=8f3c...; HttpOnly; Secure; SameSite=Lax
```

On each request, the server looks up the session ID in its session store and retrieves the associated user and permissions. Sessions are easy to revoke: deleting the server-side record invalidates the session immediately. They can also be inspected and audited. The trade-offs are storage and scaling: the session store must be available to all application instances, and session data can become stale or inconsistent if the store is partitioned. A stolen session cookie can be used by an attacker until it is revoked or expires, which is why `Secure`, `HttpOnly`, short lifetimes, and rotation after login matter.

## 7.8 JWT and token-based authentication

A **JWT (JSON Web Token)** is a compact, URL-safe token format with three parts separated by dots: a header, a payload, and a signature.

```text
eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9
.
eyJzdWIiOiIxMjM0NTY3ODkwIiwibmFtZSI6IkpvaG4gRG9lIiwiaWF0IjoxNTE2MjM5MDIyfQ
.
SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c
```

The header describes the signing algorithm; the payload contains claims such as `sub` (subject), `iss` (issuer), `aud` (audience), `exp` (expiration), and custom application claims; the signature verifies integrity. The payload is encoded, not encrypted by default. Anyone who obtains the token can decode the claims. A JWT should not contain secrets unless it is additionally encrypted with a separate mechanism.

A signed JWT lets a resource server verify the token without contacting an authorization server for every request, provided the verifier trusts the signing key. This can reduce central lookups and simplify stateless APIs. But JWT is not inherently more secure than a session cookie, and it is not a session-management system by itself. Important limitations include:

- **Revocation is difficult.** A stateless JWT remains valid until it expires unless the verifier checks a revocation list or maintains server-side state. Short expiration limits the damage but does not provide immediate logout.
- **Token size.** JWTs are larger than opaque session IDs, and every request carries them.
- **Claim freshness.** A token issued minutes ago may still say the user's role has not changed; authorization decisions can be stale.
- **Key management.** The signing key must be protected and rotated. Verification must use the correct algorithm and reject untrusted `alg` values.
- **Storage.** Browser-based JWTs stored in JavaScript-accessible storage can be stolen by cross-site scripting. `HttpOnly` cookies reduce that risk but reintroduce CSRF considerations.

A common production pattern is short-lived access tokens plus refresh tokens, with revocation and rotation for refresh tokens. Another pattern uses opaque tokens with a server-side lookup, which preserves revocation at the cost of some statelessness. The right choice depends on the threat model and operational constraints.

## 7.9 Rate limiting and abuse prevention

**Rate limiting** restricts how many requests a client or tenant can make in a given period. It protects availability, controls costs, and reduces abusive behavior. Common algorithms include the token bucket (allow bursts up to a capacity, refill over time), the leaky bucket (smooth traffic to a fixed rate), and sliding-window counters. A simple fixed-window counter can allow a burst at the boundary between windows; a sliding window avoids that but requires more state.

Rate limits can be applied per IP address, per user, per API key, or per tenant. A distributed rate limiter needs a shared counter or a coordination service; local per-instance counters can produce inconsistent limits across a cluster. A `429 Too Many Requests` response often includes headers such as `Retry-After` to tell the client when to retry. Rate limiting is not authentication and should not be used as a substitute for it; an attacker can distribute requests across many addresses. It is one layer in a broader abuse-prevention strategy.

## 7.10 WebSockets and server-sent events

**WebSockets** provide a persistent, full-duplex communication channel between client and server. The connection typically begins as an HTTP request with an `Upgrade: websocket` header; if the server accepts, the connection is upgraded from HTTP to the WebSocket protocol. After that, both sides can send messages independently over the established connection. WebSocket messages are framed and can be text or binary. The connection remains open until either side closes it or a network failure interrupts it.

WebSockets are useful for chat, collaborative editing, live dashboards, multiplayer games, and other applications where the server needs to push many small updates. They avoid the overhead of repeated HTTP request headers and can be more efficient than polling for frequent messages. But WebSockets introduce operational complexity: long-lived connections consume resources, load balancers must support connection draining and sticky routing, reconnection logic must handle dropped connections, and backpressure must be managed when a client cannot keep up. A WebSocket connection is not automatically "real-time" in the sense of guaranteed delivery; TCP provides reliability and ordering, but application-level acknowledgements may still be needed.

**Server-Sent Events (SSE)** is a simpler HTTP-based mechanism for one-way server-to-client streaming. The client opens an HTTP request, and the server keeps the response open and sends events as `text/event-stream`. SSE has automatic reconnection and simpler semantics than WebSockets, but it is one-way and text-oriented. SSE is a good fit for notifications, live feeds, or progress updates where the client does not need to send frequent messages on the same channel.

## 7.11 REST versus WebSockets

REST and WebSockets solve different problems. REST is an architectural style for request-response interactions over HTTP; WebSockets is a persistent bidirectional transport. A REST API is natural for operations that are initiated by the client and return a result: create order, fetch product, submit payment. A WebSocket is natural for server-initiated updates or a continuous two-way conversation.

They are not mutually exclusive. A system can expose a REST API for commands and use a WebSocket or SSE for notifications. A WebSocket connection can carry a JSON message that resembles a REST operation, but that does not make the WebSocket a REST API. The choice depends on the interaction pattern, latency requirements, connection lifetime, and operational complexity. For occasional updates, polling or SSE may be simpler than a WebSocket; for high-frequency bidirectional traffic, a persistent connection may be justified.

## 7.12 CDNs and edge security

A **CDN** distributes content across edge locations. It can cache static assets, accelerate dynamic content through optimized routes, terminate TLS, and apply security controls such as DDoS mitigation or a WAF. A CDN can improve availability and performance, but it is not a substitute for application security. A cached response may expose private data if cache keys and authorization headers are misconfigured; a CDN edge may see sensitive traffic unless end-to-end encryption is designed carefully.

CDN behavior depends on cache keys, `Cache-Control` headers, cookies, and query-string handling. A response that varies by `Authorization` header must not be cached publicly unless the CDN is configured to vary appropriately. These details are easy to get wrong, and a caching mistake can turn a performance optimization into a data leak.

## 7.13 How to explain security and architecture in an interview

A concise answer might be:

> "Firewalls enforce network-level policy, while authentication and authorization protect application resources. A forward proxy represents clients; a reverse proxy represents servers and often handles TLS termination, routing, and caching. Load balancers distribute traffic across healthy backends and can operate at layer 4 or layer 7. The same-origin policy is a browser security boundary, and CORS is a controlled relaxation of it, not a replacement for server-side authorization. Sessions and JWT-based tokens are different ways to carry identity; sessions are easy to revoke but require server-side state, while JWTs are portable but harder to revoke and can become stale. WebSockets provide full-duplex communication, while SSE provides simpler one-way streaming."

If the interviewer asks why JWT is not always better than sessions, explain revocation, token size, key management, and the fact that statelessness is not free. If they ask whether CORS prevents attacks, clarify that it governs browser-side reads and does not replace authentication or authorization.

## 7.14 Common misconceptions

**"CORS is a server-side security mechanism."** CORS is enforced by the browser and controls cross-origin reads. A non-browser client can ignore it, and it does not prevent an authorized request from being processed.

**"JWTs are encrypted."** A standard JWT is signed and encoded, not encrypted. The payload is readable by anyone who has the token unless an additional encryption layer is used.

**"HTTPS protects everything."** HTTPS protects data in transit; it does not protect data at rest, prevent application vulnerabilities, or hide all metadata from network observers.

**"A load balancer makes a system highly available."** Availability depends on the health of the backends and their shared dependencies. A load balancer can route around a failed instance, but it cannot fix a failing database or a systematic application bug.

**"WebSockets are always better than polling."** WebSockets add persistent connection state and operational complexity. For low-frequency updates, polling or SSE may be simpler and sufficient.

**"Rate limiting is the same as authentication."** Rate limiting controls volume; authentication establishes identity. Both are useful, but they address different threats.

## 7.15 Key takeaways

- Firewalls and segmentation enforce network boundaries; application security depends on secure code, identity, and authorization.
- Forward proxies act for clients; reverse proxies act for servers and often handle TLS, routing, caching, and compression.
- Load balancers distribute traffic across healthy backends; their effectiveness depends on the independence and health of those backends.
- The same-origin policy is a browser security boundary; CORS relaxes it for cross-origin reads but does not replace server-side authorization.
- Authentication establishes identity; authorization determines permitted actions.
- Session-based authentication offers straightforward revocation but requires server-side state; JWTs offer portable, stateless verification but complicate revocation and freshness.
- Rate limiting protects availability and controls abuse; it is not authentication.
- WebSockets provide full-duplex communication; SSE provides simpler one-way streaming; REST remains appropriate for request-response operations.

## Chapter 7 question bank

### Basic

**1. What is a firewall?**

A firewall enforces rules about which network traffic is allowed or denied. A packet-filtering firewall examines addresses, ports, and protocols; a stateful firewall tracks active connections; a web application firewall inspects HTTP traffic for attack patterns. A firewall is one layer of a security strategy, not a complete application security solution.

**Follow-up:** Can a firewall stop SQL injection?**

**Follow-up answer:** A web application firewall may detect and block some injection attempts, but it should not be the primary defense. The application should use parameterized queries and validate input. A firewall signature can be bypassed or produce false positives; secure coding is the reliable control.

**2. What is a forward proxy?**

A forward proxy acts on behalf of a client. The client sends requests to the proxy, and the proxy forwards them to destination servers. From the destination's perspective, the request appears to come from the proxy. Forward proxies are used for content filtering, caching, corporate access control, and sometimes privacy.

**Follow-up:** Does a forward proxy improve privacy?**

**Follow-up answer:** It can hide the client's address from the destination, but the proxy itself sees the traffic. Privacy depends on the proxy's policies and trustworthiness. A forward proxy is not the same as an anonymizing network.

**3. What is a reverse proxy?**

A reverse proxy acts on behalf of a server. Clients connect to the proxy as if it were the origin, and the proxy forwards requests to one or more backend servers. It can terminate TLS, route by path or host, cache static content, compress responses, and hide internal topology.

**Follow-up:** Is a reverse proxy the same as a load balancer?**

**Follow-up answer:** They overlap but are not identical. A reverse proxy focuses on server-side request handling; a load balancer distributes traffic across backends. Many products provide both functions, and the terms are often used interchangeably in casual conversation.

**4. What is a load balancer?**

A load balancer distributes incoming requests across multiple backend instances to improve capacity, availability, and sometimes latency. It can operate at layer 4, forwarding TCP or UDP connections, or at layer 7, understanding HTTP and routing by path, host, or header. Health checks remove unhealthy instances from rotation.

**Follow-up:** Can a load balancer fix a slow database?**

**Follow-up answer:** No. If every backend shares a slow database, distributing requests across more backends may increase database contention. The load balancer can improve availability and distribute application work, but it cannot remove a bottleneck in a shared dependency.

**5. What is a VPN?**

A VPN creates an encrypted tunnel between a client or network and a remote endpoint, allowing traffic to traverse an untrusted network more privately. A remote-access VPN connects an individual user to a private network; a site-to-site VPN connects two networks. A VPN protects the transport path but does not make the destination trustworthy or provide anonymity by itself.

**Follow-up:** Is a VPN the same as TLS?**

**Follow-up answer:** No. TLS protects a specific application connection end to end; a VPN protects a broader network path and may carry many protocols. A VPN gateway can decrypt traffic after termination, whereas TLS is designed to protect the application payload between its endpoints.

**6. What is the same-origin policy?**

The same-origin policy is a browser security boundary. Two URLs share an origin if they have the same scheme, host, and port. JavaScript from one origin generally cannot read responses from another origin without permission. The policy prevents a malicious page from reading data from an unrelated site using the user's cookies.

**Follow-up:** Does the same-origin policy prevent requests from being sent?**

**Follow-up answer:** Not always. For simple requests, the browser may send the request and then block the calling JavaScript from reading the response. For other requests, a preflight check occurs first. The policy is primarily about access to responses, not about preventing every byte from leaving the browser.

**7. What is CORS?**

CORS, Cross-Origin Resource Sharing, is a mechanism that lets a server opt in to cross-origin reads. The server sends headers such as `Access-Control-Allow-Origin`; for certain requests, the browser sends a preflight `OPTIONS` request to check methods and headers. CORS is enforced by the browser and does not replace server-side authorization.

**Follow-up:** Is CORS a security feature that protects the server?**

**Follow-up answer:** It protects the browser's same-origin boundary; it does not protect the server from non-browser clients. A request can reach the server even if CORS blocks the response. Server-side access control must still be enforced independently.

**8. What is authentication?**

Authentication establishes the identity of a principal — a user, service, or device. It may use a password, multi-factor authentication, a certificate, a token, or a federated identity protocol. Authentication answers "who are you?"; it does not by itself determine what the principal is allowed to do.

**Follow-up:** Is logging in the same as being authorized?**

**Follow-up answer:** No. A user can authenticate successfully and still lack permission for a particular resource or action. Authorization is a separate decision that should be enforced server-side for every sensitive operation.

**9. What is authorization?**

Authorization determines whether an authenticated principal may perform a specific action on a specific resource. It can be implemented with role-based access control, attribute-based policies, ownership checks, or row-level security. Authorization should be enforced at the data-access layer, not merely by hiding UI elements.

**Follow-up:** Why is hiding a button not authorization?**

**Follow-up answer:** A user can craft requests directly, bypassing the UI. If the server does not check permissions, hiding a button only makes the interface cleaner; it does not prevent unauthorized access. The server must reject the request.

**10. What is a session?**

A session is a server-side record of an authenticated interaction, often identified by a session ID stored in a cookie. The server can associate the session with a user, permissions, and temporary state. Sessions can be revoked by deleting or expiring the server-side record.

**Follow-up:** Is a session the same as a cookie?**

**Follow-up answer:** No. A cookie is a client-side storage mechanism; a session is server-side state. The cookie carries the session identifier, but the session data lives on the server (or in a shared store). A cookie could carry other data, and a session could be identified by other means.

### Intermediate

**11. How does a session-based application scale horizontally?**

Multiple application instances need access to the same session data. Options include a shared session store such as Redis or a database, sticky sessions at the load balancer, or stateless tokens. A shared store allows any instance to validate a request but adds a network dependency; sticky sessions simplify locality but reduce flexibility and can cause uneven load.

**Follow-up:** What are the risks of sticky sessions?**

**Follow-up answer:** A failed instance can lose its sessions, and traffic distribution may become uneven. Sticky sessions also complicate deployments and autoscaling. They are a pragmatic option for stateful applications, not a general scaling strategy.

**12. What is a JWT?**

A JWT is a compact token format with three parts: a header, a payload, and a signature. The header describes the signing algorithm; the payload contains claims such as issuer, subject, audience, expiration, and custom data; the signature lets a verifier check integrity and authenticity. A JWT is encoded, not encrypted by default, so its claims are readable by anyone who has the token.

**Follow-up:** Does a JWT prove that a user is logged in?**

**Follow-up answer:** It proves that the token was issued by a trusted party and has not been modified, assuming the signature is verified correctly. It does not by itself prove that the user is still active, has not logged out, or should be authorized for a particular action. Those are application-level decisions.

**13. Why is JWT revocation difficult?**

A stateless JWT is verified locally; the server does not consult a central session store on every request. Once issued, the token remains valid until it expires unless the verifier checks additional state. To revoke it immediately, the application needs a revocation list, a token version check, a short expiry, or a signing-key rotation. Each adds complexity.

**Follow-up:** How do short-lived tokens help?**

**Follow-up answer:** They limit the window in which a stolen token can be used. A short-lived access token can be paired with a refresh token that is stored server-side and revoked on logout. The access token still cannot be revoked before expiry, but the exposure window is smaller.

**14. What is a WebSocket?**

A WebSocket is a persistent, full-duplex communication channel between a client and a server. It typically begins as an HTTP request with an `Upgrade: websocket` header; if accepted, the connection switches to the WebSocket protocol. Both sides can send messages independently over the open connection, which avoids the request-response overhead of repeated HTTP calls.

**Follow-up:** Is a WebSocket just a long-lived HTTP request?**

**Follow-up answer:** No. After the upgrade, the connection uses the WebSocket framing protocol, not repeated HTTP request-response exchanges. It has its own message framing, close semantics, and control frames. The initial handshake is HTTP, but the data channel is a different protocol.

**15. What is Server-Sent Events?**

Server-Sent Events is an HTTP-based mechanism for one-way server-to-client streaming. The client opens an HTTP request, and the server keeps the response open, sending events formatted as `text/event-stream`. SSE has automatic reconnection and simple text semantics. It is useful when the server pushes updates but the client does not need a full-duplex channel.

**Follow-up:** How is SSE different from WebSockets?**

**Follow-up answer:** SSE is one-way and text-oriented, runs over HTTP, and has simpler reconnection behavior. WebSockets are full-duplex and support binary frames, but they require more connection-management complexity. The right choice depends on whether the client needs to send frequent messages on the same channel.

### Advanced

**16. How would you design a rate-limiting system for a multi-instance API?**

A local counter in each instance would produce inconsistent limits because requests are distributed across instances. A shared store such as Redis can maintain counters or token buckets, but the store becomes a dependency and must handle atomicity. Alternatively, a gateway or service mesh can enforce limits centrally. The design must define the limit's scope — per IP, per user, per API key, or per tenant — and handle bursts, retries, and `429` responses.

**Follow-up:** Why is a distributed rate limiter not free?**

**Follow-up answer:** It adds a network round trip or shared-state contention to every request, and it introduces a new failure mode. If the shared store is unavailable, the system must decide whether to fail open or fail closed. Rate limiting is a trade-off between abuse protection and availability.

**17. How would you handle a security incident involving a leaked JWT?**

First, determine what the token grants and how long it remains valid. Revoke the associated refresh token or session if possible; invalidate tokens through a revocation list or token-version check; rotate signing keys if the signing secret may be compromised. Review logs for unauthorized actions. In the longer term, shorten token lifetimes, reduce token scope, and improve secret management. A leaked JWT cannot be un-leaked; the response is about limiting its use.

**Follow-up:** Why is key rotation sometimes necessary?**

**Follow-up answer:** If the signing key is compromised, an attacker could forge tokens that the verifier would accept. Rotating to a new key invalidates tokens signed with the old key, though clients may need to reauthenticate. Key rotation is a containment measure, not a substitute for preventing key exposure.

**18. How would you reason about a CORS misconfiguration that exposes data?**

First, distinguish a browser-side read restriction from server-side authorization. A permissive `Access-Control-Allow-Origin` can let a malicious page read responses that should have been restricted, especially if credentials or cookies are included. The fix is to allow only trusted origins, avoid reflecting arbitrary origins, and avoid combining wildcard origins with credentials. The server must still enforce authorization on every request; CORS is not a substitute.

**Follow-up:** Can a CORS misconfiguration expose data to a non-browser client?**

**Follow-up answer:** A non-browser client can ignore CORS, but it still needs valid credentials and authorization. The CORS issue is specifically about browser-based cross-origin reads. The underlying authorization model must be correct regardless of who sends the request.

**19. How would you design a WebSocket-based system for many concurrent clients?**

You need enough file descriptors and memory for long-lived connections, load balancers that support connection draining, and a way to route messages across instances. A shared pub/sub layer can fan out events to clients connected to other servers. The application needs reconnection logic, heartbeats, backpressure, and a policy for missed messages. Capacity planning is different from request-response traffic because connections are held open for long periods.

**Follow-up:** Why can a WebSocket connection be harder to scale than an HTTP request?**

**Follow-up answer:** A request completes and releases resources; a WebSocket remains open and consumes state. Autoscaling must account for connection lifetime, and deployment must drain connections gracefully. Stateful connections also complicate failover because a client's connection is tied to a particular server unless the system provides shared state.

**20. How would you secure a public API without breaking legitimate clients?**

Start with authentication and authorization on every endpoint, then add transport security, input validation, rate limiting, and monitoring. Use standard protocols and clear error responses rather than custom schemes. Avoid exposing internal details in errors. If the API must support third-party clients, provide scoped credentials and documentation; if it supports browsers, handle CORS and CSRF deliberately. Security should be layered so that a single misconfiguration does not expose everything.

**21. Why can a reverse proxy's TLS termination change the security model?**

When the reverse proxy terminates TLS, the client's encrypted connection ends at the proxy, and the proxy-to-backend connection may be plain HTTP or a new TLS connection. The proxy can inspect and modify traffic, and the backend may see plaintext. This centralizes certificate management and can improve performance, but it also moves the trust boundary. If the internal network is not trusted, the proxy-to-backend leg should be encrypted too.

**Follow-up:** Does TLS termination at the proxy weaken end-to-end encryption?**

**Follow-up answer:** It depends what "end-to-end" means. The client-to-proxy leg is encrypted; the proxy has the plaintext. If the security requirement is that only the origin server can read the data, termination at the proxy does not meet it. If the proxy is part of the trusted origin infrastructure, it may be acceptable.

**22. Why can a load balancer's health checks cause false positives?**

A health check may test a shallow endpoint that returns success even when a critical dependency is unavailable. It may also use a timeout shorter than a legitimate slow response, marking a healthy instance unhealthy. Conversely, a check that performs heavy work can add load and create a self-inflicted outage. Health checks should reflect readiness without becoming a bottleneck.

**Follow-up:** How would you design a better readiness check?**

**Follow-up answer:** Check the dependencies and startup conditions that matter, keep the check lightweight, and use separate liveness and readiness semantics. A liveness check should determine whether the process needs restarting; a readiness check should determine whether it can receive traffic. Neither should perform user-facing side effects.

**23. Why can a JWT be accepted after logout?**

A stateless JWT remains cryptographically valid until it expires; logout does not automatically invalidate it unless the server maintains revocation state. The client may delete its copy, but a stolen token can still be presented. Immediate logout requires a revocation mechanism, a short token lifetime, or a session identifier that the server checks. The token format alone does not provide logout semantics.

**Follow-up:** Is a short expiry sufficient for logout?**

**Follow-up answer:** It bounds the exposure window but does not revoke the token immediately. For high-risk sessions, the application may need a server-side session or revocation list. The choice depends on how quickly access must be terminated.

**24. Why can a same-origin policy be bypassed by a proxy or extension?**

The same-origin policy is enforced by the browser's JavaScript environment. A proxy, browser extension, or local agent may terminate or rewrite requests outside the browser's normal origin checks. This is why network-level security and server-side authorization remain necessary; the browser policy is not a substitute for access control.

**Follow-up:** Does CORS make the server trust the browser?**

**Follow-up answer:** CORS tells the browser what it may expose; it does not authenticate the caller. A server should not treat a CORS header as proof of identity or permission. Authorization must be enforced independently.

**25. How would you explain the difference between a network security control and an application security control?**

A network control — firewall, segmentation, TLS, load balancer — governs connectivity and transport. An application control — authentication, authorization, input validation, output encoding — governs what the application allows a principal to do. Both are necessary. A perfectly segmented network does not prevent an authenticated user from accessing another user's data; a secure application does not prevent a compromised network path from exposing traffic if TLS is absent.
