# Chapter 7 — I/O, Files, and the JVM's Memory

Input/output is where operating-system abstractions meet hardware latency. Files, disks, and the Java runtime all rest on the same ideas: buffering, asynchronous transfer, and metadata that outlives the data.

## The mechanism

**Buffering** holds data in memory so a producer and consumer can run at different rates; a buffer decouples a fast writer from a slow device and lets the writer batch small operations. **Spooling** takes buffering further: it queues entire jobs on disk so devices that cannot interleave work — a shared printer — can process them sequentially. Both convert latency into throughput.

**Direct memory access** lets a device controller copy data between memory and a device without the CPU copying byte by byte. The CPU programs the controller with source, destination, and length, then is interrupted when the transfer completes. DMA is why high-bandwidth devices do not consume a core at full utilization — and why cache coherence and memory barriers matter in driver code.

**Disk scheduling** orders pending requests to reduce seek and rotational latency. FCFS is simple but ignores locality; SSTF favors nearby requests but risks starvation of distant ones; SCAN and its elevator variants sweep across the disk, giving bounded waits; C-SCAN sweeps in one direction and jumps back. With solid-state storage the seek argument weakens, and queue depth plus parallelism matter more.

**File systems** map names to blocks. A directory is a mapping from names to inodes; an inode holds metadata — permissions, owner, size, timestamps, and block pointers. **Journaling** writes an intent record before the metadata change, so a crash leaves either the old or the new state rather than a half-updated structure. **Copy-on-write** file systems avoid journaling by never overwriting live blocks, which makes snapshots cheap.

## Where it breaks

Filesystem correctness under crash is not automatic: without ordering guarantees, a metadata write can land after its data write and produce a file whose blocks are missing. This is why `fsync` exists and why "close the writer" is not a durability guarantee. On the JVM side, the failure modes are quieter: a cache that never evicts looks like a memory leak; a large heap masks pressure until a full collection; and a thread that holds a reference in a static field outlives every request.

## Interview answer

"IO systems exist because devices are orders of magnitude slower than memory and cannot share a single channel safely. Buffering decouples rates; spooling serializes access to a device that cannot interleave. DMA moves data without the CPU, and the completion interrupt tells the kernel the transfer is done. Disks add seek and rotational latency, so scheduling tries to minimize head movement, though SSDs change the calculus. File systems provide names, metadata, and crash consistency — journaling or copy-on-write ensures a power loss leaves a consistent structure. On the JVM side, the runtime manages heap generations and reclaims unreachable objects, while native memory, thread stacks, and metaspace sit outside the heap and are easy to forget."

## Traps

- **"Buffering always improves performance."** It adds latency and memory; for interactive traffic, a small buffer with a timeout is often better.
- **"GC frees memory you no longer use."** It frees memory that is *unreachable*; a live reference in a cache keeps an object alive regardless of intent.
- **"A large heap solves memory pressure."** It delays collection and can increase pause time; it does not fix a leak.

## Key terms

- **Spooling** — disk-backed queue for devices that cannot interleave.
- **DMA** — device-driven transfer between memory and controller.
- **Journaling** — intent logging for crash-consistent metadata updates.
- **GC generations** — young objects collected frequently, survivors promoted.
- **Metaspace** — native memory holding class metadata, outside the heap.

## Questions

**1. Why is `close()` not enough to guarantee durability?** — Closing a file descriptor releases the handle; buffered data may still be in page cache. `fsync` forces the write to stable storage.

*Follow-up:* What does `fsync` cost? — A device flush, which can be orders of magnitude slower than a page-cache write.

**2. How does DMA change CPU cost?** — The CPU sets up the transfer and handles the completion interrupt; the controller moves the bytes, so per-byte CPU work drops dramatically.

*Follow-up:* What new correctness concern appears? — Memory ordering: the CPU must not read the buffer before the transfer completes, and caches may need invalidation.

**3. When would you choose spooling over buffering?** — When jobs must not interleave and the device cannot accept concurrent input — printing is the classic case.

*Follow-up:* What is the drawback? — Spooled jobs consume disk and delay the first output; a job can wait behind others.

**4. What are the phases of a generational collector?** — Allocation in the young generation, minor collection, promotion of survivors, and occasional major collection.

*Follow-up:* Why collect young objects more often? — Most objects die young, so frequent minor collections reclaim them cheaply.

**5. How would you distinguish a leak from high utilization?** — A leak grows monotonically and survives full collections; high utilization stabilizes. Heap histograms before and after GC show the retained set.