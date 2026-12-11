# Chapter 5 — Transactions and ACID

A transaction is the unit that makes a change appear atomic: either all of it happened or none of it did. The four ACID properties describe what users are entitled to assume, and each one is implemented by a different mechanism.

## The mechanism

**Atomicity** means partial failure is invisible. If a transaction inserts an order and then fails before inserting its lines, the rollback removes the partial state. Implementations achieve this with a log: undo records describe how to reverse changes, and recovery replays them after a crash.

**Consistency** means the database moves from one valid state to another — constraints still hold. This is a property of the schema and the transaction's logic together; the engine enforces constraints but cannot invent the business invariant that "an order's total equals the sum of its lines."

**Isolation** means concurrent transactions do not observe each other's intermediate states. Isolation is the property most often relaxed in practice, because full serializability is expensive.

**Durability** means a committed change survives a crash. The standard mechanism is **write-ahead logging**: the log record describing a change is written and flushed to stable storage *before* the data page is. After a crash, recovery replays committed log records and discards uncommitted ones.

Commit is therefore a two-phase act: the commit record enters the log, the log is flushed, and only then is the transaction reported as committed. Rollback uses the same log in reverse.

## Where it breaks

Atomicity across systems is the hard case: a database commit and an external API call cannot share a transaction. The usual pattern is to commit the database change and record an outbox event in the same transaction, then deliver it asynchronously — accepting at-least-once delivery and making handlers idempotent. A second failure mode is long transactions: they hold locks, bloat the undo history, and increase contention. A third is assuming isolation levels are stronger than they are; many engines default to read committed, where phantoms and non-repeatable reads are possible.

## Interview answer

"A transaction groups changes so they commit or roll back as a unit. Atomicity is implemented with a log: undo records let recovery reverse uncommitted work, and the engine guarantees partial writes are never visible. Durability comes from writing the log to stable storage before the data page — write-ahead logging — so a committed transaction survives a crash. Isolation is the concurrency guarantee, and its strength is a tunable choice rather than a universal default. Consistency is the invariant the schema and the transaction logic together preserve; the database enforces constraints but cannot infer business rules."

## Traps

- **"Committed means written to disk."** It means logged durably; the data page may still be in memory and will be written later.
- **"ACID guarantees business correctness."** It guarantees the transaction's atomicity and isolation, not that your logic is right.
- **"Rollback is free."** Undo work and lock release take time, and long transactions amplify both.

## Key terms

- **WAL** — write-ahead log; the durable record of changes.
- **Commit record** — the log entry that marks a transaction durable.
- **Undo / redo** — log information used to reverse or reapply changes.
- **Savepoint** — a named point inside a transaction allowing partial rollback.

## Questions

**1. Why must the log be flushed before the commit returns?** — Otherwise a crash after acknowledgement could lose the commit, violating durability.

*Follow-up:* Can the commit return before the data page is written? — Yes; the log is sufficient for recovery, and the page can be written later.

**2. What does rollback do to locks?** — Releases them; other transactions may then proceed, which is why rollback can be expensive under contention.

*Follow-up:* What about savepoints? — They allow partial rollback without ending the transaction.

**3. How would you make a payment idempotent?** — An idempotency key stored uniquely, with the response cached for retries.

*Follow-up:* Why not rely on "the request failed, so it did not apply"? — A timeout does not prove absence of effect; the server may have committed.

**4. What is the difference between atomicity and isolation?** — Atomicity concerns one transaction's all-or-nothing behavior; isolation concerns how concurrent transactions interleave.

*Follow-up:* Can a transaction be atomic but not isolated? — Yes, if isolation is relaxed; its effects may be visible partially to others.