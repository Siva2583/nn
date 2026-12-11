# Chapter 4 — Process Synchronization and Classic Problems

## 4.1 Race conditions: when interleaving changes the answer

A **race condition** occurs when the correctness of a result depends on the relative timing of operations that access shared mutable state. The term does not require malicious intent; an ordinary multithreaded program can produce a race simply because two threads read and write the same variable at overlapping times.

Consider a simple counter:

```java
int counter = 0;

public void increment() {
    counter = counter + 1;
}
```

The statement looks atomic, but it is usually three machine-level steps: load the value of `counter`, add one, store the result. Suppose two threads both read `0`. Thread A computes `1`; thread B also computes `1`. Both store `1`, and the final value is `1` rather than `2`. One increment has been lost. The outcome depends on the interleaving, which is exactly what a race condition means.

A race can also produce a **torn read** or a **stale read**. If one thread writes a large object while another reads it field by field, the reader may observe a mixture of old and new values. On a multicore system, a write may not be immediately visible to another core's cache without appropriate synchronization. The Java Memory Model defines the visibility guarantees that Java programs can rely on; in C and C++, the language memory model and atomic operations play the analogous role.

### Race conditions are not always "two writers"

A race can involve one writer and one reader. For example, a background thread updates a configuration object while a request thread reads it. Even if the reader never writes, it may see a partially updated object or an old value. A race can also involve two operations that are individually safe but unsafe in combination: checking whether a queue is empty and then adding an item, for instance, can fail if another thread removes the item between the check and the add.

### Why "it worked in testing" is not evidence

Race conditions are often timing-dependent. A test may pass because the scheduler happened to interleave operations favorably, or because the test ran on a single core. Adding logging, changing optimization levels, or running under load can expose the bug. A program that appears correct under a debugger may fail in production, and vice versa. This is why synchronization must be designed from invariants rather than inferred from observed behavior.

## 4.2 The critical-section problem

A **critical section** is a region of code that accesses shared state and must not be executed concurrently by more than one thread. The challenge is to enforce that restriction without turning the whole program into a single-threaded bottleneck.

A correct solution to the critical-section problem must satisfy three conditions:

1. **Mutual exclusion.** At most one thread can be inside its critical section at a time.
2. **Progress.** If no thread is in the critical section and some thread wants to enter, one of the waiting threads must be able to enter in a reasonable time. The system cannot remain stuck because a thread outside the critical section refuses to release a turn.
3. **Bounded waiting.** There is a limit on how many times other threads can enter before a waiting thread gets a turn. A solution that lets one thread repeatedly barge ahead is not fair, even if mutual exclusion holds.

These conditions are easy to state and subtle to implement. A naive lock based on a shared boolean flag can fail one of them. A hardware-supported atomic instruction or a well-tested library primitive is usually safer than writing your own lock.

### A naive attempt and why it fails

Consider a shared flag `locked`:

```java
boolean locked = false;

void enter() {
    while (locked) { }
    locked = true;
}

void leave() {
    locked = false;
}
```

This looks like a lock, but the check-then-set sequence is not atomic. Two threads can both observe `locked == false` before either sets it, and both enter the critical section. The problem is not the boolean; it is the gap between reading and writing it. Hardware support or a higher-level primitive is needed to close that gap.

## 4.3 Atomicity and compare-and-swap

An **atomic operation** appears indivisible to other threads: no other thread can observe it halfway through. Atomic operations are the building blocks of synchronization. Examples include atomic increments, compare-and-swap (CAS), and hardware-supported test-and-set.

A **compare-and-swap** operation takes three values: a memory location, an expected old value, and a new value. It atomically checks whether the location still contains the expected value; if it does, it replaces it with the new value and returns success. If it does not, it leaves the location unchanged and returns failure. A CAS loop repeatedly reads a value, computes an update, and attempts the CAS; if another thread changed the location in the meantime, the loop retries with the new value.

CAS is powerful because it enables lock-free algorithms. It is also subtle: ABA problems, starvation, and memory-ordering issues can make hand-written CAS code difficult. In application code, high-level primitives are usually preferable unless there is a measured reason to go lower.

### Atomicity is not the same as visibility

An atomic operation prevents another thread from observing a half-completed update, but it does not automatically solve every visibility problem. The language memory model determines when a write becomes visible to another thread and whether operations can be reordered. In Java, `synchronized`, `volatile`, and atomic classes provide the necessary ordering guarantees; a plain variable accessed by multiple threads without a happens-before relationship may remain stale in a thread's view. "Atomic" and "synchronized" overlap, but they are not interchangeable terms.

## 4.4 Mutexes

A **mutex** (short for mutual exclusion) is a lock that provides exclusive access to a shared resource. A thread locks the mutex before entering the critical section and unlocks it afterward. While one thread holds the lock, other threads that attempt to lock it block or are forced to wait.

A mutex typically has **ownership**: the thread that locked it is the thread that must unlock it. This ownership model helps prevent accidental release by the wrong thread and supports priority inheritance in some systems. A mutex is usually binary in the sense that it has two states — locked and unlocked — although implementations may use additional states for robustness, such as recursive locking or error checking.

### What happens when a thread blocks on a mutex?

If a thread calls `lock()` while another thread holds the mutex, the operating system or runtime can put the waiting thread to sleep. When the holder unlocks, the kernel or runtime wakes one of the waiters. This avoids busy waiting, but it also introduces scheduling latency. A thread that repeatedly acquires and releases a lock for a very short critical section may sometimes spin briefly before sleeping, depending on the implementation; the details are performance tuning, not a change in the logical contract.

### Mutexes do not protect data by themselves

A mutex protects a critical section only if every thread follows the same protocol. If one thread locks the mutex and another accesses the shared data without locking, mutual exclusion is broken. Synchronization is a convention plus a runtime mechanism; the runtime cannot infer which data you intended to protect. This is why code review, encapsulation, and clear ownership matter.

## 4.5 Semaphores

A **semaphore** is an integer counter combined with two atomic operations:

- **Wait** (often called `P` or `acquire`): decrement the counter if it is positive; otherwise wait until it becomes positive.
- **Signal** (often called `V` or `release`): increment the counter and wake a waiting thread if one is blocked.

A semaphore does not inherently record which thread owns it. Any thread can signal a semaphore, and a thread can signal more than once. This makes semaphores more general than mutexes, but also easier to use incorrectly.

### Binary versus counting semaphores

A **binary semaphore** has a counter restricted to 0 or 1. It can resemble a mutex, but the semantics are not identical. A mutex usually has ownership and is released by the owner; a binary semaphore has no owner and can be signaled by a different thread. That difference matters in producer-consumer patterns, where the producer signals the consumer.

A **counting semaphore** allows a counter greater than one. It is useful for managing a pool of identical resources. For example, a connection pool with ten database connections can be represented by a counting semaphore initialized to 10. A thread acquires a permit before using a connection and releases it afterward. The semaphore does not itself store the connections; it only tracks how many permits are available.

### Semaphores can encode invariants

A semaphore can represent "how many items are available" or "how many slots are free." In a bounded producer-consumer queue, one semaphore might count filled slots and another might count empty slots. The mutex protects the queue's internal pointers. This separation is elegant but requires care: the order of acquiring the mutex and semaphores matters, and a missing signal can deadlock.

> **Interview trap:** "A binary semaphore is just a mutex." They can be implemented similarly, but their contracts differ. A mutex typically enforces ownership and is unlocked by the lock holder. A binary semaphore is a signaling primitive; any thread can release it, and it does not by itself provide ownership or priority inheritance.

## 4.6 Monitors

A **monitor** is a higher-level synchronization construct that combines mutual exclusion with condition variables. In a monitor, only one thread can be active inside the monitor at a time; other threads wait to enter. The monitor also provides condition variables that threads can wait on when a condition is not yet true.

A condition variable supports operations such as `wait`, `signal`, and `broadcast`. A thread that finds a condition false calls `wait`, which atomically releases the monitor lock and sleeps. Another thread changes the condition and signals the condition variable, waking a waiter. The woken thread must reacquire the monitor lock before continuing, and it must usually re-check the condition in a loop because another thread may have changed it first.

Monitors are attractive because they encapsulate the lock with the data it protects. Instead of exposing a mutex and hoping every caller locks it, the monitor's methods are mutually exclusive by construction. Java's `synchronized` methods and `wait`/`notify` mechanism are monitor-like. The `java.util.concurrent` package provides more specialized primitives, but the monitor concept remains useful for reasoning about condition-based coordination.

### Condition variables are not counters

A condition variable is not a semaphore. It does not remember how many signals were sent. If two threads are waiting and one signal is broadcast, the behavior depends on the implementation and the loop structure. A condition variable should be paired with a predicate that describes the state the waiters are waiting for. Signaling without changing the predicate is a bug; waiting without rechecking the predicate is also a bug.

## 4.7 The producer-consumer problem

The **producer-consumer problem** has two kinds of threads: producers add items to a shared buffer, and consumers remove them. The buffer has finite capacity. The core challenges are:

- Consumers must not read from an empty buffer.
- Producers must not write into a full buffer.
- Concurrent access to the buffer's internal state must be mutually exclusive.

A classic solution uses a mutex for the buffer plus condition variables or semaphores for the two conditions. In Java, a `BlockingQueue` encapsulates this pattern. A producer calls `put`; if the queue is full, it waits. A consumer calls `take`; if the queue is empty, it waits. The queue implementation handles the locking and condition signaling internally.

### Why a plain queue is not enough

If producers and consumers share a `LinkedList` without synchronization, the internal pointers can be corrupted by concurrent modification. Even if the data structure's methods were individually thread-safe, the producer-consumer invariant — never read an empty queue, never write a full one — requires coordination. Thread safety of each operation is not the same as the correctness of the overall protocol.

### Backpressure

In a real system, the producer may be faster than the consumer. A bounded queue provides **backpressure**: the producer eventually blocks or receives a rejection when the queue is full. An unbounded queue avoids blocking the producer but can grow without limit, consuming memory and increasing latency. A production design must choose an explicit policy: block, reject, drop, sample, or apply backpressure upstream. "Just use a queue" hides a crucial design decision.

## 4.8 The readers-writers problem

The **readers-writers problem** allows multiple readers to access shared data concurrently, but requires a writer to have exclusive access. The challenge is to balance two goals:

- Readers should not be unnecessarily serialized against each other.
- Writers should not be starved by a continuous stream of readers.

A simple readers-preference solution lets new readers enter as long as no writer is waiting. That can starve a writer if readers keep arriving. A writers-preference solution prevents new readers from entering while a writer waits, which can starve readers. A fair solution uses a queue or a condition variable that tracks waiting writers and gives them a bounded chance.

The problem is not merely academic. A configuration cache, a product catalog, or a feature-flag store may be read constantly and updated occasionally. A naive read-write lock can become a bottleneck or a starvation source under sustained read load. Production systems often use copy-on-write snapshots, versioned immutable objects, or MVCC-style snapshots to avoid holding a lock for the duration of a read.

## 4.9 The dining-philosophers problem

Five philosophers sit around a table. Each needs two forks to eat, but there is one fork between each pair of philosophers. A philosopher can think without forks, but to eat, they must hold both adjacent forks. If every philosopher picks up the left fork and then waits for the right fork, all five hold one fork and wait forever. This is a classic deadlock, and it is also a synchronization-design lesson.

Several solutions exist:

- **Resource ordering.** Number the forks and have each philosopher pick up the lower-numbered fork first. This prevents the circular wait because all philosophers acquire resources in the same global order.
- **Asymmetric solution.** Let one philosopher pick up the right fork first and the others pick up the left fork first. The symmetry that created the cycle is broken.
- **Limited concurrency.** Allow at most four philosophers to sit at the table, so at least one can always eat.
- **Monitor-based coordination.** A monitor tracks the state of each philosopher and grants forks only when both are available.

The lesson generalizes: deadlocks often arise from multiple resources acquired in inconsistent orders. A global ordering discipline is a simple, robust prevention technique. Chapter 5 develops deadlock theory; the dining-philosophers example is the canonical illustration.

## 4.10 Synchronization in Java

Java provides several layers of synchronization:

- **`synchronized`** methods and blocks acquire a monitor associated with the object (or `Class` object for static methods). The lock is released automatically when the block exits, including via exceptions.
- **`wait()` and `notify()` / `notifyAll()`** are condition-variable operations that must be called while holding the monitor lock. `wait()` releases the lock and sleeps; `notify()` wakes one waiter; `notifyAll()` wakes all waiters.
- **`java.util.concurrent.locks.ReentrantLock`** provides explicit lock and unlock operations, optional fairness, interruptible locking, and condition variables.
- **`java.util.concurrent.Semaphore`** implements counting semaphores with `acquire()` and `release()`.
- **Atomic classes** such as `AtomicInteger` provide atomic read-modify-write operations without explicit locking.
- **`BlockingQueue`** implementations provide thread-safe producer-consumer queues with blocking `put` and `take`.

A common Java bug is calling `wait()` without holding the monitor lock, or using `notify()` when a condition is not actually true. Another is assuming that `notify()` is sufficient when multiple waiters have different predicates; `notifyAll()` may be required. Synchronization primitives are powerful, but their contracts are specific.

### `synchronized` and reentrancy

A `synchronized` block is reentrant: the same thread can acquire the same monitor multiple times, and the lock is released only when the outermost block exits. Reentrancy is convenient for library code that calls methods which also synchronize on the same object, but it can mask design problems if a method holds the lock while calling untrusted code. Holding a lock across a long or blocking operation increases contention and the chance of deadlock.

## 4.11 Synchronization patterns in backend services

Backend systems present synchronization problems in forms that differ from a textbook semaphore exercise:

- **Inventory counters.** Two requests may both read `stock = 1` and both decide to sell the last item. A database transaction with a conditional `UPDATE` or a unique constraint is often the right tool; an in-process mutex alone does not protect against a request handled by another server.
- **Rate limiting.** A token bucket or sliding-window counter may be shared by many request handlers. In a single process, an atomic counter or lock can suffice; across processes, the counter must live in a shared store such as Redis, and the atomicity guarantees of that store matter.
- **Connection pools.** A pool of database connections is a bounded resource. A semaphore-like permit system can limit concurrent checkouts, but the pool also needs timeouts, health checks, and release-on-error logic.
- **Cache refresh.** A cache miss can trigger many threads to recompute the same expensive value. A per-key lock or a single-flight mechanism can collapse duplicate work, but holding a global lock would serialize unrelated keys.
- **Workflow state transitions.** A payment or order state machine may need to prevent two workers from applying the same transition. A database row lock or an optimistic version check is often more appropriate than a process-local lock.

> **Important boundary:** A mutex or semaphore in one process does not coordinate with another process, let alone another server. In-process synchronization protects in-process memory. Distributed coordination requires a different mechanism, such as a database constraint, a distributed lock service, or a consensus protocol, and each of those has its own failure modes.

## 4.12 How to explain this in an interview

A strong answer might be:

> "A race condition exists when correctness depends on the interleaving of shared-memory operations. The classic fix is to protect a critical section with mutual exclusion, but the critical section has to be defined around the invariant, not around an arbitrary block of code. A mutex gives exclusive ownership; a semaphore is a counter-based signaling primitive that can also represent a number of available resources. Monitors combine a lock with condition variables, which is why Java's synchronized and wait/notify model fits producer-consumer problems. In backend systems, the same problems often move into the database, where a transaction and an appropriate constraint or row lock provide coordination across processes."

That answer shows the hierarchy of tools and avoids treating them as interchangeable.

## 4.13 Common misconceptions

**"A mutex and a semaphore are the same thing."** They can both block threads, but their contracts differ. A mutex has ownership and is typically used for mutual exclusion. A semaphore is a counter with atomic wait and signal operations and can represent multiple permits. A binary semaphore may look like a mutex, but ownership and signaling semantics are different.

**"Atomic means the operation is fast."** Atomic means indivisible, not inexpensive. An atomic operation may still involve cache-line contention or kernel involvement. Performance and correctness are separate properties.

**"Synchronization is only about writes."** Readers can race with writers and with each other if the data structure is mutated. A reader may observe a partially updated object or a stale value. Immutable data reduces the need for locks because readers can safely share a stable snapshot.

**"A lock held by one thread can be released by another thread."** That is true for some semaphores, but not for a normal mutex. Mutex ownership is part of what makes reasoning about unlock responsibility possible. Java's `ReentrantLock` enforces unlock by the owner; a semaphore does not.

**"If the code is thread-safe, any composition of thread-safe methods is safe."** Not necessarily. Check-then-act sequences can be unsafe even when each individual method is atomic. The invariant across multiple operations may require a single lock or a transactional protocol.

**"Distributed systems can use the same mutex."** A process-local mutex does not coordinate across processes or hosts. Distributed coordination requires shared state or a consensus mechanism, and it introduces new failure modes such as network partitions and clock skew.

## 4.14 Key takeaways

- A race condition is a correctness bug caused by uncontrolled interleaving of shared-memory operations.
- The critical-section problem requires mutual exclusion, progress, and bounded waiting.
- Atomicity is the foundation of synchronization; CAS is a powerful but subtle primitive.
- A mutex provides exclusive ownership; a semaphore is a counter-based signaling and resource-permit mechanism.
- Monitors combine mutual exclusion with condition variables; Java's `synchronized` and `wait`/`notify` are monitor-like.
- Producer-consumer, readers-writers, and dining-philosophers are canonical problems that map directly onto real concurrency patterns.
- In-process locks do not solve distributed coordination. Backend correctness often requires database transactions, constraints, or a shared coordination service.

---

## Chapter 4 question bank

### Basic

**1. What is a race condition?**

**Answer:** A race condition is a bug whose outcome depends on the unpredictable interleaving of operations on shared mutable state.

**Plain-English explanation:** Two threads access the same data at the same time, and the final result depends on which access happens first.

**Follow-up:** Can a race condition occur with only one thread writing?**

**Follow-up answer:** Yes. A reader can race with a writer, or two readers can observe an inconsistent intermediate state if the object is being mutated.

**2. What is a critical section?**

**Answer:** A critical section is a block of code that accesses shared state and must not be executed concurrently by more than one thread.

**Plain-English explanation:** It is the part of the program where only one person may be at the whiteboard at a time.

**Follow-up:** Is every method that touches shared data a critical section?**

**Follow-up answer:** Not necessarily. If the method is read-only and the data is immutable, concurrent readers may be safe. The critical section is defined by the invariant and the operations that can violate it.

**3. What is mutual exclusion?**

**Answer:** Mutual exclusion is the guarantee that at most one thread executes a given critical section at a time.

**Plain-English explanation:** It is the "one at a time" rule for shared resources.

**Follow-up:** Is mutual exclusion sufficient for correctness?**

**Follow-up answer:** No. The program must also make progress and avoid starvation; a design can enforce exclusion while leaving threads waiting forever or unfairly.

**4. What is a mutex?**

**Answer:** A mutex is a lock that provides exclusive access to a resource and normally records which thread owns it.

**Plain-English explanation:** It is a key that only one thread can hold at a time; the holder must unlock it.

**Follow-up:** What happens if another thread tries to lock a held mutex?**

**Follow-up answer:** It waits or blocks until the mutex is released. The exact behavior depends on the implementation; some locks offer try-lock or timed-lock variants.

**5. What is a semaphore?**

**Answer:** A semaphore is a counter with two atomic operations: wait/decrement and signal/increment, with blocking when the counter would become negative.

**Plain-English explanation:** It tracks how many permits or resources are available rather than enforcing a single owner.

**Follow-up:** How is a counting semaphore used for a connection pool?**

**Follow-up answer:** Initialize it to the pool size. Each thread acquires a permit before checking out a connection and releases the permit when returning it. The semaphore limits simultaneous checkouts.

**6. What is a binary semaphore?**

**Answer:** A binary semaphore is a semaphore whose count is restricted to 0 or 1.

**Plain-English explanation:** It can act like a one-permit gate, but it is not necessarily a mutex because it lacks ownership semantics.

**Follow-up:** Why is that distinction important?**

**Follow-up answer:** A mutex is typically unlocked by its owner; a binary semaphore can be signaled by a different thread. That difference matters in producer-consumer signaling.

**7. What is a monitor?**

**Answer:** A monitor is a synchronization construct that combines mutual exclusion with condition variables, so threads can wait for a specific condition while holding a well-defined lock.

**Plain-English explanation:** It packages the lock and the conditions that coordinated threads care about.

**Follow-up:** How does Java's `synchronized` relate to monitors?**

**Follow-up answer:** A `synchronized` block acquires an object's monitor; `wait` and `notify` provide condition-style coordination. Java's implementation is monitor-like, though not identical to every textbook monitor.

**8. What is the producer-consumer problem?**

**Answer:** It is the problem of coordinating threads that add items to a bounded buffer with threads that remove items, without reading empty data or overwriting full slots.

**Plain-English explanation:** Producers and consumers must agree on when the buffer has room and when an item is available.

**Follow-up:** What happens if the buffer is unbounded?**

**Follow-up answer:** Producers never block on capacity, but memory usage can grow without limit and latency may increase. A bounded buffer provides backpressure.

**9. What is the readers-writers problem?**

**Answer:** It is the problem of allowing multiple readers to access shared data concurrently while giving writers exclusive access.

**Plain-English explanation:** Many people can read a book at once, but someone editing it needs privacy.

**Follow-up:** What is the main fairness concern?**

**Follow-up answer:** A continuous stream of readers can starve a writer, or a strict writer preference can starve readers. The design must choose a fairness policy.

**10. What is the dining-philosophers problem?**

**Answer:** It is a classic deadlock scenario in which each of several participants needs two shared resources and picks them up in an order that can create a circular wait.

**Plain-English explanation:** Everyone grabs one fork and then waits forever for the second.

**Follow-up:** What is one standard solution?**

**Follow-up answer:** Impose a global ordering on resource acquisition, so all participants request resources in the same order and the cycle cannot form.

### Intermediate

**11. Why does the naive `while (locked) {}` flag fail?**

**Answer:** The check and the subsequent write are not atomic. Two threads can both see `locked == false` before either sets it, so both enter the critical section.

**Plain-English explanation:** The gap between "looking" and "claiming" is the race.

**Follow-up:** What hardware or library support closes that gap?**

**Follow-up answer:** Atomic test-and-set, compare-and-swap, or a higher-level lock primitive provided by the runtime or OS.

**12. What is compare-and-swap?**

**Answer:** CAS atomically compares a memory location with an expected value and, if they match, replaces it with a new value. It reports whether the replacement succeeded.

**Plain-English explanation:** It says, "If nobody changed this since I read it, update it; otherwise tell me and I'll retry."

**Follow-up:** Why is CAS useful for lock-free algorithms?**

**Follow-up answer:** It allows threads to make progress by retrying an update without blocking on a mutex, though starvation and ABA issues still require care.

**13. How does a mutex differ from a binary semaphore?**

**Answer:** A mutex usually has ownership and is unlocked by the thread that locked it. A binary semaphore is a one-permit counter that can be signaled by a different thread and does not inherently track ownership.

**Plain-English explanation:** A mutex is a personal lock; a binary semaphore is more like a turnstile.

**Follow-up:** Can a binary semaphore be used to implement a mutex?**

**Follow-up answer:** It can provide mutual exclusion, but you may need to add ownership or discipline to enforce the same release rules. The semantics are not identical.

**14. Why must `wait()` be called while holding the monitor lock?**

**Answer:** `wait()` atomically releases the monitor lock and suspends the thread. If it did not hold the lock, the thread could miss a notification or release a lock it does not own.

**Plain-English explanation:** The condition check and the decision to sleep must happen under the same lock that protects the condition.

**Follow-up:** Why is `wait()` usually placed in a `while` loop rather than an `if`?**

**Follow-up answer:** A thread can wake spuriously, or another thread may have changed the condition before it reacquires the lock. Rechecking the predicate in a loop prevents acting on stale state.

**15. What is the difference between `notify()` and `notifyAll()`?**

**Answer:** `notify()` wakes one waiting thread; `notifyAll()` wakes all waiting threads. Both require holding the monitor lock.

**Plain-English explanation:** `notify` is a nudge to one waiter; `notifyAll` lets every waiter recheck the condition.

**Follow-up:** When is `notifyAll()` safer?**

**Follow-up answer:** When multiple waiters may be waiting for different conditions or when it is not clear which waiter can make progress. Waking only one can leave the others asleep indefinitely.

**16. How does a bounded queue solve producer-consumer coordination?**

**Answer:** The queue's blocking operations enforce the capacity and availability conditions. A producer waits when the queue is full; a consumer waits when it is empty; internal locking protects the structure.

**Plain-English explanation:** The queue itself manages the "not too full" and "not empty" rules.

**Follow-up:** What can go wrong if the queue is unbounded?**

**Follow-up answer:** Producers may outrun consumers indefinitely, causing memory growth and unbounded latency. The system loses backpressure.

**17. Why can readers starve writers in a readers-preference design?**

**Answer:** If new readers are allowed to join whenever no writer is active, a continuous stream of readers can keep the writer waiting indefinitely.

**Plain-English explanation:** The reading room never empties, so the editor never gets the room alone.

**Follow-up:** What is one way to prevent this?**

**Follow-up answer:** Track waiting writers and block new readers once a writer is waiting, or use a fair queue that gives both groups bounded access.

**18. How can the dining-philosophers deadlock be prevented by ordering resources?**

**Answer:** Number the forks and require every philosopher to acquire the lower-numbered fork before the higher-numbered one. This removes the circular-wait condition because all threads follow the same global order.

**Plain-English explanation:** If everyone always picks up resources in the same sequence, the cycle cannot close.

**Follow-up:** Is resource ordering always practical?**

**Follow-up answer:** Not always. Some resources have no natural order, and imposing one may be awkward. In those cases, try-lock with backoff, limiting concurrency, or a coordinator may be better.

**19. Why is `AtomicInteger.incrementAndGet()` not equivalent to wrapping the whole application in a lock?**

**Answer:** It makes one read-modify-write operation atomic, which is enough for a counter. A lock protects an arbitrary critical section and can coordinate multiple operations, but it is broader and often more expensive.

**Plain-English explanation:** Use the narrowest primitive that preserves the invariant. A lock is not the only way to achieve atomicity.

**Follow-up:** When would an atomic counter be insufficient?**

**Follow-up answer:** When the invariant spans multiple variables or operations, such as transferring a balance between two accounts. Atomic increments alone cannot make that multi-step update atomic.

**20. Why is a process-local lock insufficient for a multi-server rate limiter?**

**Answer:** Each server has its own memory and its own lock. A request handled by server A does not acquire a lock held by server B, so the global request count is not protected.

**Plain-English explanation:** A lock in one building does not stop people from entering another building.

**Follow-up:** What kinds of shared state could coordinate the rate limit?**

**Follow-up answer:** A shared database, Redis, or another coordination service. The chosen store must provide the atomicity and consistency guarantees the rate limit requires.

### Advanced

**21. Can a binary semaphore implement a mutex?**

It can enforce mutual exclusion if it is initialized to one and used as wait-before-enter and signal-after-exit, but it does not provide the ownership contract of a mutex. Any thread can signal a semaphore, so a mistake can release a lock held by another thread. A mutex typically records the owner and enforces that the owner unlocks it; a binary semaphore is a one-permit counter.

**Follow-up:** Does that make a binary semaphore unsafe?

**Follow-up answer:** Not inherently, but it shifts responsibility to the programmer. In a producer-consumer protocol, a semaphore is often the right primitive because the producer and consumer are different threads. For a lock protecting a data structure, a mutex is usually clearer because ownership prevents accidental release.

**22. What happens if a producer signals a semaphore before a consumer waits?**

The semaphore's count increases. When the consumer later calls wait, it decrements the count and proceeds immediately rather than blocking. This is one advantage of a counting semaphore over a condition variable: it can remember a signal as a permit. A condition variable does not remember signals; a signal sent before anyone waits may be lost unless the predicate itself records the state change.

**Follow-up:** Does that mean semaphores are always better than condition variables?**

**Follow-up answer:** No. Semaphores are useful for counting resources or signaling events, but they do not express complex predicates as naturally. Condition variables pair with a shared predicate and a monitor lock, which is often clearer for producer-consumer state such as "queue is nonempty."

**23. Why can a condition-variable signal be lost?**

A condition variable is not a queue of events. `signal` wakes a waiter if one exists; if no thread is waiting, the signal has no lasting effect. The state change that justified the signal must still be recorded in shared data. A waiting thread rechecks the predicate in a loop because another thread may have consumed the change or because a wake-up can be spurious.

**Follow-up:** How does a semaphore avoid this problem?**

**Follow-up answer:** A semaphore's counter records how many signals have occurred. A signal increments the counter even if no thread is currently waiting, so a later wait can consume it. The trade-off is that the semaphore does not by itself describe a complex predicate.

**24. How can a producer-consumer implementation deadlock?**

A common cause is acquiring the buffer mutex and then waiting for a condition while holding it, preventing the producer from entering the monitor to add an item. Another is acquiring locks in inconsistent orders across producers and consumers. A correct implementation releases the mutex while waiting on a condition variable, or uses blocking queue operations that manage the lock and wait atomically.

**Follow-up:** Does a bounded queue eliminate all deadlock risk?**

**Follow-up answer:** No. A bounded blocking queue solves the empty/full coordination problem, but deadlocks can still arise from multiple locks, nested transactions, or resource dependencies elsewhere in the application. The queue removes one class of lock-ordering bug, not every possible cycle.

**25. Is `synchronized` alone sufficient for a multi-condition workflow?**

`synchronized` provides mutual exclusion, but a workflow with multiple conditions may need condition variables, separate locks, or a higher-level concurrent data structure. Using `notify()` when several waiters have different predicates can wake the wrong thread; `notifyAll()` is often safer but can cause thundering herds. A `BlockingQueue` or a well-designed state machine may be clearer than hand-written `wait`/`notify` loops.
