# Chapter 9 — Database Scenario Review

Ten incidents that recur in production. Each is framed as symptom, mechanism, evidence, and resolution.

## 1. Two customers buy the last item

**Symptom:** stock goes negative; two confirmations for one unit.

**Mechanism:** read-then-write without a constraint. Both transactions read `stock = 1`, both decrement, both commit.

**Evidence:** row history; transaction timing; absence of a uniqueness or conditional update.

**Resolution:** a single conditional `UPDATE ... WHERE stock >= qty` and check the affected row count; or `SELECT ... FOR UPDATE` inside a transaction. The second approach is simpler to reason about but holds locks longer.

## 2. Duplicate payment after a timeout

**Symptom:** the client retries after a timeout; two charges appear.

**Mechanism:** the request was committed but the response was lost, so the retry is indistinguishable from a new payment.

**Evidence:** payment provider logs; two distinct transaction IDs with the same order reference.

**Resolution:** an idempotency key stored uniquely, with the provider-side result cached; retries return the original outcome.

## 3. A query is slow despite an index

**Symptom:** an indexed predicate takes seconds.

**Mechanism:** the predicate wraps the column (`lower(name) = ...`), the leading wildcard defeats prefix search, or the estimate is wrong and the planner chooses a scan.

**Evidence:** `EXPLAIN ANALYZE`; comparison of estimated and actual rows; index definition.

**Resolution:** an expression index, a normalized column, or fresh statistics; sometimes a different index ordering.

## 4. Money moves inconsistently between accounts

**Symptom:** debits and credits do not balance after a failure.

**Mechanism:** two separate updates without a single transaction; a crash between them leaves half-applied.

**Evidence:** logs showing a committed debit with no matching credit.

**Resolution:** one transaction with both updates, plus a transfer record; recovery then either sees both or neither.

## 5. Inventory is oversold during a flash sale

**Symptom:** reservations exceed stock; cancellations do not restore promptly.

**Mechanism:** reservation and decrement are separate steps; reservations expire asynchronously.

**Evidence:** reservation table versus stock table; expiry job timing.

**Resolution:** reserve with a conditional decrement in the same transaction, and release explicitly on expiry or cancellation.

## 6. A report reads inconsistent data

**Symptom:** totals across tables do not reconcile within one report run.

**Mechanism:** each query runs under a different snapshot, so rows change between statements.

**Evidence:** per-statement timestamps; row counts differing from expectations.

**Resolution:** run the report in a repeatable-read or serializable transaction, or accept a documented as-of timestamp.

## 7. A migration locks a large table

**Symptom:** writes block for minutes during a deploy.

**Mechanism:** an `ALTER TABLE` that rewrites the table or takes a metadata lock incompatible with writes.

**Evidence:** lock waits; DDL duration; engine documentation for the specific operation.

**Resolution:** expand-and-contract — add nullable columns, backfill in batches, switch reads, drop the old path later.

## 8. A read replica returns old data

**Symptom:** a page shows pre-update values; the write was acknowledged.

**Mechanism:** asynchronous replication lag.

**Evidence:** replica lag metrics; timestamps on the row.

**Resolution:** route read-after-write for that session to the leader, or accept and surface the staleness.

## 9. A deadlock aborts one transaction

**Symptom:** an intermittent "deadlock detected" error under concurrency.

**Mechanism:** two transactions acquire locks in opposite orders.

**Evidence:** deadlock graph from the engine; lock ordering in code.

**Resolution:** enforce a global lock order, shorten transactions, and retry the victim with a bounded attempt count.

## 10. A connection pool runs dry

**Symptom:** requests wait for connections; timeouts appear while CPU is idle.

**Mechanism:** connections held during slow external calls or long transactions.

**Evidence:** pool metrics (borrowed, idle, wait time); query duration distribution.

**Resolution:** shorten transaction scope, move external calls outside the transaction, and size the pool from measured concurrency.

## Closing note

In every case the fix is a boundary decision: where atomicity begins and ends, which replica answers which read, how long a lock is held. Naming the boundary is usually more valuable than naming the setting.