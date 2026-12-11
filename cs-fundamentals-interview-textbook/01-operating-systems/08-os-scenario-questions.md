# Chapter 8 — Operating-System Scenario Questions

The questions in this chapter are deliberately open-ended. They resemble the "tell me what happens" prompts that appear in real interviews and in production troubleshooting. The goal is not to produce a single memorized sequence, but to demonstrate that you can identify the relevant layer, trace the mechanism, and separate symptoms from causes.

For each scenario, give a short answer first, then add the mechanism and the operational implication. A useful structure is: **what happens → why → how you would observe or fix it → what would change under a different condition.**

---

## Scenario 1 — Two threads increment the same counter

**Question:** Two threads repeatedly execute `counter++` on a shared integer. The program expects the final value to equal the number of increments, but it is lower. What is happening?

**Answer:** `counter++` is not atomic. It typically compiles to a load, an add, and a store. If both threads load the same old value before either stores, one increment overwrites the other. This is a lost update caused by a data race. The Java Memory Model also allows visibility and ordering effects: without a happens-before relationship, one thread may not see another thread's write promptly, although lost updates are the more direct explanation here.

**How to reason about it:** Ask whether the read-modify-write sequence needs to be atomic. If it does, use `AtomicInteger.incrementAndGet()`, a `synchronized` block, or another mutual-exclusion primitive. If the counter is only an approximate metric, a relaxed atomic operation may be sufficient. If the counter must remain consistent with a larger invariant, an atomic counter alone may not be enough; the entire multi-step operation may need a lock or transaction.

**Follow-up:** Would making the variable `volatile` fix the problem?

**Follow-up answer:** No. `volatile` provides visibility and ordering for that variable, but `counter++` is still a compound read-modify-write. Two threads can still lose updates. You need an atomic operation or mutual exclusion.

---

## Scenario 2 — A Java application becomes unresponsive

**Question:** A Java service suddenly stops responding. CPU usage is high, and threads appear busy. What are plausible causes, and how would you distinguish them?

**Answer:** High CPU with many busy threads suggests CPU saturation, a hot loop, excessive garbage collection, or contention that manifests as spinning. It could also be a livelock or a thread-pool collapse in which threads repeatedly retry work. A thread dump is the first diagnostic: if all threads are in application code, look for loops or expensive computation; if many are in GC-related frames, investigate allocation rate and heap pressure; if threads are blocked on monitors or locks, the problem is likely synchronization or contention. If threads are waiting on I/O, CPU usage would usually be lower, so a high-CPU profile points in a different direction.

**How to reason about it:** Separate CPU-bound from blocking behavior. A request-serving application can be slow because it is CPU-bound, because its threads are waiting on a downstream dependency, or because the scheduler is giving it too little CPU. A thread dump, CPU profiling, GC logs, and request traces each answer a different question.

**Follow-up:** Why might a thread dump show many threads in `RUNNABLE` state even when the application is blocked on a lock?**

**Follow-up answer:** `RUNNABLE` means the thread is eligible to run; it does not prove useful progress. A thread spinning on a lock, polling a condition, or executing a CPU-bound loop can appear runnable. Conversely, a thread blocked on a monitor is usually in `BLOCKED` or waiting state, depending on the runtime's classification. State labels are clues, not conclusions.

---

## Scenario 3 — A process runs out of memory

**Question:** A process requests more memory, and the OS refuses. What can happen, and what is the difference between a failed allocation and a crash?

**Answer:** The outcome depends on the allocation type and the OS's overcommit policy. A small allocation may fail immediately with an error, or the OS may overcommit virtual memory and kill the process later when a page is actually touched. On Linux, the out-of-memory killer may terminate a process to reclaim memory; on managed runtimes, an allocation may throw an `OutOfMemoryError`. A process can also be killed by a container memory limit or a supervisor.

**How to reason about it:** Distinguish virtual memory from resident memory. A process can reserve a large virtual address range without committing physical pages. The failure may occur at allocation, at first touch, or under memory pressure. In a container, the effective limit may be lower than the host's total memory.

**Follow-up:** Why might a Java process fail with an out-of-memory error even though the host has free memory?**

**Follow-up answer:** The container or JVM may have a heap limit, the process may have a virtual-memory limit, or the allocation may be in a region such as the metaspace or native memory. Host-level free memory is not the same as the memory available to this process.

---

## Scenario 4 — A backend service appears deadlocked

**Question:** Two request handlers are stuck. Each holds a lock and waits for a resource held by the other. How would you confirm the diagnosis, and what would you do?

**Answer:** A thread dump or lock-wait graph can show two threads each holding one lock and waiting for the other. That is a classic circular wait. The immediate fix is to break the cycle: use a timeout, abort one request, or redesign the locking order. The durable fix is to acquire shared resources in a consistent global order, reduce lock scope, or move coordination into a database transaction with well-defined lock ordering.

**How to reason about it:** Deadlock is not the same as slow I/O. If both threads are blocked on locks held by each other, waiting longer will not help. If one thread is waiting on a slow downstream call while holding a lock, the other may wait for a long time without a true cycle; that is lock contention, not necessarily deadlock.

**Follow-up:** Why is "increase the lock timeout" not a real fix?**

**Follow-up answer:** A longer timeout only delays the failure. In a true cycle, the threads will never release the locks, so the timeout will eventually fire again. It may reduce how often the deadlock is detected, but it does not remove the circular dependency.

---

## Scenario 5 — A request is slow despite low CPU usage

**Question:** An endpoint has low CPU utilization but high latency. Where should the investigation begin?

**Answer:** Low CPU with high latency usually points to waiting: I/O, a database query, a network call, a lock, or a thread-pool queue. Check whether the request is waiting on a connection pool, a slow query, DNS resolution, TLS negotiation, or a downstream service. A thread dump showing many threads in `WAITING` or `TIMED_WAITING` can be consistent with a pool or scheduler bottleneck, but state labels alone are not enough; correlate them with request traces.

**How to reason about it:** Measure where time goes. A profiler or distributed trace can separate application time from downstream time. If threads are blocked on a database connection pool, adding CPU will not help. If the database is slow, optimizing the controller will not help. The bottleneck is the resource with the longest queue.

**Follow-up:** How could a lock cause low CPU usage but high latency?**

**Follow-up answer:** Threads waiting for a lock are blocked, not consuming CPU. If one thread holds the lock while doing slow I/O, other threads wait; CPU utilization can be low while request latency is high.

---

## Scenario 6 — A thread pool is saturated

**Question:** The application has a pool of 100 worker threads. Under load, requests queue up, but CPU usage is only 30%. Why?

**Answer:** The workers are likely blocked on something other than CPU: database calls, network requests, file I/O, or locks. The pool size limits how many requests can be in flight, even if CPU cores are idle. Increasing the pool may increase concurrency, but it can also overload the downstream database or increase context-switch overhead. The right fix depends on the bottleneck.

**How to reason about it:** Distinguish a CPU-bound workload from an I/O-bound one. For I/O-bound work, a larger pool or asynchronous execution can help up to a point; for CPU-bound work, more threads beyond the number of cores may hurt. Bounded resources such as database connections often matter more than thread count.

**Follow-up:** Why can increasing the thread pool make the system worse?**

**Follow-up answer:** More threads can increase contention for shared data, consume memory for stacks, cause more context switches, and overwhelm a downstream service. If the bottleneck is a database with 20 connections, a pool of 500 threads may simply move waiting from the application to the database.

---

## Scenario 7 — A garbage collection pause causes a latency spike

**Question:** A Java service has occasional multi-hundred-millisecond pauses. How can you tell whether GC is the cause?

**Answer:** Correlate the latency spike with GC logs and pause metrics. A pause may appear as a gap in request completion, a drop in throughput, or a spike in stop-the-world time. If the pause coincides with a major collection and the heap is near capacity, GC is a plausible cause. If the pause coincides with a database query or a lock, GC may be a red herring.

**How to reason about it:** GC pauses are not all the same. A minor collection is usually short; a major collection can be longer. Concurrent collectors may reduce pause time while increasing CPU overhead. The fix may be reducing allocation rate, increasing heap size, changing collector settings, or fixing a retention problem — not simply "adding more heap."

**Follow-up:** Why can increasing the heap size sometimes make pauses worse?**

**Follow-up answer:** A larger heap may reduce collection frequency but increase the amount of work a major collection must do, and it can increase memory pressure or page-fault behavior. The effect depends on the collector and workload.

---

## Scenario 8 — A file is deleted while a process still has it open

**Question:** A process deletes a file, but disk space does not immediately decrease. Why?

**Answer:** On Unix-like file systems, deleting a name removes the directory entry, but the file's data and metadata remain while an existing file descriptor or open handle keeps the inode alive. The space is reclaimed when the last reference is closed. This is a reference-counting-like behavior at the file-system level, not evidence that the deletion failed.

**How to reason about it:** Distinguish the namespace from the object. The directory entry is one reference to the file; open file descriptors are others. A process can continue reading or writing an unlinked file, and another process cannot open it by name. The behavior varies by operating system, but the general principle is that resources are released when the last reference is gone.

**Follow-up:** How could this cause a production incident?**

**Follow-up answer:** A long-running process could keep a large deleted file occupying disk space, eventually filling the volume. Monitoring should check open deleted files, not only directory listings.

---

## Scenario 9 — A fork bomb exhausts the process table

**Question:** A process repeatedly creates child processes without waiting for them. What resource is exhausted, and why does the system become unstable?

**Answer:** Each process consumes kernel metadata, address-space structures, and scheduling resources. If processes are created faster than they exit, the process table or memory can be exhausted, causing new process creation to fail and potentially destabilizing the system. A fork bomb is an extreme example; ordinary applications can create the same pressure through unbounded thread or process creation.

**How to reason about it:** Think in terms of finite kernel resources. A process is not just user memory; it has kernel bookkeeping. Limits such as `pids.max` in containers exist to prevent one workload from exhausting the host. The fix is to bound concurrency and ensure that children are reaped.

**Follow-up:** Why is creating many threads not entirely free of similar risks?**

**Follow-up answer:** Threads also consume kernel scheduling structures and memory for stacks. A thread pool with unbounded growth can exhaust memory or create excessive scheduling overhead, even if the failure mode is different from process-table exhaustion.

---

## Scenario 10 — Context switching appears to dominate performance

**Question:** A profiling tool shows a large number of context switches, and throughput is lower than expected. Does that prove context switching is the bottleneck?

**Answer:** Not by itself. Context switches can be frequent because the workload is genuinely waiting on I/O, which is not a problem; the system may be doing useful overlap. The concern is when switches are caused by excessive contention, tiny time slices, or scheduler thrashing, and the cost of switching is material compared with useful work. You need to correlate switch rate with CPU utilization, run-queue length, and application throughput.

**How to reason about it:** Distinguish voluntary switches from involuntary ones. A service with many blocking calls may have many voluntary switches but healthy throughput. A CPU-bound service with a huge number of runnable threads may have many involuntary switches and poor cache locality. The metric is a clue, not a verdict.

**Follow-up:** How would you reduce unnecessary context-switch overhead?**

**Follow-up answer:** Reduce the number of runnable threads competing for CPU, avoid busy-waiting, batch work where appropriate, and fix lock contention that causes threads to sleep and wake repeatedly. Do not eliminate legitimate blocking I/O just to reduce a counter.

---

## Scenario 11 — A shared cache update produces a stale value

**Question:** A background thread refreshes a shared configuration object while a request thread reads it. A request occasionally sees a half-updated configuration. What is happening?

**Answer:** The reader and writer are accessing mutable shared state without synchronization or a consistent snapshot. The reader may observe some fields from the old version and some from the new version, or it may see a value before it is published. This is a data race and a consistency problem, not merely a performance issue.

**How to reason about it:** Prefer an immutable snapshot: build a new configuration object, then atomically swap a single reference to it. Readers see either the old complete object or the new complete object. If mutation is unavoidable, protect all reads and writes with the same lock or use an appropriate concurrent data structure.

**Follow-up:** Why is a single `volatile` reference sometimes enough?**

**Follow-up answer:** If the reference points to an immutable object, publishing a new object through a `volatile` field can make the complete new snapshot visible to readers. The fields inside the object must not be mutated afterward. `volatile` alone does not make a mutable multi-field update atomic.

---

## Scenario 12 — A local lock does not stop duplicate processing across servers

**Question:** Two application instances both receive the same webhook. Each uses a local mutex around the handler, but both process the event. Why?

**Answer:** A mutex protects shared memory within one process. The two instances have separate address spaces and separate locks. The local mutex prevents two threads on the same instance from entering the handler concurrently, but it cannot coordinate with another instance.

**How to reason about it:** Identify the scope of the coordination problem. If the duplicate can be handled by a single instance, a load balancer's sticky routing or a queue with one consumer may help. If all instances can receive the request, the system needs a shared idempotency key, a database unique constraint, or a distributed coordination mechanism.

**Follow-up:** Why is a database unique constraint often more robust than a distributed lock?**

**Follow-up answer:** A unique constraint is an atomic invariant enforced by the database. A distributed lock depends on the lock service's availability, lease timing, and failure semantics; if the lease expires or a node pauses, two workers may both believe they hold the lock. A constraint can be simpler and safer for exactly-once effects.

---

## Scenario 13 — Disk throughput saturates while CPU is idle

**Question:** A batch job reads many small files and becomes I/O-bound. CPU utilization is low. What mechanisms might help?

**Answer:** Reduce the number and size of I/O operations: batch reads, use larger sequential reads, increase buffer sizes, avoid unnecessary metadata operations, or use a more efficient storage layout. The OS page cache may already be serving some reads, but if the working set exceeds cache capacity, disk I/O dominates. For mechanical disks, request ordering can reduce seek time; for SSDs, parallelism and the storage controller's behavior matter more.

**How to reason about it:** Distinguish latency-bound from bandwidth-bound I/O. Many small random reads pay per-request overhead; large sequential reads amortize it. Caching helps repeated reads but not first-time scans. Compression or columnar formats can reduce bytes moved, at the cost of CPU.

**Follow-up:** Why might reading a file through the page cache still be slow?**

**Follow-up answer:** The page cache may not contain the data, or the access pattern may cause cache misses and evictions. Even cached I/O involves system calls, copies, and scheduling; "cached" does not mean free.

---

## Scenario 14 — A container is killed despite free host memory

**Question:** A pod is terminated with an out-of-memory event, but the host reports ample free memory. What could explain this?

**Answer:** The container likely has a memory limit lower than the host's total, or the process exceeded a cgroup limit. The kernel may kill the process to protect the container's accounting. The host's "free" memory can also be misleading because page cache and reclaimable memory are counted differently. A process can also fail because of a JVM heap limit or native-memory allocation even if the host has capacity.

**How to reason about it:** Inspect the container's memory limit, its cgroup accounting, and the process's actual resident usage. Distinguish anonymous memory, file cache, and shared memory. A Java process may reserve a large virtual heap but touch only part of it; conversely, native libraries can allocate outside the Java heap.

**Follow-up:** Why is a JVM's `-Xmx` not the same as the container's memory limit?**

**Follow-up answer:** `-Xmx` bounds the Java heap, not the entire process. Thread stacks, metaspace, code cache, direct buffers, and native libraries also consume memory. The container limit applies to the whole process tree.

---

## Scenario 15 — A thread-local value accumulates across requests

**Question:** A service uses a `ThreadLocal` to store request context. Memory usage grows steadily under load, even though the application appears to release request objects. What is a likely cause?

**Answer:** Thread-local storage is associated with a thread, not with a single request. In a thread pool, the same thread may handle many requests, and values set with `set` remain until explicitly removed or the thread exits. If each request stores a large object, the thread-local slot retains it across requests. The GC sees a reachable reference and cannot reclaim the object.

**How to reason about it:** Treat thread-local state as lifecycle-managed state. Set it in a controlled entry point and remove it in a `finally` block, or use a framework that scopes and clears it. A heap dump can confirm the retention path: the objects are reachable from a thread's thread-local map.

**Follow-up:** Is `ThreadLocal` inherently a leak?**

**Follow-up answer:** No. It is a useful tool for request-scoped state, but it requires discipline. The risk comes from forgetting to remove values in long-lived threads or storing more data than necessary.
