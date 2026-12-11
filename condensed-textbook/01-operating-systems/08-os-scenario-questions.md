# Chapter 8 — Operating-System Scenario Review

Ten incidents that appear in production and in interviews. For each: what you observe, the plausible causes, the evidence to collect, and the fix.

## 1. A counter increments incorrectly under load

**Symptom:** two threads increment a shared counter; the final value is lower than expected.

**Causes:** read-modify-write without atomicity; lost updates; missing visibility guarantees.

**Evidence:** thread dumps showing interleaving; disassembly of `counter++` (load, add, store).

**Fix:** an atomic type (`AtomicLong.incrementAndGet`) or a lock around the compound operation. In Java, `volatile` alone fixes visibility but not atomicity.

## 2. A service hangs after a deploy

**Symptom:** requests stop completing; CPU is idle; threads are all blocked.

**Causes:** deadlock from changed lock ordering; a connection pool exhausted by a slow dependency; a thread waiting on a lock held by a thread that died.

**Evidence:** `jstack` thread dumps; lock-wait graphs; pool metrics.

**Fix:** restore consistent lock ordering, add timeouts to acquisition, and bound pool waits so a stuck dependency fails fast rather than wedging the service.

## 3. Memory grows until the container is killed

**Symptom:** heap usage climbs steadily; full GCs do not reclaim it.

**Causes:** a cache without eviction; a static collection holding request data; listeners never removed.

**Evidence:** heap histogram after GC; dominator tree; native memory if heap is stable.

**Fix:** add size limits and eviction, remove references on request completion, and separate heap from native allocations (thread stacks, direct buffers, metaspace).

## 4. Latency spikes during garbage collection

**Symptom:** p99 latency jumps periodically; throughput dips; pauses align with GC logs.

**Causes:** stop-the-world young or full collections; promotion failure; heap near capacity.

**Evidence:** GC logs with pause times; allocation rate; heap occupancy.

**Fix:** reduce allocation rate, right-size the heap, and consider a collector with shorter pauses (G1 or ZGC) if the workload is latency-sensitive.

## 5. A request is slow despite low CPU usage

**Symptom:** low utilization, high latency, threads blocked.

**Causes:** lock contention; synchronous I/O to a slow dependency; thread-pool starvation; lock convoy.

**Evidence:** thread states (blocked vs. running), wait-time histograms, dependency latency.

**Fix:** shorten critical sections, remove blocking calls from request threads, and size pools from measured concurrency rather than CPU count.

## 6. A thread pool saturates during a traffic spike

**Symptom:** queue depth grows; requests time out; CPU is not saturated.

**Causes:** pool sized for average load; long-held threads; unbounded queue hiding the problem.

**Evidence:** queue length, rejection counts, task duration distribution.

**Fix:** bound the queue and reject early with backpressure, or scale out; consider separate pools for latency-critical and background work.

## 7. A file disappears while an application holds it open

**Symptom:** reads fail or return empty; other processes see no file.

**Causes:** unlinked-but-open file; directory entry removed while descriptor remains valid.

**Evidence:** `lsof` output; inode link counts.

**Fix:** none needed at the OS level — the descriptor remains valid until closed. The operational fix is to stop deleting files that are still being written and to write to a temporary name before renaming.

## 8. A container is killed despite ample host memory

**Symptom:** OOM kill; exit code 137.

**Causes:** cgroup memory limit exceeded; page cache counted against the limit; native allocation spike.

**Evidence:** cgroup memory events; kernel logs; heap versus native split.

**Fix:** set an explicit heap ceiling below the container limit, cap direct buffers, and treat page cache as reclaimable rather than as a leak.

## 9. A shared cache update produces inconsistent reads

**Symptom:** different instances return different values for the same key within seconds.

**Causes:** per-instance caches without invalidation; replication lag; TTL too long.

**Evidence:** cache hit rates per instance; write timestamps.

**Fix:** shorten TTLs, publish invalidation events, or accept bounded staleness explicitly rather than treating it as a bug.

## 10. A thread-local value accumulates across requests

**Symptom:** memory grows slowly; values from earlier requests appear in later ones.

**Causes:** `ThreadLocal` removed without `remove()`, especially with pooled threads.

**Evidence:** heap dumps showing thread-local maps; request traces.

**Fix:** always remove in a `finally` block, or scope the thread-local to a request lifecycle that the pool resets.

## Closing note

Each scenario is answered by the same discipline: separate the symptom from the mechanism, identify the queue or wait involved, and measure before changing configuration. Interviewers reward the reasoning trail more than the specific fix.