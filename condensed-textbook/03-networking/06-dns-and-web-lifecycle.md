# Chapter 6 — DNS and the Request Lifecycle

A page load is a chain of resolutions and connections. Knowing which stage a delay belongs to is the difference between a targeted fix and a guess.

## The mechanism

**DNS** maps names to addresses through a delegated hierarchy. A **recursive resolver** accepts the client's query and either answers from cache or walks the hierarchy: root referral, top-level domain referral, authoritative answer. Each record carries a **TTL** telling resolvers how long they may cache it.

Common record types: `A` (IPv4 address), `AAAA` (IPv6), `CNAME` (alias to another name), `MX` (mail routing), `TXT` (arbitrary data, including verification and policy records), and `NS` (delegation). A `CNAME` requires an extra lookup and generally cannot coexist with other records at the same name, which is why apex domains often use provider-specific alias records instead.

**Caching** happens at several levels — browser, operating system, resolver, and application. It is the reason a DNS change can take minutes or hours to propagate: old answers remain valid until their TTLs expire. Lowering the TTL before a migration shortens that window; it does not invalidate entries already cached.

## The full lifecycle

For a first visit to a page, the browser typically performs, in order:

1. **DNS resolution** of the hostname (skipped if cached).
2. **TCP connection** to the resolved address and port (skipped if an existing connection is reusable).
3. **TLS handshake** for HTTPS, including certificate validation.
4. **HTTP request** transmission.
5. **Server processing** — application logic, queries, rendering.
6. **Response transfer** and parsing.
7. **Subresource fetches** — CSS, scripts, images, fonts — each with its own priority and connection behavior.

Only steps 1–4 are network-layer concerns; step 5 is application behavior. A slow page can therefore have a fast connection and a slow server, which is why timing breakdowns — not single stopwatch numbers — are the useful diagnostic.

## Where it breaks

DNS is frequently blamed for slowness that originates elsewhere. A negative cache can delay the appearance of a newly created record. A CNAME chain adds lookups. And DNS-based failover is coarse: cached answers outlive the failure, so clients may keep hitting a dead address until TTLs expire.

## Interview answer

"DNS is a hierarchical, delegated naming system. A recursive resolver answers from cache or walks from the root through top-level domains to the authoritative server, caching each record for its TTL. The browser then opens a TCP connection, performs a TLS handshake for HTTPS, sends the request, and waits for the server — and only after that does it fetch subresources. Because the stages are distinct, a slow page load can come from a slow resolver, a slow handshake, a slow server, or a heavy subresource graph; measuring each stage separately is the only reliable way to attribute the delay."

## Traps

- **"DNS maps names to servers."** It maps names to addresses; load balancing and health checks are separate mechanisms layered on top.
- **"A short TTL is always better."** It increases query volume and reduces cache efficiency.
- **"A 500 response means DNS failed."** DNS resolves before any HTTP status exists.

## Key terms

- **Recursive vs. authoritative** — resolver answers on behalf of clients; authoritative server owns a zone.
- **TTL** — cache lifetime in seconds.
- **NXDOMAIN** — negative answer; resolvers cache it too.
- **TTL expiry** — the point at which a cached answer must be re-fetched.

## Questions

**1. Why can a DNS change take hours to appear?** — Intermediate caches hold the old record until its TTL expires; lowering TTL beforehand shortens future propagation but cannot invalidate existing entries.

*Follow-up:* What would you do for a planned migration? — Lower the TTL well in advance, deploy, wait out the old TTL, then switch and restore a normal value.

**2. What is the difference between a recursive and an iterative query?** — Recursive means the resolver takes responsibility for the final answer; iterative means each server returns the best referral it has.

*Follow-up:* Which does a browser send? — A recursive query to its configured resolver, which performs iterative lookups internally.

**3. Why does a CNAME add latency?** — It requires resolving the target name separately, adding at least one more lookup.

*Follow-up:* When is that acceptable? — When the alias simplifies management and the extra lookup is cached.

**4. Why can a `PTR` record be missing without breaking the site?** — Reverse lookups are optional for normal forward connectivity; they matter for logging and some security checks only.