# Chapter 4 — Synchronization

Concurrency bugs are not random; they are the predictable consequence of shared mutable state plus an interleaving nobody considered. Synchronization exists to make that interleaving irrelevant.

## The mechanism

A **critical section** is a code region that accesses shared state and must not be executed by two threads at once. Three properties define a correct solution: **mutual exclusion** (at most one thread inside), **progress** (a thread waiting to enter is not blocked by threads that do not want the lock), and **bounded waiting** (a thread cannot wait forever).

A **mutex** provides mutual exclusion and ownership: only the thread that locked it may unlock it. A **binary semaphore** can do the same job but does not record ownership, which makes it easier to misuse. A **counting semaphore** generalizes the idea to a pool of resources — N permits for N connections — and coordinates producer and consumer.

Condition variables solve a different problem: waiting for a *predicate* to become true. The rule that catches most people is **wait on a condition variable must re-check the predicate in a loop**, because another thread can change it between the check and the wait, and because wake-ups can be spurious. Signaling while holding the lock is the usual pattern; waiting releases the lock atomically so another thread can make the predicate true.

A **monitor** packages the lock and the condition variables so they are used together, which is why languages expose `synchronized` plus `wait`/`notify`. The producer–consumer bounded buffer is the canonical example: producers wait when full, consumers wait when empty, and each signals the other after modifying the queue.

**Readers–writers** and **dining philosophers** illustrate design choices rather than new primitives. Readers can share, so a readers-preference solution starves writers and vice versa; a writer-preference or fair-queue solution avoids both. Philosophers show that naive "pick up left, then right" deadlocks — the standard fix is to break symmetry, either by ordering the forks or by allowing one philosopher to pick up the second fork only after the first.

## Where it breaks

Locks are correct only if every path respects them. A missed lock on an error path, a lock released in a different order than acquired, or a lock held across a network call turns a performance problem into a deadlock. Lock granularity is a trade-off: coarse locks are simple and safe but serialize; fine-grained locks scale better but multiply deadlock and overhead risk. Java's `synchronized` also provides happens-before ordering, which matters for visibility — not just exclusion.

## Interview answer

"Synchronization protects shared state by making interleavings irrelevant. A mutex guarantees mutual exclusion with ownership; a semaphore generalizes to resource counting; condition variables let threads wait for a predicate, and the predicate must always be re-checked in a loop. The classic bounded buffer shows why: producers wait when full and consumers wait when empty, and each signals the other. The failure modes are equally instructive — deadlock from inconsistent lock ordering, starvation from unfair policies, and visibility bugs when synchronization is missing entirely, since without happens-before edges the compiler or CPU may reorder accesses."

## Traps

- **"Volatile makes a compound operation atomic."** `volatile` gives visibility and ordering for one access; `count++` is still read-modify-write and needs a lock or an atomic.
- **"Locks prevent all races."** They prevent races only on paths that take the lock; an unprotected fast path defeats them.
- **"More locks means more safety."** It usually means more deadlock surface.

## Key terms

- **Mutual exclusion** — at most one thread in the critical section.
- **Condition variable** — a wait/notify primitive tied to a predicate.
- **Monitor** — lock plus condition variables bundled with scoped access.
- **Happens-before** — the ordering guarantee that makes a write visible to a later reader.
- **Lock ordering** — a global acquisition order used to prevent deadlock.

## Questions

**1. Why must `wait()` be inside a `while` loop?** — Because wake-ups can be spurious and the predicate can change again before the waiting thread reacquires the lock. The loop re-validates before proceeding.

*Follow-up:* What does `notify()` actually do? — It moves one waiting thread to the runnable queue; it does not transfer the lock or guarantee the predicate holds.

**2. What is the difference between a mutex and a binary semaphore?** — A mutex records ownership and is released by the locker; a binary semaphore is just a one-permit counter and can be signaled by a different thread.

*Follow-up:* Why does that matter? — Ownership catches accidental release by the wrong thread; semaphores are appropriate for signaling, not for protecting a data structure.

**3. Give an example of a check-then-act race.** — `if (!map.containsKey(k)) map.put(k, v)` — two threads can both observe absence and both insert, losing one update.

*Follow-up:* How do you fix it? — Use an atomic `putIfAbsent`, or hold the lock across check and act.

**4. Why can the readers–writers problem starve writers?** — If readers keep arriving and are admitted while writers wait, a reader-preference policy never lets the writer in.

*Follow-up:* What is the standard remedy? — Writer-preference or a fair queue that admits waiting writers before new readers.

**5. How does Java's `synchronized` differ from `ReentrantLock`?** — `synchronized` is intrinsic and simpler; `ReentrantLock` adds try-lock, timed acquisition, interruptible waiting, and explicit unlock in `finally`.

*Follow-up:* When would you choose the latter? — When you need non-blocking attempts or fairness control, or when the lock must be released from a different method.