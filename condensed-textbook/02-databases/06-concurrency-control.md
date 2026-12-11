# Chapter 6 — Isolation and Concurrency Control

Concurrency control decides which interleavings of transactions are legal. The SQL standard defines four isolation levels; real engines implement them with locking, timestamps, or multi-version storage, and the differences matter in production.

## The mechanism

Three anomalies define the space. A **dirty read** sees another transaction's uncommitted write. A **non-repeatable read** sees the same row change between two reads in one transaction. A **phantom** sees new rows appear that match a predicate used earlier. The SQL levels prohibit progressively more:

| Level | Dirty read | Non-repeatable read | Phantom |
| --- | --- | --- | --- |
| Read uncommitted | Possible | Possible | Possible |
| Read committed | Prevented | Possible | Possible |
| Repeatable read | Prevented | Prevented | Possible (standard) |
| Serializable | Prevented | Prevented | Prevented |

The standard's "repeatable read" permits phantoms, which is why implementations differ: PostgreSQL's repeatable read is snapshot isolation and does prevent phantoms in most cases, while MySQL's InnoDB repeatable read uses next-key locks and behaves differently again.

**Locking** enforces isolation by holding locks until the transaction ends (two-phase locking). **MVCC** instead keeps multiple versions of each row: readers see a snapshot, writers create new versions, and conflicts are detected at commit. MVCC gives excellent read concurrency but requires garbage collection of old versions and careful handling of write skew.

**Pessimistic control** locks first and waits; **optimistic control** proceeds and validates at commit, aborting and retrying on conflict. Optimistic works well when conflicts are rare and transactions are short; pessimistic is better when contention is predictable and retries would be costly.

## Where it breaks

Serialization failures look like bugs: "transaction aborted due to serialization failure" is expected under snapshot isolation when two transactions update overlapping data. Applications must retry the whole transaction, not just the statement. Deadlocks are another manifestation — detected and resolved by aborting a victim. And long-running read transactions in MVCC systems hold back version cleanup, increasing memory pressure and slowing vacuum-like maintenance.

## Interview answer

"Isolation levels trade consistency against concurrency. Read committed prevents dirty reads but allows values to change between reads; repeatable read typically gives a stable snapshot; serializable guarantees an equivalent serial order and may abort transactions that cannot satisfy it. Engines implement this with locks, multi-version snapshots, or both. MVCC lets readers and writers proceed without blocking each other, at the cost of version retention and commit-time conflict detection. The practical consequence is that applications must handle serialization failures by retrying the entire transaction, and must keep transactions short to limit lock and version pressure."

## Traps

- **"Repeatable read means serializable."** In the standard it does not; phantom reads remain possible.
- **"Snapshot isolation prevents all anomalies."** It permits write skew unless a predicate lock or serializable level is used.
- **"Aborts are errors."** A serialization failure is a correct outcome of a concurrency-control decision, not a defect.

## Key terms

- **Dirty read** — observing uncommitted data.
- **Phantom read** — observing rows that match a previously evaluated predicate.
- **Snapshot isolation** — each transaction reads a consistent version as of start.
- **Write skew** — two transactions read overlapping data and write disjoint rows, breaking an invariant.

## Questions

**1. Two transactions read the same two rows and each updates a different one. Can that break an invariant?** — Yes: write skew. A classic example is two doctors both on call; each checks that the other is on call and goes off duty, leaving nobody.

*Follow-up:* What prevents it? — Serializable isolation, or an explicit lock on a shared row representing the invariant.

**2. Why does MVCC need cleanup?** — Old versions remain needed for snapshots of ongoing transactions; once no reader needs them, they must be reclaimed.

*Follow-up:* What happens if cleanup lags? — Table bloat and memory growth.

**3. When is optimistic concurrency preferable to locking?** — When conflicts are rare, transactions are short, and retry cost is lower than lock-wait cost.

*Follow-up:* How do you detect a conflict? — A version check at commit, or serializable validation.

**4. What is a serialization failure?** — The engine's determination that the transaction's interleaving cannot be serialized, so it aborts and expects a retry.

*Follow-up:* Should the application surface it to the user? — Usually not; retry transparently, with a bounded attempt count.

**5. Why do long read-only transactions hurt?** — They keep snapshots alive, preventing version cleanup and increasing memory use.