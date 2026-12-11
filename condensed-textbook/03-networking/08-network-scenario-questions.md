# Chapter 8 — Network Scenario Review

Ten incidents, each with the symptom, the mechanism, the evidence to collect, and the resolution.

## 1. The first page load is slow, later loads are fast

**Symptom:** navigation to a site is slow once, then quick.

**Mechanism:** cold DNS resolution, a new TCP connection, a full TLS handshake, and uncached assets — all paid once.

**Evidence:** timing breakdown; compare first and second visits; check cache headers.

**Resolution:** acceptable for first visits; improve by reducing round trips (preconnect, early hints), shortening the certificate chain, or serving assets from a CDN.

## 2. An HTTPS request fails with a certificate error

**Symptom:** the browser refuses the connection; `curl` may succeed if it skips verification.

**Mechanism:** expired certificate, hostname mismatch, incomplete intermediate chain, or an untrusted root.

**Evidence:** the certificate's subject/SAN, validity dates, issuer chain, and system clock.

**Resolution:** install the full chain, fix the hostname, and renew before expiry; never bypass validation in production.

## 3. The client times out while the server reports success

**Symptom:** the request was committed, but the caller saw no response.

**Mechanism:** the response was lost or the client's timeout was shorter than the server's processing time.

**Evidence:** server logs with a completed transaction; absence of retries.

**Resolution:** idempotent endpoints with client retries; align timeouts so clients wait longer than the server's p99.

## 4. Traffic spikes while CPU stays idle

**Symptom:** latency rises sharply; CPU utilization is low.

**Mechanism:** the bottleneck is downstream — a database, a lock, or a thread pool — not the network stack.

**Evidence:** thread states, connection-pool metrics, database latency.

**Resolution:** identify the queue; add backpressure or scale the constrained resource.

## 5. DNS failures are intermittent

**Symptom:** some requests fail while others succeed; errors mention resolution.

**Mechanism:** resolver timeouts, an authoritative server that is slow or unreachable, or cached negative answers.

**Evidence:** resolver logs; repeated queries for the same name; TTLs.

**Resolution:** add redundant resolvers, fix the authoritative zone, and shorten negative-cache lifetimes where appropriate.

## 6. A browser blocks a cross-origin request while `curl` succeeds

**Symptom:** the API works from a terminal but fails in the app.

**Mechanism:** the browser enforces CORS; `curl` does not.

**Evidence:** response headers; the request's method and custom headers, which trigger preflight.

**Resolution:** return the correct `Access-Control-Allow-*` headers from the API, including for `OPTIONS`; do not weaken the check in the client.

## 7. WebSocket connections drop intermittently

**Symptom:** connections close after minutes of idleness or during deploys.

**Mechanism:** idle timeouts on proxies or load balancers; server restarts without draining.

**Evidence:** connection duration distribution; proxy timeout settings; deploy logs.

**Resolution:** send heartbeats, configure idle-timeout handling, and drain connections during deployment.

## 8. A healthy backend still receives traffic

**Symptom:** requests fail on one instance; its health check passes.

**Mechanism:** the check tests a shallow endpoint that does not reflect dependency readiness.

**Evidence:** per-instance error rates; health-check definition.

**Resolution:** separate liveness from readiness and make the readiness probe test what the instance actually needs.

## 9. Logout does not invalidate access

**Symptom:** requests succeed after the user logs out.

**Mechanism:** stateless tokens remain valid until expiry; logout only deletes the client copy.

**Evidence:** token expiry; absence of a revocation check.

**Resolution:** short-lived access tokens plus refresh-token revocation, or a server-side session that is deleted at logout.

## 10. A CDN serves stale content after a deploy

**Symptom:** users see old assets after deployment.

**Mechanism:** cached objects keyed by URL remain until TTL expiry; the URL did not change.

**Evidence:** cache headers; object hashes at edge and origin.

**Resolution:** versioned asset URLs, shorter TTLs for HTML, and explicit invalidation on deploy.

## Closing note

Network incidents are usually attribution problems: the visible symptom (a timeout, a blocked request) is several stages removed from the cause. The useful habit is to name the stage — resolution, connection, TLS, request, response, rendering — before changing anything.