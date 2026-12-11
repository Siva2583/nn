# Chapter 5 — HTTP and HTTPS

## 5.1 HTTP as a request-response protocol

**HTTP (HyperText Transfer Protocol)** is an application-layer protocol for exchanging messages between a client and a server. It is built around a request-response exchange: the client sends a request containing a method, a target, headers, and optionally a body; the server sends a response containing a status code, headers, and optionally a body. HTTP is designed to be extensible and human-readable in its early forms, although modern implementations use binary framing internally.

HTTP is not a file-transfer protocol in the narrow sense, and it is not a session protocol in the narrow sense. It is a general-purpose messaging protocol originally designed for hypertext, now used for APIs, streaming, authentication, and nearly every web interaction. Its semantics are defined by the methods, status codes, headers, and content negotiation rules, not by the particular media types being exchanged.

A crucial property is **statelessness**. In its basic form, HTTP does not require the server to remember previous requests from the same client. Each request carries the information needed to process it. This does not mean servers cannot maintain state; it means state is an application-level concern, often implemented with cookies, tokens, or server-side session stores. Statelessness simplifies horizontal scaling because the server does not need to route a client to a specific machine, but it also means every request may need to carry authentication and context.

## 5.2 The anatomy of an HTTP message

A request line (in HTTP/1.1) or an equivalent pseudo-header (in HTTP/2) identifies the method and target. Headers provide metadata: content type, authorization, caching, cookies, user agent, and more. A blank line separates headers from the optional body.

A simplified HTTP/1.1 request looks like this:

```http
GET /api/orders?status=paid&limit=20 HTTP/1.1
Host: api.example.com
Accept: application/json
Authorization: Bearer eyJhbGciOi...
If-None-Match: "abc123"
```

A simplified response:

```http
HTTP/1.1 200 OK
Content-Type: application/json; charset=utf-8
Cache-Control: private, max-age=60
ETag: "abc123"
Content-Length: 245

{"orders":[{"id":1001,"total":2599}]}
```

The `Host` header is essential in HTTP/1.1 because one IP address can host many domains. In HTTP/2, the authority is carried in a pseudo-header, but the concept is the same. Headers are metadata; the body is the payload. A response may have headers but no body, as with `204 No Content`.

### Headers and representation

`Content-Type` describes the media type of the body, such as `application/json` or `text/html`. `Content-Length` or chunked transfer encoding tells the receiver where the body ends. `Accept` tells the server what the client can understand; `Content-Encoding` indicates compression such as gzip or Brotli. These headers are part of HTTP's content negotiation and framing machinery. They are not merely hints; a server that labels JSON as `text/html` may cause a browser to render it instead of parsing it as data.

`Cache-Control` and `ETag` control caching. `ETag` is an opaque validator for a specific representation of a resource. A client can send `If-None-Match: "abc123"`; if the resource has not changed, the server can return `304 Not Modified` with no body. This saves bandwidth and reduces server work. Caching is a performance optimization, but it must be designed carefully: a response marked cacheable when it contains private data can leak information.

### Conditional requests

HTTP supports conditional requests for cache validation and optimistic concurrency. `If-None-Match` asks the server to return the resource only if its ETag differs; `If-Match` asks the server to perform an operation only if the resource still has a particular version. The latter is useful for preventing lost updates at the HTTP layer. These are application-level mechanisms; they are distinct from database optimistic locking, though they can complement it.

## 5.3 Methods, safety, and idempotency

HTTP methods carry semantic guarantees. The guarantees matter more than the names.

- **`GET`** requests a representation of a resource. It should be **safe**: it should not cause changes other than logging, caching, or other incidental effects. A GET that modifies data is a violation of the method's semantics, even if an implementation happens to work.
- **`POST`** submits data to a resource, often causing a side effect such as creating a record or triggering a workflow. POST is neither safe nor idempotent by default. Repeating the same POST can create multiple resources.
- **`PUT`** replaces or creates the representation of a resource at a known URI. PUT is intended to be **idempotent**: repeating the same PUT with the same representation should produce the same state. A PUT can still fail for reasons such as permissions, but the repetition itself should not create additional side effects.
- **`PATCH`** applies a partial modification to a resource. PATCH is not necessarily idempotent; a patch that says "append this item" will produce different results if repeated. The semantics depend on the patch document and the server's implementation.
- **`DELETE`** removes a resource. It is intended to be idempotent: deleting an already deleted resource may return `404` or `204`, but the end state should not change with repeated calls. In practice, a DELETE endpoint may implement soft deletion or asynchronous cleanup, which can complicate the observable behavior.

### Safety is not idempotency

A safe method does not modify state; an idempotent method may be called multiple times with the same effect. `GET` is safe and idempotent. `PUT` and `DELETE` are idempotent but not safe. `POST` is neither safe nor idempotent in general. `PATCH` may be idempotent depending on the operation. These distinctions matter for clients that automatically retry requests: a retry of a GET is harmless, a retry of a PUT is intended to be harmless, and a retry of a POST can duplicate a payment or order.

### Idempotency keys and POST

Because POST is not idempotent, APIs that create payments or orders often add an **idempotency key** header or field. The server uses the key to recognize a repeated request and return the original result. This is an application-level protocol convention layered on top of HTTP; HTTP itself does not define a universal idempotency-key header. The semantics should be documented, and the server must enforce uniqueness transactionally.

## 5.4 Status codes

HTTP status codes are three-digit numbers that summarize the outcome of a request. The first digit defines the class:

- **1xx — Informational:** the request has been received and processing continues.
- **2xx — Success:** the request was successfully received, understood, and accepted.
- **3xx — Redirection:** further action is needed to complete the request.
- **4xx — Client error:** the request contains an error or cannot be fulfilled by the server.
- **5xx — Server error:** the server failed to fulfill a valid request.

Common codes include:

- **`200 OK`** — the request succeeded and the response contains the representation.
- **`201 Created`** — a resource was created; the response often includes a `Location` header.
- **`204 No Content`** — the request succeeded but there is no response body.
- **`301 Moved Permanently`** and **`302 Found`** — redirects; `301` is cacheable, while `302` is traditionally temporary. `307` and `308` preserve the request method and body.
- **`304 Not Modified`** — a conditional request found the cached representation still valid.
- **`400 Bad Request`** — the request is malformed or cannot be understood.
- **`401 Unauthorized`** — authentication is required or has failed; the name is misleading, but it is the standard code for authentication challenges.
- **`403 Forbidden`** — the server understood the request but refuses to authorize it.
- **`404 Not Found`** — the resource does not exist, or the server chooses not to reveal its existence.
- **`409 Conflict`** — the request conflicts with the current state of the resource, such as two concurrent updates.
- **`422 Unprocessable Content`** — the request is syntactically valid but fails semantic validation.
- **`429 Too Many Requests`** — rate limiting or quota exhaustion.
- **`500 Internal Server Error`** — an unexpected server-side failure.
- **`503 Service Unavailable`** — the server is temporarily unable to handle the request, often due to overload or maintenance.

The distinction between `401` and `403` is a common interview question. `401` means "who are you?" — authentication is missing or invalid. `403` means "I know who you are, but you may not do this." A request can be authenticated and still forbidden. The distinction between `404` and `403` can also be deliberate: returning `404` for unauthorized resources avoids leaking their existence, at the cost of less informative errors.

## 5.5 Cookies, sessions, and statelessness

A **cookie** is a small piece of data that the server asks the browser to store and send with subsequent requests. The server sets a cookie with a `Set-Cookie` response header:

```http
Set-Cookie: session_id=abc123; Path=/; Secure; HttpOnly; SameSite=Lax
```

The browser stores the cookie according to its attributes and includes it in matching requests:

```http
Cookie: session_id=abc123
```

Cookie attributes matter:

- **`Domain`** and **`Path`** scope where the cookie is sent.
- **`Secure`** restricts the cookie to HTTPS connections.
- **`HttpOnly`** prevents JavaScript from reading the cookie, reducing some cross-site scripting risks.
- **`SameSite`** controls whether the cookie is sent on cross-site requests, which helps mitigate cross-site request forgery.

A cookie is not the same as a session. A cookie is a transport mechanism; a session is a server-side concept. A server can store a session identifier in a cookie and keep the session data in memory or a database. Alternatively, the cookie can contain a signed, self-contained token, and the server can validate it without a session store. Both patterns are common; they have different trade-offs in revocation, scalability, and privacy.

HTTP's statelessness is often misunderstood. The protocol does not mandate that the server forget the client between requests; it simply does not define an intrinsic session mechanism. Cookies and tokens are application-level additions. A server that uses sticky sessions is not violating HTTP; it is choosing a stateful deployment strategy. A server that uses a shared session store is adding a coordination layer. The statelessness of the protocol is what allows a request to be handled by any replica, provided the necessary state is either in the request or accessible from a shared store.

## 5.6 HTTP/1.1: persistent connections and head-of-line blocking

HTTP/1.1 introduced **persistent connections** as the default. A single TCP connection can be reused for multiple request-response exchanges, avoiding the overhead of establishing a new connection for every resource. This is a major improvement over HTTP/1.0, where each request often required a new connection.

HTTP/1.1 also supports **pipelining**, in which a client sends multiple requests without waiting for each response. In practice, pipelining is rarely used because responses must come in order, and a slow response blocks the interpretation of subsequent responses. This is a form of **head-of-line blocking** at the application layer: a single slow response delays everything queued behind it. Browsers typically open several parallel connections per origin to mitigate this, but that increases connection overhead and server load.

HTTP/1.1 bodies can be framed by `Content-Length` or transferred in chunks. Chunked transfer encoding allows the server to send a response without knowing its total length in advance, which is useful for streaming or dynamically generated content. Persistent connections and chunked encoding are independent of HTTP's statelessness; they solve transport efficiency, not session management.

## 5.7 HTTP/2: binary framing and multiplexing

HTTP/2 was designed to address the inefficiencies of HTTP/1.1 while preserving its semantics. Its major changes include:

- **Binary framing:** HTTP/2 encodes messages in a binary frame format rather than textual request lines and headers. This makes parsing more efficient and allows richer stream management.
- **Multiplexing:** multiple streams can be interleaved over a single TCP connection. A response can be sent in fragments across frames belonging to different streams, so a slow response does not necessarily block the entire connection at the application layer.
- **Header compression:** HPACK compresses repeated header fields, reducing overhead.
- **Stream prioritization:** clients can indicate which streams are more important, although real-world implementations have evolved and the original prioritization scheme is not as influential as once expected.
- **Server push:** the server can send resources before the client explicitly requests them. This feature has been deprecated or discouraged in many contexts because it can waste bandwidth and is difficult to cache correctly.

HTTP/2 still runs over TCP. Multiplexing solves an application-level head-of-line problem, but a lost TCP segment still blocks delivery of all subsequent bytes in the TCP stream, including frames for other streams. This is transport-level head-of-line blocking. HTTP/2 also typically uses TLS, and the binary framing makes debugging less human-readable; tools such as `h2spec` and protocol-aware proxies become useful.

## 5.8 HTTP/3 and QUIC

HTTP/3 is the version of HTTP designed to run over **QUIC**, which uses UDP as its transport. QUIC provides streams, reliability, congestion control, and integrated TLS 1.3. Because each stream has independent ordering and reliability, a lost packet does not necessarily block all streams in the way a lost TCP segment blocks a shared TCP byte stream. QUIC also supports connection migration: if a client's network address changes, such as moving from Wi-Fi to cellular, the connection can potentially continue without a new handshake.

HTTP/3 is not simply "HTTP/2 over UDP." QUIC is a substantial transport and connection-management protocol in its own right. Its use of UDP is not because UDP is faster; it is because UDP provides a minimal datagram primitive over which QUIC can implement its own reliability and congestion control, avoiding some limitations of modifying TCP in deployed operating systems. HTTP/3 also integrates TLS 1.3, so encryption is part of the connection establishment rather than an optional layer added afterward.

A practical caveat: some networks block or throttle UDP, and QUIC implementations may fall back to HTTP/1.1 or HTTP/2. The performance benefits depend on the network path, the server implementation, and the client. "HTTP/3 is faster" is an oversimplification; it is better to say that it removes certain head-of-line blocking constraints and improves connection migration.

### HTTP/1.1, HTTP/2, and HTTP/3 compared

| Feature | HTTP/1.1 | HTTP/2 | HTTP/3 |
|---|---|---|---|
| Transport | TCP | TCP | QUIC over UDP |
| Framing | Text-based | Binary frames | Binary frames over QUIC streams |
| Multiplexing | Limited; parallel connections or pipelining | Multiple streams over one connection | Multiple streams over QUIC |
| Head-of-line blocking | Application-level with pipelining | Transport-level TCP blocking remains | Reduced by independent streams |
| Header compression | None | HPACK | QPACK |
| Encryption | Optional, usually TLS | Typically TLS | TLS 1.3 integrated |
| Connection behavior | Persistent connections | One connection per origin, reused | Connection migration possible |

## 5.9 HTTPS, TLS, and certificates

**HTTPS** is HTTP over TLS. TLS (Transport Layer Security) provides confidentiality, integrity, and authentication for a connection. Confidentiality means the payload is encrypted; integrity means tampering is detected; authentication means the client can verify that it is talking to the intended server, usually through a certificate. HTTPS is not a separate application protocol with different request semantics; it is HTTP whose messages are carried inside a TLS-protected channel.

### SSL versus TLS

SSL (Secure Sockets Layer) was the predecessor protocol developed by Netscape. SSL 2.0 and 3.0 are deprecated and insecure. TLS 1.0 through 1.3 are the modern standards, with TLS 1.2 and 1.3 in widespread use. People still say "SSL certificate" or "SSL handshake" colloquially, but the protocol in use is almost always TLS. An interview answer that treats SSL and TLS as interchangeable may be acceptable in casual conversation, but it is more precise to say that SSL is the historical predecessor and TLS is the current standard.

### Symmetric and asymmetric cryptography

TLS uses a hybrid of symmetric and asymmetric cryptography:

- **Asymmetric (public-key) cryptography** uses a key pair: a public key that can be shared and a private key that must remain secret. It is used for authentication and for establishing a shared secret. Common algorithms include RSA for key transport/signatures and elliptic-curve cryptography (ECC) for key exchange and signatures.
- **Symmetric cryptography** uses the same secret key for encryption and decryption. It is much faster for bulk data. Common algorithms include AES in modes such as GCM, and ChaCha20-Poly1305.

The expensive asymmetric operations are used during the handshake; the actual HTTP traffic is encrypted with symmetric keys derived from the handshake. This hybrid design gives strong security with good performance. The phrase "the certificate encrypts the traffic" is imprecise: the certificate helps authenticate the server and establish keys, while the bulk encryption uses symmetric session keys.

### Certificates and certificate authorities

A **digital certificate** binds a public key to an identity, such as a DNS name. It is an X.509 document signed by a certificate authority (CA). The certificate contains the subject name, the public key, the issuer, validity dates, and extensions such as subject alternative names (SANs). When a browser connects to `https://example.com`, it checks that the certificate is valid, that it is issued by a trusted CA, and that the hostname matches a SAN. If any check fails, the browser warns the user.

The CA system is hierarchical. A root CA's certificate is pre-installed in the browser or operating system trust store. The root CA may sign intermediate CAs, which in turn sign leaf certificates for websites. The browser builds a chain of trust from the leaf certificate to a trusted root. Certificate revocation mechanisms, such as OCSP and CRLs, allow compromised certificates to be invalidated before expiry, though revocation checking has practical limitations.

A **self-signed certificate** is signed by the entity it identifies rather than by a trusted CA. It can be useful for internal services or development, but clients will not trust it by default. Installing a private CA in a controlled environment can make self-signed or internally issued certificates work, but that is a deliberate trust decision.

### The TLS handshake

The TLS handshake negotiates protocol versions and cipher suites, authenticates the server (and optionally the client), and establishes shared session keys. TLS 1.3 simplified the process: the client sends a `ClientHello` with supported versions, cipher suites, and a key share; the server responds with its chosen parameters, its certificate, and key-exchange information; both sides derive keys and exchange finished messages that verify the handshake. The full handshake typically takes one round trip, and session resumption can reduce it to a shorter exchange. TLS 1.3 removed many legacy features and made forward secrecy the default for ephemeral key exchanges.

**Forward secrecy** means that compromising a server's long-term private key later does not automatically decrypt previously recorded sessions, because the session keys were derived from ephemeral values. This is a significant improvement over older key-exchange modes. TLS 1.3's 0-RTT resumption mode can send application data on the first flight, but it introduces replay risks: an attacker who captures the early data may be able to replay it. Applications must use 0-RTT carefully, generally only for safe or idempotent requests.

### What HTTPS does not protect

HTTPS protects data in transit between the client and the server (or between the client and a terminating proxy). It does not protect data at rest on the server, and it does not prevent an attacker who controls the server from reading the data. It does not guarantee that the application is free of vulnerabilities; a compromised server can serve malicious JavaScript even over HTTPS. It does not hide the destination hostname from an observer in all cases; TLS encrypts the HTTP request, but DNS lookups, IP addresses, traffic timing, and SNI may still reveal information. Privacy and security are system properties, not properties of a single protocol label.

## 5.10 HTTP in REST APIs and Spring Boot

**REST** is an architectural style for distributed systems, not a protocol. It emphasizes resources identified by URIs, representations exchanged over HTTP, and a uniform interface using standard methods, status codes, and headers. A RESTful API might expose `/orders/1001` and use `GET` to retrieve the order, `PUT` to replace it, `DELETE` to remove it, and `POST` to `/orders` to create one. REST also suggests stateless interactions and cacheable responses, although many real APIs are "RESTful" in style without implementing every constraint.

Spring Boot's web layer maps HTTP requests to Java methods. A controller annotated with `@RestController` and `@RequestMapping` handles incoming requests; `@GetMapping`, `@PostMapping`, and related annotations narrow the method. Jackson serializes Java objects to JSON. The embedded server, often Tomcat, terminates the HTTP connection; TLS may be terminated there, at a reverse proxy, or at a load balancer. The controller's job is to translate HTTP semantics into application calls, not to implement the protocol itself.

A well-designed API uses status codes deliberately. A successful creation returns `201` with a `Location` header; validation failure returns `400` or `422`; an authentication failure returns `401`; a forbidden operation returns `403`; a concurrency conflict returns `409`. Returning `200 OK` for every outcome makes it harder for clients to react correctly. Error responses should have a stable, documented shape rather than leaking stack traces or internal exception messages.

## 5.11 How to explain HTTP and HTTPS in an interview

A concise answer might be:

> "HTTP is a stateless request-response application protocol. Methods carry semantics: GET is safe and should not change state, PUT and DELETE are idempotent, and POST is neither safe nor idempotent in general. Status codes communicate outcomes, and headers carry metadata such as content type, caching, authentication, and cookies. HTTP/1.1 uses persistent connections but suffers from application-level head-of-line blocking; HTTP/2 adds binary framing and multiplexing over TCP; HTTP/3 runs over QUIC and UDP to reduce transport-level blocking. HTTPS is HTTP over TLS, which provides confidentiality, integrity, and server authentication through a certificate chain and a hybrid asymmetric/symmetric key exchange."

If the interviewer asks why HTTPS is not "just encryption," mention authentication and integrity. If they ask why the certificate does not encrypt the whole session directly, explain the hybrid key exchange and the role of symmetric session keys.

## 5.12 Common misconceptions

**"HTTP is stateless, so cookies are unnecessary."** HTTP's statelessness is a protocol property, not a prohibition on state. Cookies and tokens are application-level mechanisms for maintaining state across requests.

**"HTTPS makes the application secure."** HTTPS protects data in transit; it does not prevent cross-site scripting, broken access control, injection, or a compromised server.

**"A 401 and a 403 are interchangeable."** `401` is about authentication; `403` is about authorization. A request can be authenticated and still be forbidden.

**"PUT and POST differ only in verbosity."** PUT targets a known resource and is idempotent; POST submits data and may create a new resource or trigger a non-idempotent action.

**"HTTP/2 eliminates head-of-line blocking entirely."** HTTP/2 removes application-level blocking between streams, but TCP-level loss still blocks the shared byte stream. HTTP/3 addresses that with QUIC streams.

**"The certificate encrypts the traffic."** The certificate authenticates the server and helps establish keys; the bulk encryption uses symmetric session keys.

**"HTTP/3 is just HTTP/2 over UDP."** HTTP/3 depends on QUIC, which provides its own reliability, congestion control, stream multiplexing, and TLS integration. UDP is the substrate, not the whole design.

## 5.13 Key takeaways

- HTTP is a stateless request-response protocol whose semantics come from methods, status codes, headers, and message framing.
- GET is safe; PUT and DELETE are idempotent; POST is neither safe nor idempotent in general.
- Cookies are transport mechanisms for state; sessions are an application-level concept.
- HTTP/1.1 uses persistent connections; HTTP/2 adds binary framing and multiplexing over TCP; HTTP/3 uses QUIC over UDP to reduce transport-level head-of-line blocking.
- HTTPS is HTTP over TLS, providing confidentiality, integrity, and server authentication.
- TLS uses asymmetric cryptography for authentication and key establishment and symmetric cryptography for bulk encryption.
- Certificates bind identities to public keys through a chain of trust; they do not by themselves make the application secure.

## Chapter 5 question bank

### Basic

**1. What is HTTP?**

HTTP is an application-layer request-response protocol. A client sends a request with a method, a target, headers, and optionally a body; the server returns a status code, headers, and optionally a body. HTTP is extensible and was designed for hypertext, but it is now used for APIs, streaming, authentication, and many other message exchanges.

**Follow-up:** Is HTTP a file-transfer protocol?**

**Follow-up answer:** It can transfer files, but that is not its defining purpose. HTTP is a general messaging protocol; a file download is simply a response with a body and a content type. Its semantics come from methods, status codes, headers, and content negotiation.

**2. What does it mean that HTTP is stateless?**

HTTP does not require the server to remember previous requests from the same client. Each request carries the information needed to process it. State can be added at the application level through cookies, tokens, or server-side sessions, but that is an application choice rather than an intrinsic part of the protocol.

**Follow-up:** Does statelessness mean cookies are impossible?**

**Follow-up answer:** No. Cookies are a mechanism for carrying state between requests; they do not make HTTP stateful at the protocol level. The server can still choose to maintain a session store, but the protocol itself does not mandate it.

**3. What is the difference between a request method and a status code?**

A method describes the action the client wants to perform on a resource: `GET`, `POST`, `PUT`, `PATCH`, `DELETE`, and so on. A status code describes the outcome of the request: success, redirection, client error, or server error. The method is part of the request semantics; the status code is part of the response semantics.

**Follow-up:** Can a `GET` request return a 4xx status?**

**Follow-up answer:** Yes. A `GET` can return `404 Not Found` if the resource does not exist, `401` if authentication is required, or `403` if the client is not authorized. The method describes the intended action; the status code describes what happened.

**4. What is a header?**

A header is a field in an HTTP message that carries metadata about the request or response. Headers can specify content type, content length, caching rules, authentication, cookies, user agent, and conditional request validators. Headers are separate from the body, which carries the representation or payload.

**Follow-up:** Are headers case-sensitive?**

**Follow-up answer:** Header field names are case-insensitive in HTTP, although implementations and documentation may use a conventional capitalization. Header values can have case-sensitive semantics depending on the field; for example, some media types are case-insensitive, while token values may be case-sensitive.

**5. What is a body?**

The body is the payload of an HTTP message. A request body might contain form data or JSON; a response body might contain HTML, an image, or a JSON document. The body's format is described by headers such as `Content-Type` and `Content-Length` or chunked framing. Not every message has a body; `GET` and `204 No Content` responses commonly do not.

**Follow-up:** Can a response have headers but no body?**

**Follow-up answer:** Yes. `204 No Content` and `304 Not Modified` are standard examples. The absence of a body is meaningful; clients should not assume that a successful response always contains data.

**6. What is a safe HTTP method?**

A safe method is one that should not change the server's state, apart from incidental effects such as logging or caching. `GET` is the canonical safe method. A `GET` that creates a record or changes configuration violates the method's semantics, even if an implementation happens to allow it.

**Follow-up:** Is `HEAD` safe?**

**Follow-up answer:** `HEAD` is safe; it requests the same headers as `GET` without the response body. It is useful for checking metadata or resource existence without transferring the full representation.

**7. What is an idempotent HTTP method?**

An idempotent method produces the same intended effect when repeated. `PUT` and `DELETE` are intended to be idempotent; repeating the same `PUT` should leave the same representation, and repeating a `DELETE` should not create additional side effects. `POST` is generally neither safe nor idempotent.

**Follow-up:** Is `PATCH` idempotent?**

**Follow-up answer:** It depends on the patch operation. A patch that sets a field to a fixed value is idempotent; a patch that appends an item is not. The method name alone does not guarantee idempotency.

**8. What is the difference between `PUT` and `POST`?**

`PUT` targets a known resource URI and is intended to replace or create that representation idempotently. `POST` submits data to a resource, often causing a side effect such as creating a subordinate resource or triggering a workflow; it is not idempotent by default. A `POST` to `/orders` might create a new order, while a `PUT` to `/orders/1001` might replace that specific order.

**Follow-up:** Can `POST` be idempotent?**

**Follow-up answer:** A particular `POST` endpoint can be made idempotent with an idempotency key, but the HTTP method itself does not guarantee it. The method semantics and the application's implementation are separate concerns.

**9. What is a status code?**

A status code is a three-digit number that summarizes the outcome of an HTTP exchange. The first digit defines the class: 1xx informational, 2xx success, 3xx redirection, 4xx client error, and 5xx server error. Specific codes such as `201 Created`, `404 Not Found`, and `409 Conflict` carry additional meaning.

**Follow-up:** Is a 4xx response always the client's fault?**

**Follow-up answer:** Not in a moral sense. It means the request, as received, cannot be fulfilled: malformed syntax, missing authentication, insufficient permission, a missing resource, or a conflict. A client bug can cause it, but so can a server-side authorization decision or a changed API contract.

**10. What is the difference between `401` and `403`?**

`401 Unauthorized` means authentication is required or has failed; the client may need to provide valid credentials. `403 Forbidden` means the server understood the request but refuses to authorize it; the client's identity may be known but lacks permission. The names are historically confusing, but the distinction is useful.

**Follow-up:** Can a request receive `401` and then `403` after authenticating?**

**Follow-up answer:** Yes. The first request may lack credentials and receive `401`; after authentication, the server may still return `403` if the authenticated principal is not allowed to perform the action.

### Intermediate

**11. Why is `GET` not guaranteed to be safe in every implementation?**

HTTP defines `GET` as safe and idempotent, but an implementation can violate that contract by performing side effects. Buggy APIs sometimes use `GET` for state-changing operations because it is easy to invoke from a browser or a link. The client should not rely on `GET` being side-effect-free if the API documentation says otherwise, and well-designed APIs should not make that mistake.

**Follow-up:** Why is violating GET's semantics dangerous?**

**Follow-up answer:** Caches, prefetchers, crawlers, and link scanners may issue `GET` requests without user intent. If `GET` changes state, those automated requests can have unintended side effects. The safety guarantee is what makes caching and prefetching safe.

**12. How do cookies and sessions work together?**

A server can create a session after login and store session data server-side. It sends a session identifier to the browser in a cookie. On subsequent requests, the browser sends the cookie, and the server looks up the session to authenticate the request. The cookie is the transport; the session is the server-side state. The session can be revoked by deleting or expiring its server-side record.

**Follow-up:** Can a session exist without a cookie?**

**Follow-up answer:** Yes. The session identifier could be carried in a header, a URL parameter, or another token, although cookies are the common web mechanism. The essential requirement is a way for the client to present a stable identifier that the server can resolve to a session.

**13. What is the difference between a cookie and a JWT?**

A cookie is a storage and transport mechanism; a JWT is a token format. A cookie can contain a JWT, an opaque session identifier, or another value. A JWT can be sent in a cookie or an `Authorization` header. The security properties depend on how the token is signed, stored, transmitted, and revoked, not on whether it is inside a cookie.

**Follow-up:** Does putting a JWT in a cookie make it secure?**

**Follow-up answer:** Not by itself. The cookie still needs `Secure`, appropriate `SameSite`, and protection from cross-site scripting. A JWT in a cookie may be vulnerable to CSRF if the server accepts it automatically for state-changing requests; anti-CSRF measures may still be needed.

**14. What is HTTP pipelining, and why is it rarely used?**

HTTP/1.1 pipelining allows a client to send multiple requests without waiting for each response. Responses must still be returned in order, so a slow response blocks the interpretation of later ones. This application-level head-of-line blocking limits the benefit, and many servers and intermediaries do not handle pipelining well. Browsers generally prefer multiple connections or HTTP/2 multiplexing.

**Follow-up:** Does HTTP/2 solve the pipelining problem?**

**Follow-up answer:** HTTP/2 multiplexes streams and allows responses to be interleaved at the frame level, so a slow response does not block other streams at the application layer. However, TCP-level loss can still block the shared byte stream, which is why HTTP/3 uses QUIC.

**15. What is the difference between `Content-Length` and chunked transfer encoding?**

`Content-Length` declares the exact number of bytes in the body. Chunked encoding sends the body in chunks, each with its own size, allowing the server to stream a response without knowing the total length in advance. Both are framing mechanisms; chunked encoding ends with a zero-length chunk. `Content-Length` is often simpler, while chunked encoding is useful for dynamic or streaming responses.

**Follow-up:** Can a response use both?**

**Follow-up answer:** A response generally uses one framing mechanism at a time. Sending both can create ambiguity or security concerns, especially if an intermediary interprets them differently. The server should choose a consistent framing method.

### Advanced

**16. Why can HTTP/2 still suffer from head-of-line blocking?**

HTTP/2 multiplexes streams over one TCP connection, but TCP delivers a single ordered byte stream. If a TCP segment is lost, later bytes cannot be delivered to the application until the missing segment is retransmitted, even if those bytes belong to other streams. This is transport-level head-of-line blocking. HTTP/2 removes application-level blocking between streams, not TCP's ordering constraint.

**Follow-up:** How does HTTP/3 change this?**

**Follow-up answer:** HTTP/3 runs over QUIC, which provides independent streams with their own reliability and ordering. A lost packet affects only the streams whose data was in that packet, rather than stalling every stream behind a shared TCP byte stream. QUIC still provides reliability and congestion control; it changes where those mechanisms live.

**17. Why is a certificate chain necessary instead of one self-signed certificate?**

A single self-signed certificate would require every client to trust that certificate directly. A certificate authority system lets a smaller number of root CAs be trusted by many clients; the root signs intermediate CAs, which in turn sign leaf certificates for services. The client validates the chain from the leaf certificate to a trusted root. This scales trust without requiring every service to be preconfigured in every client.

**Follow-up:** What is an intermediate certificate?**

**Follow-up answer:** An intermediate CA certificate sits between the root and the leaf. It allows the root to sign a subordinate CA without exposing the root's private key for every site certificate. Servers should send the intermediate certificates needed for the client to build a path to a trusted root.

**18. Why can HTTPS hide the HTTP request but not all metadata?**

TLS encrypts the HTTP message contents, so an observer cannot see the path, headers, or body in plaintext. The observer can still see IP addresses, port numbers, packet sizes, timing, and often the server name through SNI. DNS queries may also be visible unless encrypted with DoH or DoT. HTTPS protects content, not every observable property of the connection.

**Follow-up:** Does that mean HTTPS provides no privacy?**

**Follow-up answer:** It provides strong content confidentiality and integrity, but privacy also depends on metadata. Traffic analysis, DNS leakage, and endpoint logging can reveal information even when the payload is encrypted. A complete privacy design considers the full path.

**19. Why can a `401` response include a `WWW-Authenticate` header?**

`401 Unauthorized` indicates that authentication is required or failed. The `WWW-Authenticate` header tells the client which authentication scheme the server expects, such as Basic or a Bearer token challenge. This lets a well-behaved client respond with the appropriate credentials instead of guessing. The header is part of the authentication handshake, not the authorization decision.

**Follow-up:** Is `WWW-Authenticate` a security guarantee?**

**Follow-up answer:** It advertises a scheme; it does not prove that the scheme is secure. Basic authentication over plain HTTP, for example, exposes credentials. The transport and token-handling practices determine whether the authentication is safe.

**20. Why can a `200 OK` response still be an error for the application?**

HTTP status codes describe the protocol-level outcome, not the business outcome. An API might return `200` with an error object in the body, or an application might treat a successful response as proof of payment when the payment provider declined the transaction. Well-designed APIs use appropriate status codes and a consistent error schema, but clients should not assume that the transport status equals business success.

**21. Why can a browser cache a response that was not explicitly marked cacheable?**

Browsers may apply heuristic caching to responses that lack explicit freshness information, based on headers such as `Last-Modified`. Heuristics are not a guarantee; the response may be revalidated or evicted. In APIs, explicit `Cache-Control` headers are usually preferable because they make the intended behavior clear to browsers and intermediaries.

**Follow-up:** Is heuristic caching dangerous?**

**Follow-up answer:** It can be, especially for responses containing personal data or rapidly changing content. A response that is accidentally cached may be served to another user or shown stale. Explicit `no-store` or `private` directives reduce that risk.

**22. What is the difference between `ETag` and `Last-Modified`?**

`ETag` is an opaque validator for a specific representation of a resource; it can change whenever the content changes, even within the same second. `Last-Modified` is a timestamp and typically has second-level granularity. A client can use either for conditional requests; `ETag` is often more precise, while `Last-Modified` can be more human-readable.

**Follow-up:** Can an `ETag` be used for concurrency control?**

**Follow-up answer:** Yes, via `If-Match`. A client can update a resource only if its current ETag matches the one it read. This is a form of optimistic concurrency at the HTTP layer, distinct from database version columns but conceptually similar.

**23. Why does `401 Unauthorized` have a misleading name?**

The status code is about authentication, not authorization. A `401` response means the request lacks valid authentication credentials; it does not necessarily mean the authenticated user is forbidden. The historical name has caused confusion for decades, but changing it would break compatibility. The `WWW-Authenticate` header clarifies the authentication challenge.

**Follow-up:** What should a client do when it receives `401`?**

**Follow-up answer:** It should check whether it has a valid credential, refresh or reacquire one if appropriate, and retry the request. It should not assume that adding any credential will succeed; the server may still return `403` after authentication.

**24. Why can a `304 Not Modified` response improve performance?**

A conditional request lets the client ask whether the cached representation is still valid. If the server returns `304`, the client reuses its cached body instead of downloading it again. This saves bandwidth and server work, especially for static assets. The round trip still occurs, so the benefit depends on cache freshness and network latency.

**Follow-up:** Does a `304` response include a body?**

**Follow-up answer:** No. A `304` response has no message body; it contains headers that update the cached representation's metadata. The client uses the cached body associated with the validator.

**25. Why can a CDN serve a cached response after a deployment?**

A CDN caches responses according to headers and cache keys. If the new deployment changes content but the URL and cache headers remain the same, the edge may continue serving the old object until its TTL expires or the cache is invalidated. Versioned asset URLs, appropriate `Cache-Control` headers, and explicit invalidation reduce this problem. The origin being updated does not automatically update every edge cache.
