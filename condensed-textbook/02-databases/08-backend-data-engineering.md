# Chapter 8 — Backend Data Engineering

The database is only half the system; the other half is the code that talks to it. Most production incidents in this area come from invisible query patterns and transaction boundaries, not from bad SQL.

## The mechanism

**JDBC** is the low-level API: a `Connection` from the pool, a `PreparedStatement` with bound parameters, a `ResultSet`. Parameter binding prevents SQL injection and lets the engine reuse plans. **JPA/Hibernate** adds a persistence context: entities are tracked, changes are flushed at commit, and queries are translated to SQL. The abstraction is real, but it does not remove the need to know what the generated SQL does.

**The N+1 problem** is the classic trap: loading N parents, then issuing one query per parent for its children, produces N+1 round trips. It is invisible in development with small data and devastating in production. Fixes include fetch joins, batch fetching, or a second query that loads all children at once.

**`@Transactional`** defines the boundary: methods annotated with it run in one transaction, and exceptions trigger rollback by default. Propagation matters — `REQUIRED` joins an existing transaction, `REQUIRES_NEW` suspends it. The trap is self-invocation: calling an annotated method from within the same class bypasses the proxy, so the annotation silently does nothing.

**Optimistic locking with `@Version`** adds a version column; the update fails if another transaction changed the row first. It avoids long lock waits but produces retryable conflicts. **Pessimistic locking** (`SELECT ... FOR UPDATE`) blocks other writers and is appropriate when conflicts are likely and waiting is cheaper than retrying.

**Idempotency** protects against duplicate delivery: a client-supplied key stored uniquely means a retried request returns the original result instead of creating a second order. The **outbox pattern** solves dual-write: the business change and the event to publish are written in one transaction, and a relay publishes from the outbox.

## Where it breaks

The persistence context can hold a reference to an entity after the request ends, retaining memory. Lazy loading inside a transaction boundary is fine; lazy loading after the connection closes throws. Batch inserts without batching configured produce one statement per row. And a transaction that spans an external HTTP call holds locks for the duration of the network round trip — usually the root cause of a throughput collapse under load.

## Interview answer

"The backend layer decides where transaction boundaries sit and how queries are issued. JDBC gives explicit control over connections and statements; an ORM adds a persistence context that tracks entity changes and translates queries, at the cost of generated SQL I must still understand. The N+1 problem is the signature ORM pitfall: one query per parent instead of a batch. Transaction annotations define boundaries, but they only apply through the proxy, so self-invocation bypasses them. Optimistic locking with a version column avoids lock contention at the cost of retries; idempotency keys make retries safe. The outbox pattern keeps database writes and event publication consistent without a distributed transaction."

## Traps

- **"The ORM generates efficient SQL."** It generates *correct* SQL; efficiency depends on the mapping and the query.
- **"`@Transactional` on any method works."** It fails on self-invocation and on non-public methods in some configurations.
- **"Retrying a failed request is harmless."** Without idempotency, a retry can double-charge or double-create.

## Key terms

- **Persistence context** — the set of managed entities tracked by Hibernate.
- **N+1 query** — one query per item plus the initial query.
- **Propagation** — how a transaction annotation behaves when nested.
- **Optimistic locking** — version-based conflict detection at write time.
- **Outbox** — a table used to publish events reliably after a commit.

## Questions

**1. How would you detect an N+1 query in production?** — Enable SQL logging and count statements per request, or inspect slow-query logs for repeated identical statements.

*Follow-up:* What is the cheapest fix? — A single batched query (`WHERE parent_id IN (...)`) or a fetch join, depending on cardinality.

**2. Why does self-invocation break `@Transactional`?** — Spring applies the annotation through a proxy; an internal call never passes through the proxy.

*Follow-up:* What are the workarounds? — Inject the bean and call through it, or move the transactional method to another bean.

**3. When would you choose pessimistic locking over optimistic?** — When conflicts are frequent and waiting is cheaper than aborting and retrying, or when the invariant must be enforced atomically.

*Follow-up:* What is the cost? — Blocking and potential deadlock; throughput drops under contention.

**4. How does an idempotency key prevent double payment?** — The unique constraint rejects the second insert, and the handler returns the stored result for the first.

*Follow-up:* What must be stored alongside it? — The response, so a retry can be answered without re-executing the side effect.