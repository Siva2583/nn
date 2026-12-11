# Chapter 5 — Deadlocks

A deadlock is a state where each participant waits for a resource held by another participant in the same set. Nothing is wrong with any individual thread; the cycle is the bug.

## The mechanism

Four conditions must hold **simultaneously**: **mutual exclusion** (a resource is held by one user at a time), **hold and wait** (a thread holds one resource while waiting for another), **no preemption** (resources cannot be forcibly taken), and **circular wait** (a cycle of dependencies). Break any one and deadlock becomes impossible. That framing is the whole of deadlock prevention.

**Prevention** attacks a condition structurally. Requiring all resources to be requested at once eliminates hold-and-wait. Ordering resources by a global numbering eliminates circular wait — the cheapest and most common fix. Making resources preemptible (rollback of locks) is rarely practical for memory but natural for databases.

**Avoidance** keeps the system in states where completion is still possible. The classic algorithm is the **Banker's algorithm**: each process declares its maximum future claim; the kernel grants a request only if some ordering of remaining processes can finish. It requires known maxima, which real systems rarely have, so it is mostly a teaching tool.

**Detection** lets deadlock happen and then finds it. The kernel or database builds a **wait-for graph** — an edge from A to B when A waits for a resource held by B — and searches for a cycle. Detection is usually periodic, which means a deadlock can persist between checks.

**Recovery** has three options: abort one participant (cheap, but loses work), preempt a resource (roll back a transaction or force a thread to release), or let the victim retry later. Choosing the victim by cost — least work lost, fewest locks held — minimizes damage.

## Where it breaks

Timeouts are the pragmatic answer in production: they convert an unbounded wait into a bounded one, at the cost of aborting transactions that were not actually deadlocked. Databases also reduce deadlock probability structurally: shorter transactions, consistent lock ordering, and MVCC, which lets readers avoid taking shared locks on data being written. But MVCC does not eliminate write–write conflicts; two transactions updating the same row still contend.

## Interview answer

"Deadlock requires four conditions at once: mutual exclusion, hold and wait, no preemption, and circular wait. Prevention breaks a condition — resource ordering is the practical version. Avoidance, as in the Banker's algorithm, requires knowing maximum claims and only grants requests that leave a safe completion path. Detection builds a wait-for graph and looks for cycles; recovery then aborts or preempts a victim. In databases, the same logic appears as lock ordering, deadlock detection with victim selection, and timeout-based abort as a backstop."

## Traps

- **"Deadlock and starvation are the same."** Starvation is indefinite postponement without a cycle; deadlock is a structural cycle where nobody can proceed.
- **"More timeouts fix deadlock."** Timeouts bound the damage; they do not prevent the cycle, and they can abort healthy transactions.
- **"The Banker's algorithm is used in production."** It is rarely used because maximum claims are impractical to declare; it is a model of safe-state reasoning.

## Key terms

- **Safe state** — a state from which some completion order exists.
- **Wait-for graph** — directed graph of "waits for" relationships; a cycle means deadlock.
- **Victim selection** — choosing which transaction or thread to abort.
- **Preemption** — forcibly taking a resource, usually requiring rollback.

## Questions

**1. Which of the four conditions does resource ordering break?** — Circular wait: if every thread acquires resources in a global order, no cycle can form.

*Follow-up:* Does ordering also prevent hold-and-wait? — No; a thread can still hold one resource and wait for another, but the wait can never close a cycle.

**2. How would you detect deadlock without a wait-for graph?** — Track lock acquisition order and abort on potential cycles, or use timeouts as a heuristic. Both are approximations of detection.

*Follow-up:* What is the cost of timeouts? — False positives: transactions aborted that were merely slow.

**3. Why can a deadlock exist in a system using MVCC?** — MVCC removes read–write conflicts, but two writers updating the same row still need exclusive access; a cycle among write locks is still possible.

*Follow-up:* What does MVCC change? — Readers no longer block writers, which removes a large class of lock cycles.

**4. What is the safest recovery action?** — Abort the transaction with the least completed work, because it loses the least and releases locks quickly.

*Follow-up:* Why not always abort the newest transaction? — It may have done the most work; cost-based victim selection is better.

**5. How does a single-threaded event loop avoid deadlock?** — It never blocks while holding a lock; operations are queued and executed in order, so cycles of waiting cannot form.

*Follow-up:* What is the trade-off? — Long-running work blocks the loop, so heavy computation must be moved off the event thread.