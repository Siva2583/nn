# Chapter 8 — Network Scenario Questions

Network scenarios are often diagnostic: the interviewer describes a symptom and asks you to form a hypothesis, identify what to measure, and explain the mechanism. The best answers distinguish layers and avoid blaming "the network" before narrowing the bottleneck. A useful pattern is: **observe → localize → explain → verify → mitigate.**

---

## Scenario 1 — A user types a URL and sees a blank page

**Question:** A user enters `https://app.example.com` and the page eventually loads, but the first visit takes several seconds while later visits are fast. What stages could account for the difference?

**Answer:** The first visit may require DNS resolution, a new TCP connection, and a TLS handshake. Later visits may reuse a cached DNS answer, a keep-alive TCP connection, a TLS session ticket, or the HTTP cache. The application response and rendering time may also be cached by a service worker or browser cache. A slow first visit is not necessarily a slow server; it can be the cost of establishing a secure connection and resolving a name.

**Follow-up:** How would you determine which stage is slow?**

**Follow-up answer:** Browser developer tools break timing into DNS, connection, TLS, request, and response phases. A slow DNS phase points to name resolution; a slow connection phase points to TCP; a slow TLS phase points to certificate or key exchange; a long request phase with a fast connection points to server processing.

---

## Scenario 2 — An HTTPS request fails with a certificate error

**Question:** A browser refuses to connect to `https://internal.example.com` because the certificate is not trusted. The server is reachable on port 443. What are likely causes?

**Answer:** The certificate may be self-signed, issued by an internal CA that is not in the client's trust store, expired, or issued for a different hostname. The client validates the certificate chain and the name in the certificate's subject alternative names. A missing intermediate certificate can also cause validation to fail even if the root is trusted. In a controlled environment, installing the internal CA on the client can fix the trust issue; in production, a publicly trusted certificate or a properly managed internal PKI is preferable.

**Follow-up:** Does a valid certificate prove that the server is honest?**

**Follow-up answer:** It proves that the server possesses the private key corresponding to the public key in a certificate issued for that name by a trusted authority. It does not prove that the application is free of vulnerabilities or that the server's behavior is trustworthy.

---

## Scenario 3 — An API request times out

**Question:** A client calls `POST /payments` and receives a timeout after 30 seconds. The server logs show the request completed successfully. How can both be true?

**Answer:** The server may have committed the payment and sent a response that the client never received, or the client's timeout may be shorter than the server's processing time. A timeout does not tell you whether the operation failed; it only tells you that the client did not receive a response within the deadline. The client must reconcile the payment status using an idempotency key or a status query rather than assuming the request did not happen.

**Follow-up:** Why is retrying immediately dangerous?**

**Follow-up answer:** If the original request was processed, an immediate retry can create a second payment. A retry is only safe when the operation is idempotent or when the server recognizes the same idempotency key. Even then, the retry should respect backoff and the provider's rate limits.

---

## Scenario 4 — A server receives thousands of simultaneous requests

**Question:** A popular endpoint receives a sudden spike of thousands of requests. The server's CPU is not saturated, but latency rises sharply. What might be happening?

**Answer:** The bottleneck may be a bounded resource: worker threads, database connections, an external API quota, file descriptors, or the event loop. Requests queue behind that resource even if CPU cores are idle. If the server is thread-per-request, many threads may be blocked on I/O; if it is event-driven, a single slow operation may block the event loop. Load shedding, rate limiting, queue prioritization, and scaling the downstream resource may all be necessary.

**Follow-up:** Why can adding more threads make the situation worse?**

**Follow-up answer:** More threads can increase contention for shared data, consume memory for stacks, cause more context switches, and overwhelm a downstream service that cannot handle the concurrency. If the database connection pool is the limit, more application threads simply wait longer.

---

## Scenario 5 — DNS resolution fails intermittently

**Question:** Some users can reach an application while others receive "server not found" errors. The application servers are healthy. What DNS-related explanations are plausible?

**Answer:** A resolver may have a stale or incorrect cached record, a DNS provider may have an outage or misconfiguration, or the user's network may block the configured resolver. A recent DNS change may not have propagated because caches still hold the old record with a long TTL. Split-horizon DNS can also return different answers for internal versus external clients. The failure may be intermittent if some resolvers have updated caches and others have not.

**Follow-up:** How would you diagnose it?**

**Follow-up answer:** Query the authoritative servers directly, compare results from multiple resolvers, inspect the record's TTL, and check whether the failing clients use different DNS providers or networks. A `dig` query against the authoritative server can distinguish an origin problem from a resolver cache problem.

---

## Scenario 6 — A browser blocks a cross-origin API call

**Question:** JavaScript on `https://app.example.com` calls `https://api.example.com`, and the browser reports a CORS error. The API returns `200` when called with `curl`. Why does the browser block it?

**Answer:** The API is not sending the headers the browser requires for cross-origin reads. The browser's same-origin policy treats the two hosts as different origins, so it blocks JavaScript from reading the response unless the server opts in with `Access-Control-Allow-Origin` or an appropriate wildcard. `curl` is not a browser and does not enforce CORS. The request may still have reached the server; CORS controls whether the browser exposes the response to the calling page.

**Follow-up:** Does adding `Access-Control-Allow-Origin: *` fix every CORS problem?**

**Follow-up answer:** No. Wildcard origins cannot be combined with credentialed requests that require specific origins, and some requests require a preflight response with the correct allowed methods and headers. The fix must match the browser's actual request and the server's authorization model.

---

## Scenario 7 — A WebSocket connection keeps dropping

**Question:** A chat application uses WebSockets, but users report that connections drop after a few minutes and messages are delayed. What could cause this?

**Answer:** Load balancers or proxies may have idle timeouts that close long-lived connections; network address changes or packet loss can break the TCP connection; the server may be restarting or scaling; or the client may not be handling reconnection and missed messages. A WebSocket is not immune to network failures; it relies on TCP and an open connection. The application needs reconnection logic, message acknowledgements or sequence numbers, and a strategy for resuming state.

**Follow-up:** Why might HTTP polling be more reliable in this situation?**

**Follow-up answer:** Polling uses short-lived requests that are easier to retry and can tolerate connection churn. It is not necessarily more reliable at the application level, but it avoids the complexity of maintaining long-lived state. The trade-off is latency and request overhead.

---

## Scenario 8 — A load balancer routes traffic to a failing backend

**Question:** One backend instance is unhealthy, but the load balancer continues to send it requests. What are possible reasons?

**Answer:** The health check may be too shallow, checking only a TCP port while the application is hung. The check may be misconfigured, pointing to a path that always returns success. The load balancer may not remove an instance immediately, or the failure may be intermittent. A slow response rather than a connection failure may not trigger a health check. The fix is a meaningful health endpoint, appropriate thresholds, and connection draining during deployments.

**Follow-up:** Why is a health check that returns `200` from a static page insufficient?**

**Follow-up answer:** It proves only that the web server process can respond, not that the application can reach the database or complete a request. A health check should test the dependencies and code paths that matter, while avoiding side effects and excessive load.

---

## Scenario 9 — A JWT cannot be revoked immediately

**Question:** A user logs out or a session is compromised, but the application uses stateless JWTs and cannot invalidate the token before it expires. What are the options?

**Answer:** Shorten the token lifetime and require a refresh token that can be revoked; maintain a revocation list or token version check; use a session store for sensitive operations; or issue a new signing key. Each option trades statelessness for control. A common compromise is short-lived access tokens plus server-side refresh-token management, with revocation at the refresh layer. For high-risk actions, the application can require reauthentication or a fresh token.

**Follow-up:** Why is "JWT is stateless" not automatically a security advantage?**

**Follow-up answer:** Stateless verification reduces lookup overhead, but it also means the server has less control over token lifetime and revocation. Security depends on the threat model; a stateless token that cannot be revoked may be worse than a session that can be invalidated immediately.

---

## Scenario 10 — A client exceeds a rate limit

**Question:** A partner's integration suddenly receives `429 Too Many Requests` responses. The partner says its traffic has not changed. What could explain the increase?

**Answer:** A retry loop may be amplifying requests after a timeout; a client may be sending parallel requests instead of respecting the limit; the limit may be shared across multiple environments or tenants; or the partner may have deployed a new version that calls an endpoint more frequently. The server's rate-limit counters should be correlated with request logs to identify the source. A `Retry-After` header and a clear error response help clients back off correctly.

**Follow-up:** Why is a fixed-window rate limiter sometimes surprising?**

**Follow-up answer:** A fixed window allows a burst at the end of one window and another burst at the start of the next, effectively doubling the instantaneous rate around the boundary. A sliding-window or token-bucket limiter produces a smoother rate.

---

## Scenario 11 — A reverse proxy improves latency but changes behavior

**Question:** After placing Nginx in front of the application, responses become faster, but some clients receive cached content that looks stale. What is happening?

**Answer:** The reverse proxy is caching responses according to headers or its own configuration. A response that should have been personalized or should not be cached may have been served from the proxy cache. The fix is to mark sensitive or dynamic responses with appropriate `Cache-Control` headers, configure cache keys to vary by the right dimensions, or bypass caching for those paths.

**Follow-up:** Is a reverse proxy always a performance improvement?**

**Follow-up answer:** No. It adds a network hop and can introduce latency if misconfigured. Its benefits come from caching, TLS termination, compression, connection pooling, or routing; those benefits must be measured against the added complexity.

---

## Scenario 12 — HTTP/2 does not eliminate slow pages

**Question:** A service migrates to HTTP/2, but users still experience slow page loads. Why?

**Answer:** HTTP/2 multiplexes streams over one TCP connection, but a lost TCP segment can still block delivery of all subsequent bytes in that connection. A single slow server-side query can also delay the response for its stream. Header compression and multiplexing do not reduce the amount of work the server must do, and they do not fix large images or render-blocking scripts. The bottleneck may be application processing, database latency, or payload size.

**Follow-up:** What would HTTP/3 change?**

**Follow-up answer:** HTTP/3 over QUIC provides independent streams and avoids the shared TCP byte-stream head-of-line blocking that affects HTTP/2. It does not eliminate server-side latency or bandwidth limits, and it depends on the network path supporting QUIC.

---

## Scenario 13 — A session cookie is stolen

**Question:** A user's session cookie is exposed through a logging mistake. The application uses server-side sessions. How can the incident be contained?

**Answer:** Invalidate the session server-side immediately, rotate any credentials associated with the account, and review activity for unauthorized actions. Because the session is stored server-side, deleting or expiring the session record ends its validity even if the attacker still has the cookie. If the application used stateless tokens with no revocation mechanism, containment would be harder; the operator might need short expiry, a revocation list, or a signing-key rotation.

**Follow-up:** Why is `HttpOnly` useful in this scenario?**

**Follow-up answer:** `HttpOnly` prevents JavaScript from reading the cookie, reducing the impact of cross-site scripting. It does not protect against a server-side logging leak or a network attacker who can observe unencrypted traffic; `Secure` and TLS address different parts of the threat model.

---

## Scenario 14 — A CDN serves stale content

**Question:** After deploying a new version of an application, some users still see the old version for hours. The origin servers are updated. What is a likely cause?

**Answer:** The CDN or a downstream browser cache is serving a cached response. The cache key may not include the new version identifier, the `Cache-Control` headers may allow a long lifetime, or the CDN's invalidation has not completed. A versioned asset URL or an appropriate cache-busting strategy avoids the problem for static assets; dynamic HTML may need careful cache headers and invalidation.

**Follow-up:** Is a CDN cache invalidation guaranteed to be immediate?**

**Follow-up answer:** No. Invalidation can be asynchronous, and different edge locations may update at different times. The application should design for eventual cache refresh where possible and use versioned URLs for immutable assets.

---

## Scenario 15 — A packet-loss spike affects a TCP download

**Question:** A file download slows dramatically when the network has a small packet-loss rate. Why does a tiny loss rate have such a large effect?

**Answer:** TCP treats loss as a signal to reduce its congestion window and retransmit the missing data. Even a small loss rate can cause repeated window reductions and retransmissions, reducing throughput. The sender may also wait for acknowledgements and retransmission timeouts. On a high-bandwidth, high-latency link, the interaction between loss, window size, and round-trip time can be especially costly.

**Follow-up:** Would UDP avoid the problem?**

**Follow-up answer:** UDP would not automatically avoid it. A UDP-based protocol would need its own reliability and congestion-control mechanisms; if it uses a loss-based algorithm, it may react similarly. If it does not retransmit, it may lose data rather than slow down. The effect depends on the protocol's design.
