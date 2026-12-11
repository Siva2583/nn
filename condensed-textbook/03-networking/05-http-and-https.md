# Chapter 5 — HTTP and TLS

HTTP is a stateless request–response protocol with a precise vocabulary of methods, status codes, and headers. TLS adds a confidential, authenticated channel underneath it. Most backend interview questions in this area test whether you know which layer guarantees what.

## The mechanism

**Methods** carry semantics. `GET` and `HEAD` are safe: they should not change server state. `PUT` and `DELETE` are intended to be idempotent — repeating them leaves the same outcome. `POST` is neither safe nor idempotent by default; it submits data, often creating a new resource. `PATCH` applies a partial modification and is idempotent only if the patch operation itself is.

**Status codes** are grouped by class: 1xx informational, 2xx success, 3xx redirection, 4xx client error, 5xx server error. Within 4xx, `401` means authentication is required or failed, while `403` means the request is understood but forbidden — the distinction is whether credentials would change the outcome.

**Headers** carry metadata: content type, caching directives, conditional validators, authentication, cookies. **Caching** is negotiated with validators: `ETag` for content-based identity, `Last-Modified` for time-based, and conditional requests (`If-None-Match`) that let a server answer `304` without a body.

**HTTP versions** changed transport behavior rather than semantics. HTTP/1.1 added persistent connections and pipelining; HTTP/2 added binary framing and multiplexed streams over one connection, removing application-level head-of-line blocking; HTTP/3 moves streams onto QUIC over UDP, which removes TCP's transport-level blocking as well.

**TLS** provides confidentiality, integrity, and authentication. The handshake negotiates parameters, exchanges keys, and validates the server certificate against a trusted chain. After the handshake, records are encrypted and authenticated; the client verifies that the certificate matches the hostname, which is why certificate errors are security failures rather than cosmetic ones.

## Where it breaks

HTTP/2 does not eliminate head-of-line blocking: a lost TCP segment still stalls the shared byte stream. Idempotency is semantic, not enforced: a server may implement `DELETE` non-idempotently, and clients cannot detect it from the status code alone. And `200 OK` is not proof of business success — an API may return an error object in the body.

## Interview answer

"HTTP is a stateless, request–response protocol whose semantics live in methods, status codes, and headers. Safe methods do not change state; idempotent methods produce the same intended effect when repeated. Status classes tell clients whether to retry, authenticate, or fix the request. Versions changed framing and multiplexing, not semantics: HTTP/1.1 persistent connections, HTTP/2 streams, HTTP/3 over QUIC. TLS sits beneath HTTP and provides encryption, integrity, and server authentication through a certificate chain validated by the client; the handshake establishes keys, and records are protected thereafter."

## Traps

- **"HTTP/2 removes head-of-line blocking."** It removes application-level blocking; TCP-level loss still stalls the connection.
- **"`401` means forbidden."** It means unauthenticated; `403` is forbidden.
- **"A `200` means the operation succeeded."** The status describes the HTTP exchange, not the business outcome.

## Key terms

- **Safe method** — should not change state.
- **Idempotent method** — repeated identical requests have the same intended effect.
- **Validator** — `ETag` or `Last-Modified`, used for conditional requests.
- **Certificate chain** — leaf → intermediates → trusted root.

## Questions

**1. Why is `POST` not idempotent by default?** — It typically creates a new resource or triggers a workflow; repeating it repeats the effect.

*Follow-up:* Can a `POST` endpoint be made idempotent? — Yes, with an idempotency key; the method semantics allow it, the default does not guarantee it.

**2. What does a `304` response contain?** — No body; headers that update the cached representation's metadata.

*Follow-up:* Why is it useful? — It saves bandwidth while preserving the client's cached copy.

**3. Why does a certificate error appear even when the network is fine?** — Validation depends on trust anchors, hostname matching, and clock accuracy; any mismatch fails the handshake.

*Follow-up:* What should a client do? — Fail closed; bypassing validation defeats the purpose of TLS.

**4. How does HTTP/3 change failure behavior?** — Streams are independent over QUIC, so loss in one stream does not block others the way TCP loss blocks all streams.

*Follow-up:* What remains shared? — Congestion control and the underlying path.