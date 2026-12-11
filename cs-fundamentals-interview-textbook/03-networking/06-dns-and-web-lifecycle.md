# Chapter 6 — DNS and the Web Request Lifecycle

## 6.1 What DNS is

**DNS (Domain Name System)** is a distributed, hierarchical naming system. It translates human-readable names such as `www.example.com` into the IP addresses needed to reach a server, and it stores other information such as mail routing, service locations, and verification records. DNS is often described as "the phone book of the internet," but that analogy undersells its distributed design: there is no single phone book, and updates propagate through a hierarchy of authoritative servers and caches.

A DNS name is a sequence of labels separated by dots, read from the most specific label to the root:

```text
www.example.com
|    |       |
|    |       +-- root (implicit)
|    +-- second-level domain (example)
+-- host or subdomain (www)
```

The rightmost label is the top-level domain (`com`), then the domain (`example`), then a subdomain (`www`). DNS names are resolved from the root downward, although a resolver's cache may answer before the root is consulted.

## 6.2 Why DNS is necessary

IP addresses are useful for routing, but they are poor identifiers for people and for stable service endpoints. A user should not have to remember that `example.com` is served by `93.184.216.34`. More importantly, the mapping between names and addresses changes: a service may migrate to a new server, scale across many machines, or use a content delivery network with edge locations around the world. DNS allows the name to remain stable while the underlying addresses change.

DNS also provides a clean separation between **identity** and **location**. A domain name can point to different addresses depending on the client's network, health checks, or geographic region. A load balancer or CDN can return an address near the user. DNS is not a guarantee of availability or correctness; it is a naming and discovery mechanism. A name can resolve to an address that is down, and DNS itself can be misconfigured or attacked.

### DNS is not a database of every service

DNS is not a general-purpose query engine for application data. It is a specialized distributed database optimized for name resolution and small records. Storing product catalogs, user accounts, or transactional data in DNS would be a misuse of the protocol. Its records are small, its query patterns are simple, and its consistency model is eventual because caches are everywhere.

## 6.3 The resolution process

When a browser needs an IP address, it typically asks an operating-system resolver, which may have a local cache. If the resolver does not know the answer, it performs a recursive query through the DNS hierarchy. The client usually sends a **recursive** query to its configured resolver: "Give me the final answer, doing whatever lookups are necessary." The resolver then performs a series of **iterative** queries against the authoritative servers.

A simplified trace for `www.example.com`:

1. The browser asks its stub resolver for `www.example.com`. The stub resolver may check a local cache.
2. The recursive resolver checks its cache. If nothing is cached, it queries a root server.
3. A root server does not know the final address. It returns a referral to the authoritative servers for the `.com` top-level domain.
4. The resolver queries a `.com` TLD server. The TLD server returns a referral to the authoritative servers for `example.com`.
5. The resolver queries an authoritative server for `example.com`. That server returns an `A` record (or `AAAA` record) for `www.example.com`, along with a TTL.
6. The resolver returns the answer to the client and caches it for the TTL.

The key distinction is between **recursive** and **iterative** queries. A recursive resolver accepts responsibility for finding the final answer. An authoritative server typically answers from its own zone data and may return a referral rather than doing the entire lookup itself. The client sees a recursive service; the resolver uses iterative queries internally.

### Zone delegation

The DNS hierarchy is divided into **zones**. A zone is a portion of the namespace administered by a particular organization. The root zone delegates top-level domains; a `.com` server delegates `example.com`; the `example.com` authoritative server delegates subdomains such as `www` or `api` if desired. Delegation is expressed with `NS` records, which identify the authoritative name servers for a zone. This delegation model allows each organization to control its own part of the namespace without maintaining a global database.

### Caching at every level

DNS caching is essential to scalability. A resolver caches answers for the TTL specified by the authoritative server. Browsers and operating systems may also cache results. A longer TTL reduces query load and improves latency but makes changes propagate more slowly. A shorter TTL allows faster failover but increases query volume. Negative caching — remembering that a name does not exist — is also important; without it, repeated lookups for typos or expired domains would hammer authoritative servers.

## 6.4 Common DNS record types

DNS records are stored in zone files and returned in responses. The format is a type, a name, a value, and a TTL. Some important types:

- **`A`** returns an IPv4 address for a name.
- **`AAAA`** returns an IPv6 address.
- **`CNAME`** returns an alias to another name. A `CNAME` cannot coexist with other records for the same name in most implementations, and it can cause additional lookups.
- **`MX`** specifies mail exchangers for a domain, with priority values.
- **`TXT`** stores arbitrary text; it is used for domain verification, SPF/DKIM/DMARC email policies, and other metadata.
- **`NS`** identifies the authoritative name servers for a zone.
- **`SOA`** contains zone metadata, including the primary authoritative server and serial number.
- **`PTR`** provides reverse DNS, mapping an IP address to a name.
- **`SRV`** locates services, often used by protocols such as SIP and XMPP.
- **`CAA`** specifies which certificate authorities are permitted to issue certificates for a domain.

A `CNAME` is a common source of confusion. If `www.example.com` is a `CNAME` to `example.com`, a resolver may need to resolve `example.com` separately. A `CNAME` cannot point to an IP address directly; it points to another name. Apex domains often use `A` or `AAAA` records instead of `CNAME` because of these constraints.

## 6.5 The complete lifecycle of a web request

Putting DNS together with the transport and application layers from earlier chapters, a browser request can be traced from typing a URL to rendering a page. The exact sequence varies with caching, HTTP version, and network conditions, but the canonical path is instructive.

### Step 1 — Parse the URL and check the browser cache

The user enters `https://www.example.com/page` or clicks a link. The browser parses the scheme (`https`), host (`www.example.com`), port (implicit 443), path (`/page`), and query string. Before doing any network work, it checks whether the response is already available in its HTTP cache and whether a service worker can handle the request. A cached response can be served without any DNS lookup or connection. A service worker can intercept the request and implement an offline fallback or a custom caching strategy.

### Step 2 — DNS resolution

If the browser does not have a cached connection or response, it needs the server's IP address. It may consult its local DNS cache, the operating system's resolver cache, or a configured DNS-over-HTTPS endpoint. If the address is not cached, the resolver walks the DNS hierarchy as described above. The result may be an IPv4 address, an IPv6 address, or both. The browser may prefer IPv6 if the network supports it, falling back to IPv4 otherwise.

### Step 3 — Establish a TCP connection

With the IP address, the browser opens a TCP connection to port 443. If a suitable connection is already open — for example, a keep-alive connection to the same origin — the browser may reuse it. Otherwise, the three-way handshake occurs. The browser may also use TCP Fast Open in some environments, but that is not universally deployed.

### Step 4 — TLS handshake

For HTTPS, the browser and server perform a TLS handshake. The browser sends a `ClientHello` with supported protocol versions, cipher suites, and, in TLS 1.3, a key share. The server responds with its selected parameters and certificate. The browser validates the certificate chain and hostname, and both sides derive session keys. TLS 1.3 typically completes in one round trip; session resumption can reduce it further. The browser may also send the HTTP request immediately after the handshake completes, or in 0-RTT mode when resuming a session, subject to the replay caveats discussed earlier.

### Step 5 — Send the HTTP request

The browser sends the HTTP request over the encrypted connection. It includes headers such as `Host`, `Accept`, `User-Agent`, `Accept-Encoding`, and cookies that apply to the site. In HTTP/2 or HTTP/3, the request is mapped onto a stream; in HTTP/1.1, it is a textual message on the connection. The request may include a body, as with a `POST`.

### Step 6 — Server processing

The server's network stack accepts the connection or stream, terminates TLS, and parses the HTTP request. The application routes the request to a controller or handler, queries the database, calls downstream services, and builds a response. This processing time is often the largest variable component for dynamic applications. The server may use caching, connection pooling, and asynchronous I/O internally; from the browser's perspective, it is simply waiting for a response.

### Step 7 — Response and rendering

The server sends the response with status code, headers, and body. The browser decrypts and parses it. If the response is HTML, the browser begins parsing the document, constructing the DOM, and fetching subresources such as CSS, JavaScript, images, and fonts. CSS may block rendering; JavaScript may modify the page or fetch more data. The page becomes interactive after the relevant scripts execute. The final rendering is not a network step, but it is part of the user-perceived lifecycle and can dominate the time after the first byte arrives.

### A timeline view

```text
URL entered
  -> browser cache / service worker check
  -> DNS lookup (if needed)
  -> TCP handshake (if a new connection is needed)
  -> TLS handshake
  -> HTTP request
  -> server processing
  -> HTTP response
  -> parsing and rendering
  -> additional subresource requests
```

Some steps overlap or are skipped. A repeat visit may reuse a connection and cache; an HTTP/2 connection may multiplex many subresource requests; a CDN may serve the response from a nearby edge. The timeline is a mental model, not a mandatory sequence.

## 6.6 Browser caches, conditional requests, and service workers

Browsers cache aggressively, but the rules are nuanced. An HTTP response can be stored in memory or on disk, and its cacheability depends on headers such as `Cache-Control`, `Expires`, and `ETag`. A response marked `no-store` should not be persisted; `no-cache` means it can be stored but must be revalidated before reuse; `max-age` sets a freshness lifetime. Private data should generally not be cached by shared proxies.

When a cached response is stale, the browser may revalidate it with the server. It sends `If-None-Match` with the stored ETag or `If-Modified-Since` with the stored modification time. If the server responds `304 Not Modified`, the browser reuses the cached body. This saves bandwidth while still allowing the server to confirm freshness. A conditional request is not the same as a cache hit; it is a round trip that avoids transferring the full representation.

Service workers are scripts that run in the background and can intercept network requests. They enable offline support, background sync, and sophisticated caching strategies. A service worker can also serve stale content deliberately, which is a product decision with consistency implications. In interviews, service workers are a useful example of how application-level code can shape the network lifecycle beyond the basic HTTP exchange.

## 6.7 CDNs and edge delivery

A **content delivery network (CDN)** places caches or edge servers in many geographic locations. When a user requests a resource, DNS or a routing mechanism directs the request to a nearby edge. If the edge has a cached copy, it serves the response without contacting the origin. If not, the edge fetches the object from the origin, caches it according to its rules, and returns it to the user.

CDNs reduce latency for static assets, absorb traffic spikes, and can provide security functions such as DDoS mitigation and TLS termination. They also introduce consistency questions: a cached object may be stale after the origin changes, and cache invalidation can take time. Dynamic content can be cached selectively, but the application must define what may vary by user, session, or authorization. A CDN is not a magic performance switch; it is a distributed cache with operational and consistency trade-offs.

## 6.8 Where the time goes, and how to diagnose it

A slow page can be slow for many reasons: DNS resolution, TCP handshake, TLS negotiation, server processing, response size, or rendering. A useful diagnostic approach is to measure the stages separately. Browser developer tools show DNS, connection, TLS, request, and response timings. `curl` can show connection and transfer timings. `dig` or `nslookup` can inspect DNS. `traceroute` or `mtr` can show network paths, though ICMP filtering can distort results.

A request that is slow on the first visit but fast on subsequent visits may be benefiting from caching or connection reuse. A request that is slow only on mobile networks may be dominated by latency or packet loss. A request that is slow on the server side may show a short DNS and connection time but a long "waiting" period. The goal is to locate the bottleneck, not to assume that one layer is responsible.

## 6.9 How to explain DNS and the lifecycle in an interview

A concise answer might be:

> "DNS is a hierarchical, cached naming system. A browser usually asks a recursive resolver, which performs iterative queries from the root through the top-level domain to the authoritative server, then caches the answer for its TTL. Once the browser has the IP address, it establishes a TCP connection, performs a TLS handshake for HTTPS, sends the HTTP request, and receives the response. The browser may reuse a connection or cached response, and a CDN can serve the request from an edge. The full lifecycle includes application processing and rendering, not just packet transmission."

If the interviewer asks why DNS is not consulted for every request, explain caching at multiple levels and the cost of querying authoritative servers. If they ask what happens when a domain changes its IP address, explain TTL, negative caching, and the trade-off between fast propagation and query load.

## 6.10 Common misconceptions

**"DNS is a database that stores website content."** DNS stores naming and routing metadata, not HTML, images, or application data. A DNS record points to a server; it does not serve the page.

**"A DNS lookup always starts at the root."** A resolver may have a cached answer, and the browser or operating system may cache it too. The root is consulted only when the resolver needs to walk the hierarchy.

**"A CNAME is just another A record."** A `CNAME` is an alias to another name; it requires a subsequent lookup. An `A` record directly contains an IPv4 address.

**"A TTL is a guarantee of freshness."** TTL is a maximum caching lifetime. Caches may expire records earlier, and authoritative servers can change answers immediately; propagation depends on caches and resolvers.

**"A 200 response means the page rendered correctly."** The status code describes the HTTP exchange. The browser may still fail to load subresources or execute scripts.

**"A CDN guarantees consistency."** CDN caches can be stale, and invalidation is not instantaneous. The application must define acceptable staleness and invalidation behavior.

## 6.11 Key takeaways

- DNS is a hierarchical, distributed naming system with delegation, authoritative zones, and aggressive caching.
- Recursive resolvers perform the lookup work; authoritative servers answer from their own zones and may return referrals.
- DNS records are small and specialized; `A`, `AAAA`, `CNAME`, `MX`, `TXT`, and `NS` serve different purposes.
- A web request may involve browser caching, DNS, TCP, TLS, HTTP, server processing, and rendering; many steps can be skipped or reused.
- Conditional requests and ETags allow revalidation without re-downloading a representation.
- CDNs place caches near users, improving latency and absorbing load while introducing cache-staleness questions.
- Diagnosing latency requires measuring stages separately rather than attributing all delay to "the network."

## Chapter 6 question bank

### Basic

**1. What is DNS?**

DNS, the Domain Name System, is a hierarchical, distributed naming system that maps names to IP addresses and stores other records such as mail routing and service locations. It is designed to be cached and delegated, not to be a single global database. A browser typically asks a recursive resolver, which may answer from cache or query the authoritative hierarchy.

**Follow-up:** Why not use IP addresses directly?**

**Follow-up answer:** IP addresses are useful for routing but poor for humans and for stable service identity. A name can remain stable while the underlying addresses change, and a CDN can return different addresses to different clients. DNS separates identity from location.

**2. What is a DNS resolver?**

A resolver is the component that obtains DNS answers on behalf of a client. A stub resolver on the client sends a query to a recursive resolver, which checks its cache and, if necessary, performs iterative queries through the DNS hierarchy. The resolver returns the final answer and caches it for the record's TTL.

**Follow-up:** Is a resolver the same as an authoritative server?**

**Follow-up answer:** No. A resolver looks up answers and may cache them; an authoritative server owns a zone and provides the definitive records for that zone. A resolver may query authoritative servers, but it does not replace the zone's source of truth.

**3. What is the difference between a recursive and an iterative query?**

A recursive query asks the resolver to take responsibility for finding the final answer. An iterative query asks a DNS server for the best information it has, which may be a referral to another server. A recursive resolver typically uses iterative queries internally to walk from the root to the authoritative server.

**Follow-up:** Why does the DNS hierarchy use referrals?**

**Follow-up answer:** Delegation distributes control. A root server does not need to know the address of every website; it delegates top-level domains, and TLD servers delegate individual domains. This keeps each zone's data close to the organization that owns it.

**4. What is an A record?**

An `A` record maps a DNS name to an IPv4 address. For example, `www.example.com` might have an `A` record pointing to `93.184.216.34`. The record includes a TTL that tells resolvers how long they may cache it. `A` records are one of the most common record types used for web delivery.

**Follow-up:** What is an `AAAA` record?**

**Follow-up answer:** An `AAAA` record maps a name to an IPv6 address. A host can have both `A` and `AAAA` records, allowing clients that support IPv6 to use it while IPv4-only clients continue to work.

**5. What is a TTL in DNS?**

A TTL is the time, in seconds, that a resolver may cache a DNS record. A longer TTL reduces query load and improves lookup latency but makes changes propagate more slowly. A shorter TTL allows faster changes but increases query volume. TTL is a caching hint, not a guarantee that every resolver will behave identically.

**Follow-up:** Does a TTL of zero mean the record cannot be cached?**

**Follow-up answer:** A zero TTL tells resolvers not to cache the record, though they may still hold it briefly for operational reasons. It effectively forces frequent re-queries. It is sometimes used for records that must change quickly, but it increases load on authoritative servers.

**6. What is a CNAME record?**

A `CNAME` record maps one name to another name, creating an alias. For example, `www.example.com` might be a `CNAME` to `example.com`, which is then resolved to its address. A `CNAME` requires an additional lookup and generally cannot coexist with other record types at the same name.

**Follow-up:** Why can apex domains not always use a CNAME?**

**Follow-up answer:** Many DNS providers require other records, such as `MX` for mail, at the apex. A `CNAME` at the apex would conflict with those records and complicate delegation. Providers often offer an `ALIAS` or `ANAME` record that resolves like an alias but behaves like an address at the apex.

**7. What is a DNS cache?**

A DNS cache stores recently resolved records so that subsequent queries can be answered without contacting authoritative servers. Caches exist in browsers, operating systems, recursive resolvers, and sometimes applications. They reduce latency and load, but they also delay the propagation of changes until entries expire or are invalidated.

**Follow-up:** Can a DNS cache return stale data?**

**Follow-up answer:** Yes. If a record changes before its cached TTL expires, a resolver may continue returning the old answer. This is normal caching behavior; it is the same trade-off seen in any cache. Shorter TTLs reduce staleness at the cost of more queries.

**8. What is negative caching?**

Negative caching stores the result of a failed lookup — for example, "this name does not exist" — for a period. It prevents repeated queries for a typo or an expired domain from reaching authoritative servers. Negative caching has its own TTL semantics and can be affected by NXDOMAIN responses and DNSSEC validation.

**Follow-up:** Can negative caching delay the appearance of a new domain?**

**Follow-up answer:** If a resolver has cached an NXDOMAIN response for that name, it may continue to return it until the negative TTL expires, even after a new record is created. This is one reason DNS changes can appear to take longer than expected.

**9. What is a DNS query?**

A DNS query is a request for a record of a given name and type. The client sends the query to a resolver, which may answer from cache or forward it through the hierarchy. The response can contain the answer, a referral, or an error. Queries are usually small; larger responses or zone transfers may use TCP.

**Follow-up:** Does a DNS query always reach an authoritative server?**

**Follow-up answer:** No. A cached answer can satisfy it without any authoritative lookup. Even a cache miss may be answered by a referral chain that stops at an authoritative server, but the client may not see that entire path.

**10. What is the role of DNS in web browsing?**

DNS resolves the hostname in the URL to an IP address so the browser can open a TCP connection. It is one step in the request lifecycle, not the whole process. After DNS, the browser still needs TCP, TLS for HTTPS, an HTTP request, server processing, and rendering. Caching can eliminate the DNS step entirely on repeat visits.

**Follow-up:** Can a page load if DNS is slow but everything else is fast?**

**Follow-up answer:** It will load, but the first request may be delayed by the DNS lookup. If the address is cached or the connection is reused, subsequent requests may avoid that delay. DNS latency is one component of total page load time.

### Intermediate

**11. Walk through the DNS resolution of `www.example.com`.**

The resolver checks its cache. On a miss, it queries a root server, which refers it to the `.com` top-level domain servers. The resolver queries a `.com` server, which refers it to the authoritative servers for `example.com`. The resolver queries one of those servers, which returns the `A` or `AAAA` record for `www.example.com` with a TTL. The resolver caches the answer and returns it to the client.

**Follow-up:** Why does the resolver query multiple servers instead of one?**

**Follow-up answer:** Authority is delegated hierarchically. No single server is expected to know every name in the namespace. The root knows the top-level domains, TLD servers know their delegated domains, and authoritative servers know their own zones. The referral chain is how authority is distributed.

**12. What is the difference between a forward lookup and a reverse lookup?**

A forward lookup maps a name to an IP address, such as `www.example.com` to `93.184.216.34`. A reverse lookup maps an IP address to a name, typically using `PTR` records in the `in-addr.arpa` or `ip6.arpa` zones. Reverse lookups are used for logging, diagnostics, and some security checks, but they are not required for every web request.

**Follow-up:** Why are reverse lookups often unreliable?**

**Follow-up answer:** The reverse zone may not be maintained by the network owner, or it may contain generic names. A missing or inaccurate `PTR` record does not prevent normal forward connectivity; it only affects name-based reverse resolution.

**13. How does DNS caching interact with load balancing?**

DNS can return different addresses for a name, and clients may cache the first answer for its TTL. A load balancer can be placed in front of the returned addresses, but DNS itself is not a fine-grained load balancer. Short TTLs allow changes to take effect faster, but they increase query volume. Health-aware DNS can remove unhealthy addresses, though clients may still cache an old address until it expires.

**Follow-up:** Why not rely on DNS for per-request load balancing?**

**Follow-up answer:** DNS is cached at many levels, and clients may reuse the first answer. It cannot see per-request load or health with the same granularity as a dedicated load balancer. DNS is useful for coarse-grained routing and failover, not as a substitute for request-level balancing.

**14. What is a CDN's relationship with DNS?**

A CDN often uses DNS to direct clients to a nearby edge location. The returned address may be a virtual anycast address or a region-specific address, depending on the design. The client then connects to the edge, which may serve a cached object or fetch it from the origin. DNS is part of the discovery mechanism, but the CDN's caching and routing logic does the rest.

**Follow-up:** Can a CDN change the answer after a client has cached it?**

**Follow-up answer:** Not immediately for that client. The client or resolver may cache the DNS answer for its TTL. A CDN can still route traffic through anycast or connection-level mechanisms, but a cached DNS answer constrains the initial destination. This is one reason DNS TTL choices matter for CDN failover.

**15. What happens when a browser loads a page with many subresources?**

The browser parses the HTML, discovers references to CSS, JavaScript, images, fonts, and other resources, and requests them according to the page's priorities and connection limits. HTTP/1.1 may require multiple connections; HTTP/2 and HTTP/3 multiplex streams over one connection. The page is not fully rendered until critical resources and scripts are processed, so subresource behavior can dominate user-perceived load time.

**Follow-up:** Why can a slow third-party script delay the whole page?**

**Follow-up answer:** A synchronous script in the document parser can block HTML parsing until it downloads and executes. Even an asynchronous script can compete for bandwidth or CPU. Third-party content is outside the application's direct control, so performance budgets and loading strategies matter.

### Advanced

**16. Why can a DNS change appear to take hours to propagate?**

The change may be cached at multiple levels: the browser, the operating system, the recursive resolver, and possibly intermediate services. Each cache has its own TTL. If an old record had a long TTL, some resolvers may keep it for hours. Lowering the TTL before the change helps future propagation, but it does not invalidate caches that already hold the old value.

**Follow-up:** How would you make a DNS migration smoother?**

**Follow-up answer:** Lower the TTL well before the change, deploy the new records, wait for the old TTL to expire, then switch traffic and restore a normal TTL. Monitor authoritative and resolver responses. Avoid changing many records at once without a rollback plan.

**17. Why can DNS be used for load balancing, and why is it not ideal for every workload?**

DNS can return different addresses for a name, and health-aware DNS can stop returning an unhealthy endpoint. This provides coarse-grained distribution and failover. But DNS answers are cached, clients may reuse the first address, and DNS cannot see per-request load or latency. A dedicated load balancer is usually better for fine-grained balancing; DNS is better for geographic or coarse routing.

**Follow-up:** Can DNS-based failover be immediate?**

**Follow-up answer:** Not reliably. Cached records may outlive the failure, and clients may not re-query. Short TTLs improve the window but increase query load. A load balancer or health-check-driven routing can react faster at the request level.

**18. Why can a page load slowly even when DNS, TCP, and TLS are fast?**

The remaining time may be server processing, database queries, rendering, or subresource loading. A fast connection only gets the request to the server quickly; it does not make the application respond quickly. If the server waits on a slow query or a third-party API, the network stages will look healthy while the user waits. The timing breakdown should separate connection setup from server response and rendering.

**Follow-up:** How would you confirm that the server is the bottleneck?**

**Follow-up answer:** Compare the server-side processing time with client-side timings, inspect application logs and traces, and measure database query duration. If the server spends most of its time waiting on a dependency, the dependency is the bottleneck; if it is CPU-bound, profiling the application is the next step.

**19. Why can a DNS response be large enough to require TCP?**

A DNS response can contain many records, DNSSEC signatures, or a long chain of referrals. UDP datagrams are limited in size, and a response that exceeds the path's maximum may be truncated. The client can then retry the query over TCP, which provides reliable, ordered delivery. Zone transfers also use TCP because they need to transfer large amounts of data reliably.

**Follow-up:** Does truncation mean the DNS answer is wrong?**

**Follow-up answer:** Not necessarily. A truncated UDP response often sets a flag telling the client to retry over TCP. The client should follow the retry rather than treating the partial response as complete. Some clients may fall back to a different resolver or query type.

**20. Why can a browser reuse a connection to one origin but not another?**

Connections are tied to a specific origin and network path. A keep-alive connection to `api.example.com` cannot generally be reused for `cdn.example.com` because the destinations differ; HTTP/2 connection coalescing can sometimes share a connection for related origins under specific conditions, but it is not universal. The browser may also close idle connections or limit the number of connections per origin.

**Follow-up:** Does HTTP/3 change connection reuse?**

**Follow-up answer:** QUIC connections can also be reused, and connection migration can make them more resilient to address changes. The origin and routing constraints still apply, but the transport mechanics differ. Reuse remains an optimization, not a guarantee.

**21. Why can a page render before all its resources have loaded?**

Browsers parse and render incrementally. They may display the HTML and CSS while images, fonts, or noncritical scripts are still loading. A blank or partially rendered page is not necessarily a failure; it can be a matter of render-blocking resources or slow subresources. The user-perceived "load" event may occur after most resources, but visual completeness can happen earlier or later depending on the page.

**Follow-up:** What is the difference between load time and render time?**

**Follow-up answer:** Load time often refers to the completion of resource loading; render time refers to when the user can actually see and interact with the content. A page can be technically loaded but not useful, or visually complete while some background requests continue. Performance metrics should distinguish these stages.

**22. Why can a service worker make a page appear to work offline?**

A service worker can intercept requests and serve responses from a cache when the network is unavailable. It can also queue writes for later synchronization. This is an application-level caching strategy; it does not make the underlying network reliable. The page's offline behavior depends entirely on what the service worker has cached and how it handles uncached requests.

**Follow-up:** Does a service worker run on every page?**

**Follow-up answer:** A service worker is registered for a specific scope and controls pages within that scope after activation. It is not automatically present on every site; the application must install and register it. Its lifecycle includes installation, activation, and control of matching requests.

**23. Why can a DNS query be fast for a popular domain and slow for a rarely visited one?**

Popular domains are likely to have cached answers in resolvers and browsers, so a lookup can be answered locally. A rarely visited domain may require a fresh walk through the hierarchy, which involves multiple network round trips. The authoritative server itself may be fast, but the resolution path is longer. Caching, not popularity alone, is the main explanation.

**Follow-up:** Does a resolver cache all answers indefinitely?**

**Follow-up answer:** No. It respects the record's TTL, and negative answers have their own caching rules. A resolver may also evict entries under memory pressure. The cache is a performance optimization, not a permanent database.

**24. Why can a `CNAME` chain increase latency?**

A `CNAME` points to another name, which must be resolved separately. A chain of aliases can require multiple lookups, especially if intermediate names are not cached. The final address is only known after the chain is followed. Reducing unnecessary aliases or caching intermediate results can shorten resolution time.

**Follow-up:** Is a `CNAME` chain always bad?**

**Follow-up answer:** Not necessarily. A single alias can be useful for managing multiple names. The concern is unnecessary depth and the additional failure points. For critical names, a direct address record or a provider-specific apex alias may be simpler.

**25. Why can an HTTP request be retried by the client but still processed twice by the server?**

The client may time out and retry because it did not receive a response, while the server already committed the operation. Without an idempotency key or a way to query the operation's status, the retry looks like a new request. This is a fundamental ambiguity of distributed systems: the absence of a response does not prove the absence of an effect.
