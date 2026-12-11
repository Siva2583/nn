# Chapter 7 — I/O, Files, Caches, and Java Memory

## 7.1 Why I/O needs its own chapter

CPU scheduling and memory management explain how a process gets processor time and address space. A backend service also spends a large fraction of its time waiting for or moving data: reading a file, querying a database, receiving a network packet, writing a log, or loading a class. The mechanisms that make I/O efficient are different from the mechanisms that make computation fast, and they often dominate the user-visible latency of an application.

This chapter covers four related topics: caches, buffering and spooling, direct memory access, and file systems. It then connects them to the managed runtime by discussing memory leaks, garbage collection, and the JVM memory model. The goal is not to turn you into a device-driver engineer, but to give you the mental model needed to reason about throughput, latency, and resource pressure.

## 7.2 Cache memory

A **cache** is a small, fast store that holds copies of data from a larger, slower store. Caches appear at many levels: CPU registers, L1/L2/L3 caches, the TLB, the page cache, the database buffer pool, and the HTTP cache. The common design principle is the same: exploit locality of reference.

### Cache lines and spatial locality

CPU caches do not fetch a single byte on a miss. They fetch a **cache line**, typically 64 bytes. If the program accesses one byte, neighboring bytes are brought into the cache as well. This is efficient because of spatial locality: programs often process arrays, structs, or sequential instructions, so nearby data is likely to be used soon. The cost is that a cache line may contain data the program never uses, consuming cache capacity.

A cache **hit** means the requested data is present; a **miss** means the cache must fetch it from a lower level. The hit rate depends on the workload, cache size, associativity, replacement policy, and line size. A larger cache can hold more data but may be slower to access; a smaller cache may be faster but miss more often. Cache design is a balance among capacity, latency, bandwidth, and cost.

### Write policies

When a program writes a word, the cache must decide how to propagate that write to lower levels:

- **Write-through:** the cache writes the data to both the cache and the next level immediately. This simplifies coherence because lower levels are kept up to date, but it can generate a lot of traffic.
- **Write-back (write-behind):** the cache marks the line dirty and writes it to the next level only when the line is evicted. This reduces traffic, especially for repeated writes to the same line, but it requires tracking dirty state and careful coherence handling.
- **Write-allocate vs no-write-allocate:** on a write miss, the cache may fetch the line into cache (write-allocate) or write directly to the lower level without allocating a line. The choice interacts with the write policy and the workload.

These policies are implementation details, but they explain observable behavior: a workload that repeatedly updates a small data structure may perform well under a write-back cache because the updates stay in a cache line; a workload that writes large blocks sequentially may benefit from streaming writes that avoid cache pollution.

### Coherence in multicore systems

On a multicore processor, each core may have private caches. If one core writes a location and another core reads it, the second core must eventually see the new value. Hardware **cache-coherence protocols** maintain consistency among private caches. At a high level, a protocol tracks whether a line is shared, exclusive, or modified, and propagates invalidations or updates as needed. The details are complex, but the important idea for a programmer is that ordinary shared-memory code is not automatically coherent at the language level. The hardware keeps caches coherent; the programming language's memory model determines what visibility and ordering guarantees the source code can rely on.

A common misconception is that "the CPU cache makes it visible immediately." Coherence ensures eventual consistency at the hardware level, but reordering and compiler optimizations can still affect what a thread observes. Java's memory model, `volatile`, synchronization, and atomic classes provide the guarantees that application code needs.

## 7.3 Buffering and spooling

**Buffering** uses a block of memory to decouple two processes or devices that operate at different speeds. A producer can write into a buffer quickly; a consumer can read from it when ready. The buffer smooths bursts and reduces the cost of synchronization. A network socket's receive buffer, a file's page cache, and a message queue are all forms of buffering.

A buffer is not a free lunch. It consumes memory, and it changes the failure semantics. If the buffer is bounded, a fast producer may block or drop data when the buffer fills. If the buffer is unbounded, memory usage can grow without limit. A well-designed system chooses a bound and a policy for what happens at the bound.

**Spooling** is a specific use of buffering for devices that cannot interleave their operations. A **spooler** (simultaneous peripheral operations online) writes jobs to a disk queue and feeds them to the device one at a time. A printer is the classic example: multiple applications can submit print jobs, but the printer must receive them sequentially. The spooler provides a stable queue, lets applications return quickly, and manages device-specific formatting. Spooling trades disk space and scheduling complexity for device utilization and user convenience.

### Buffering versus caching

A buffer is usually a temporary holding area for data in transit; a cache is a copy of data that may be reused. Both use memory, but their purposes differ. A buffer can absorb a rate mismatch; a cache reduces repeated access to slow storage. In practice, a single structure can serve both roles, but the design questions are different: buffer sizing is about flow control and latency, while cache sizing is about hit rate and staleness.

## 7.4 Direct memory access

When a device transfers a large block of data, the CPU could copy it one word at a time between device registers and memory. That approach is simple but consumes CPU cycles and limits throughput. **Direct memory access (DMA)** lets a device controller transfer data directly to or from main memory while the CPU does other work. The CPU programs the DMA controller with the source, destination, and length, then continues executing. When the transfer completes, the controller raises an interrupt, and the CPU handles completion.

DMA improves efficiency because the CPU is not involved in the per-word copy. It also enables high-bandwidth devices such as network cards and storage controllers to move data without monopolizing the processor. The trade-off is complexity: the DMA engine and the CPU may access memory concurrently, so the system needs cache-coherence mechanisms and careful synchronization. The OS must also ensure that a buffer is not modified or freed while DMA is in progress.

In modern systems, **IOMMU** hardware can provide address translation and protection for device DMA, similar to how the MMU protects the CPU. This is important for security and isolation: a misbehaving device or driver should not be able to write arbitrary physical memory. The details are advanced, but the principle is that DMA is a powerful optimization that requires mediated access.

## 7.5 Disk scheduling

Magnetic disks have mechanical latency: the head must move to the correct track (**seek time**) and wait for the sector to rotate under it (**rotational latency**). The OS's I/O scheduler orders requests to reduce these costs. This is different from CPU scheduling: the objective is often to minimize head movement and total service time, not to maximize fairness among processes.

Common disk-scheduling policies include:

- **FCFS:** service requests in arrival order. Simple and fair, but can cause excessive head movement.
- **SSTF (shortest seek time first):** service the request closest to the current head position. It usually reduces seek time, but it can starve requests far from the current position.
- **SCAN (elevator):** move the head in one direction, servicing requests along the way, then reverse at the end of the disk. It provides bounded waiting time and resembles an elevator.
- **C-SCAN (circular SCAN):** sweep in one direction, then jump back to the beginning without servicing requests on the return trip. It provides more uniform wait times than SCAN.

These policies matter most for rotating media. Solid-state drives have no moving head, so seek-time minimization is not the dominant concern; the storage stack still schedules and queues I/O, but the cost model is different. The OS may still reorder requests for efficiency, parallelism, or fairness, but an interview answer that applies elevator algorithms uncritically to SSDs misses the physical difference.

## 7.6 File systems

A **file system** provides a named, structured view of persistent storage. It maps files and directories to blocks on a device, tracks metadata, and enforces permissions. A file is not simply a contiguous byte array; it is an abstraction managed by a file-system implementation.

Important file-system components include:

- **Metadata:** file size, ownership, permissions, timestamps, and pointers to data blocks.
- **Directories:** mappings from names to file identifiers or metadata.
- **Allocation structures:** free-space bitmaps, extent trees, or allocation groups that track which blocks are free.
- **Journaling or copy-on-write metadata:** mechanisms for preserving consistency after a crash.

A classic design uses an **inode** (index node) to hold metadata and block pointers. The directory maps a name to an inode number; the inode describes the file's data and attributes. The details vary across file systems, but the separation of namespace, metadata, and allocation is a useful mental model.

### Crash consistency

A power failure can occur in the middle of a metadata update. If the file system updates a pointer before writing the corresponding metadata, a crash can leave a structure inconsistent. **Journaling** writes intended metadata changes to a log before applying them; after a crash, the file system can replay or discard the log. **Copy-on-write** file systems write new structures to new locations and atomically switch a root pointer, avoiding in-place updates. Both approaches aim to preserve a consistent state, though they may differ in performance and recovery behavior.

A file system also provides **permissions and access control**. Read, write, and execute bits, ownership, and group membership determine which processes may access a file. These checks are enforced by the kernel when a process opens or reads a file. They are not a substitute for application-level authorization: a process that can read a file has permission to read it, regardless of whether the application logic should have exposed that data to a particular user.

### Why files are not just byte arrays

Treating a file as a raw byte array ignores metadata, atomicity, and concurrency. Two processes writing to the same file at overlapping offsets can produce interleaved or overwritten data. A file system may provide atomic append operations or advisory locks, but the application must still reason about the semantics it needs. A database file is not a database; the database's transaction manager, indexing, and recovery logic sit above the file system.

## 7.7 Memory leaks in managed runtimes

A **memory leak** occurs when a program retains memory it no longer needs. In a language with manual memory management, a leak is often a forgotten `free` or `delete`. In a managed runtime, the garbage collector reclaims objects that are no longer reachable, so a leak usually means an unintended **reference** keeps an object alive.

A classic Java example is a static collection that grows with every request:

```java
private static final Map<String, byte[]> CACHE = new HashMap<>();

public void handle(String key, byte[] payload) {
    CACHE.put(key, payload);
}
```

If keys are unbounded, the map grows forever. The objects are reachable from a static field, so the GC cannot collect them. The fix is not "run the GC more often"; it is to bound the cache, expire entries, or remove the reference when the data is no longer needed.

Other common sources include unclosed resources, listener registrations that are never removed, thread-local values that outlive their useful scope, and native allocations not tied to Java object reachability. A file descriptor leak is not exactly a heap leak, but it has the same operational shape: a finite resource is acquired and not released.

### Is a leak always intentional?

No. A leak can be accidental: a callback registration that no one unregisters, a cache with no eviction policy, or a static initializer that retains a per-request object. It can also be a deliberate trade-off: caching improves performance but must be bounded. The engineering question is whether the retention is bounded and whether the growth rate is acceptable.

## 7.8 Garbage collection fundamentals

**Garbage collection (GC)** is automatic reclamation of heap memory. A tracing collector starts from **GC roots** — references the runtime knows about, such as thread stacks, static fields, and JNI references — and marks every object reachable from those roots. Objects that are not marked are unreachable and can be reclaimed. This is the **reachability** model: an object is live if some root can reach it through a chain of references, not merely because it exists.

This is different from reference counting. A reference-counting collector increments and decrements a counter as references are created and destroyed; when the count reaches zero, the object can be freed immediately. Reference counting handles cycles poorly unless augmented with a cycle detector, and it can introduce overhead on every assignment. Tracing collectors avoid per-assignment counters and can reclaim cyclic garbage, but they typically need to pause or coordinate with application threads to traverse the object graph.

### Generational collection

Most modern managed runtimes use **generational collection**. The hypothesis is the **generational hypothesis**: most objects die young. New objects are allocated in a young generation; objects that survive several collections are promoted to an older generation. A minor collection scans the young generation, which is usually small and cheap. A major or old-generation collection scans a larger region and is more expensive.

Generational collection is an optimization, not a correctness requirement. It changes the frequency and cost of pauses. A service that allocates many short-lived objects may have frequent minor collections; a service that retains large object graphs may have expensive major collections.

### Stop-the-world and concurrent collection

A **stop-the-world (STW)** pause stops application threads while the collector performs a phase of its work. STW pauses are simpler to reason about but can affect latency. **Concurrent collectors** do much of the marking or copying while application threads continue, using barriers and careful coordination. Concurrent collection can reduce pause times but may increase total CPU overhead and complexity. Modern collectors often combine both: short pauses for initial work, concurrent phases for longer work.

### What GC does not do

GC does not prevent all memory problems. It does not reclaim objects that are still reachable, even if they are logically "garbage" from the application's perspective. It does not automatically close files, sockets, or database connections. It does not solve native-memory leaks. It also does not make allocation free; allocating objects consumes CPU and memory bandwidth, and excessive allocation can increase GC pressure.

## 7.9 The JVM memory model

The JVM's runtime memory can be divided into several regions:

- **Java heap:** the region where Java objects are allocated. It is shared by all threads and is managed by the garbage collector. The heap is often divided into young-generation and old-generation regions.
- **Thread stacks:** each Java thread has a stack for frames, local variables, and return addresses. The stack size is bounded; deep recursion can exhaust it.
- **Program counter registers:** each thread has a program counter that tracks the current instruction.
- **Native method stacks:** frames for native code invoked through JNI or similar mechanisms.
- **Metaspace:** storage for class metadata and method metadata, typically outside the heap in modern HotSpot JVMs.
- **Code cache:** compiled code produced by the just-in-time (JIT) compiler.
- **Direct/native memory:** memory allocated outside the Java heap, such as `ByteBuffer.allocateDirect` allocations, JNI allocations, or memory used by the runtime itself.

The JVM's heap is not the same as the OS's physical memory. The JVM reserves virtual address ranges and manages objects within them; the OS maps pages to physical frames. A JVM heap dump shows Java object reachability; it does not directly show which physical pages are resident. Conversely, an OS-level memory metric may reflect native memory, page cache, or JIT code rather than the Java heap.

### GC roots and object liveness

An object is eligible for collection when it is unreachable from GC roots. "Unreachable" is a runtime concept, not a user-level variable going out of scope. An object can be unreachable even if the application still holds a stale reference in a cache; conversely, an object can be reachable from a static field long after the logical operation that created it has finished. This is why memory leaks in managed runtimes are usually retention bugs rather than failures to free memory.

### Heap sizing and pauses

Heap size is a trade-off. A larger heap can reduce GC frequency but may increase pause times or memory pressure. A smaller heap may collect more often but keep pauses shorter. The right setting depends on the allocation rate, object lifetime, latency requirements, and the collector. Modern JVMs offer multiple collectors with different goals: low pause latency, high throughput, or balanced behavior. Tuning is not a universal recipe; it requires measurement.

## 7.10 A production example: a memory leak in a request handler

Suppose a service keeps a `ThreadLocal<RequestContext>` and never removes it. Each request sets a new context; the thread-local reference remains until the thread is reused or terminated. In a thread pool, threads live for a long time, so the contexts accumulate. If the context holds a large request body or a cache of user data, memory usage grows even when traffic is steady. The GC cannot reclaim the contexts because they are reachable from the thread's thread-local storage.

The fix is to remove the thread-local value in a `finally` block or use a framework that manages its lifecycle. The symptom may look like "the heap grows under load," but the cause is a retained reference, not an inefficient GC. Diagnosing it requires heap analysis: take a heap dump, look for unexpectedly large objects, and trace the reference path to a GC root. Tools such as heap profilers and leak detectors are useful, but the first step is to understand the object graph.

## 7.11 How to explain this in an interview

A concise answer might be:

> "Caches exploit locality by keeping recently used data close to the processor. Buffering decouples producers and consumers with different speeds, while spooling uses a disk queue to serialize access to a device. DMA lets a device move data directly to memory without per-word CPU copying, with an interrupt signaling completion. File systems provide named, persistent objects with metadata, permissions, and crash-consistency mechanisms; they are not raw byte arrays. In Java, the GC reclaims unreachable heap objects, but memory leaks still occur when references keep objects alive. The JVM heap is distinct from the OS's physical memory and page cache."

If the interviewer asks about GC, avoid saying "the GC frees memory when it is no longer used" without explaining reachability. The precise statement is that the GC reclaims objects that are unreachable from roots; an application can still retain objects that are logically obsolete.

## 7.12 Common misconceptions

**"The GC guarantees no memory leaks."** The GC reclaims unreachable objects. A static cache that grows forever is reachable, so it is not collected. Managed runtimes reduce one class of leak but do not eliminate retention bugs.

**"The heap and the OS's memory are the same."** The JVM heap is a virtual-memory region managed by the runtime. The OS manages physical pages for the whole process, including native memory, thread stacks, and code caches.

**"A cache is just a buffer."** A buffer holds data in transit; a cache holds a reusable copy. The distinction matters for invalidation and consistency: a stale cache is not the same as a full buffer.

**"DMA means the CPU is not involved at all."** The CPU configures the DMA transfer and handles the completion interrupt. DMA removes the per-word copy, not the whole coordination.

**"Disk scheduling algorithms apply unchanged to SSDs."** SSD cost models differ because there is no mechanical seek. The storage stack still queues and schedules I/O, but the rationale is different.

**"A page fault is always a bug."** Demand paging and copy-on-write rely on page faults. Only an invalid fault indicates a protection violation or an unmapped access.

## 7.13 Key takeaways

- Caches exploit temporal and spatial locality; cache lines, write policies, and coherence protocols determine their behavior.
- Buffering smooths rate mismatches; spooling serializes access to a device through a disk queue.
- DMA reduces CPU involvement in bulk transfers but requires careful coordination and protection.
- Disk scheduling minimizes mechanical latency; its relevance changes with the storage medium.
- File systems provide metadata, namespaces, permissions, and crash consistency, not merely raw storage.
- Managed runtimes still leak memory when reachable references retain objects; GC reclaims unreachable objects, not logically obsolete ones.
- The JVM heap, thread stacks, metaspace, code cache, and native memory are distinct regions with different management strategies.

## Chapter 7 question bank

### Basic

**1. What is a cache?**

A cache is a small, fast store that holds copies of data from a larger, slower store. It exploits temporal locality — recently used data is likely to be used again — and spatial locality — nearby data is likely to be used soon. CPU caches, the TLB, the page cache, and HTTP caches are all examples.

**Follow-up:** Why does a cache line matter?**

**Follow-up answer:** Caches usually fetch a block of bytes, not a single byte. If a program accesses one byte, neighboring bytes are brought in as well. This is efficient for sequential or structured access but can waste bandwidth and cache capacity when the surrounding data is never used.

**2. What is the difference between write-through and write-back caching?**

Write-through writes data to both the cache and the next level immediately, keeping lower levels current. Write-back marks the cache line dirty and writes it to the next level only when the line is evicted, reducing traffic for repeated writes. Write-back requires dirty tracking and careful coherence handling.

**Follow-up:** Which policy is usually better for a write-heavy workload?**

**Follow-up answer:** It depends. Write-back can be efficient when the same line is written repeatedly, because the lower level is updated once. Write-through can be simpler and may be preferable when durability or coherence requirements dominate. The choice is an implementation trade-off, not a universal rule.

**3. What is buffering?**

Buffering uses a memory area to decouple a producer and consumer that operate at different speeds. The producer can write into the buffer quickly, and the consumer can read when ready. A bounded buffer provides backpressure when it fills; an unbounded buffer can grow without limit.

**Follow-up:** How is a buffer different from a cache?**

**Follow-up answer:** A buffer holds data in transit and smooths rate differences; a cache holds a reusable copy to reduce repeated access to a slower store. A structure can serve both roles, but the design questions are different: buffer sizing is about flow control, while cache sizing is about hit rate and staleness.

**4. What is spooling?**

Spooling uses a disk queue to serialize access to a device that cannot interleave operations. A printer is the classic example: multiple applications submit jobs, and the spooler feeds them to the printer one at a time. Spooling lets applications return quickly while the device works through the queue.

**Follow-up:** Why not simply let every application write directly to the printer?**

**Follow-up answer:** Direct concurrent writes could interleave pages or corrupt the device's command stream. A spooler provides a stable queue, manages device-specific formatting, and isolates applications from the device's timing constraints.

**5. What is DMA?**

Direct memory access lets a device controller transfer a block of data directly between memory and a device without the CPU copying each word. The CPU programs the DMA controller with addresses and length, then continues working; an interrupt signals completion. DMA improves throughput and reduces CPU overhead for large transfers.

**Follow-up:** Does DMA eliminate the need for synchronization?**

**Follow-up answer:** No. The CPU and device may access memory concurrently, so the OS must ensure buffers are not modified or freed during a transfer. Cache-coherence and memory-ordering concerns also apply; an IOMMU can provide additional protection.

**6. Why is disk scheduling different from CPU scheduling?**

Disk scheduling tries to minimize mechanical latency — seek time and rotational delay — by ordering requests intelligently. CPU scheduling focuses on allocating processor time among runnable threads. The objectives differ: disk scheduling often optimizes head movement and throughput, while CPU scheduling balances latency, fairness, and utilization.

**Follow-up:** Do elevator algorithms still matter for SSDs?**

**Follow-up answer:** Less in the mechanical sense, because SSDs have no moving head. The storage stack still queues and reorders I/O for parallelism, fairness, and device efficiency, but seek-time minimization is not the dominant rationale.

**7. What is a file-system inode?**

An inode is a metadata structure that describes a file: its size, ownership, permissions, timestamps, and pointers to data blocks. A directory maps a name to an inode number. The inode is separate from the name, which is why a file can have multiple hard links and why deleting a name does not necessarily delete the file's data while another reference exists.

**Follow-up:** Are directories just files?**

**Follow-up answer:** In many file systems, a directory is a special file whose contents map names to inode numbers. The abstraction is implementation-specific, but the conceptual separation between namespace entries and file metadata is useful.

**8. What is a memory leak in a managed runtime?**

A memory leak is a retention bug: the program keeps a reference to data it no longer needs, so the garbage collector cannot reclaim it. A static cache that grows without bound, an unremoved listener, or a thread-local value that outlives its request are common examples. The GC is not failing; the object is still reachable.

**Follow-up:** Does calling `System.gc()` fix a leak?**

**Follow-up answer:** No. It may encourage a collection, but it does not make unreachable objects reachable or remove unintended references. The fix is to bound the cache, remove references, or change the object's lifecycle.

**9. What is garbage collection?**

Garbage collection is automatic reclamation of heap memory. A tracing collector starts from GC roots and marks reachable objects; unmarked objects are unreachable and can be reclaimed. Generational collectors exploit the observation that many objects die young by collecting a young generation frequently and promoting survivors.

**Follow-up:** Does the GC reclaim objects as soon as they become unreachable?**

**Follow-up answer:** Not necessarily. Reclamation happens when the collector runs and determines that the objects are unreachable. An object may remain in memory for a while after its last reference disappears.

**10. What are the main JVM memory regions?**

The Java heap holds objects and is shared by threads. Each thread has a stack for frames and local variables. The JVM also has program-counter registers, native method stacks, metaspace for class metadata, a code cache for JIT-compiled code, and native/direct memory outside the heap. These regions have different lifetimes and management strategies.

**Follow-up:** Is `-Xmx` the total memory used by the JVM?**

**Follow-up answer:** No. `-Xmx` bounds the Java heap; thread stacks, metaspace, the code cache, direct buffers, and native libraries also consume memory. A container limit applies to the whole process, not just the heap.

### Intermediate

**11. Why can a write-back cache create coherence problems?**

If one core writes a cached line and another core reads the same line from its private cache, the second core may see an old value unless the hardware propagates the update or invalidates the other copy. Cache-coherence protocols solve this by tracking line states and exchanging invalidations or updates. The programmer still relies on the language memory model for ordering and visibility guarantees.

**Follow-up:** Is cache coherence the same as memory consistency?**

**Follow-up answer:** They are related but distinct. Coherence concerns whether different caches agree on the value of one location. Memory consistency concerns the order in which reads and writes to different locations become visible. A system can have coherent caches but still allow certain reorderings unless the programming model constrains them.

**12. When is buffering not helpful?**

Buffering does not reduce the total amount of work; it changes the timing. If the consumer is permanently slower than the producer, a bounded buffer eventually fills and the producer must block or drop data. An unbounded buffer merely postpones the problem and can turn it into memory exhaustion. Buffering is most useful when the rate difference is temporary or bursty.

**Follow-up:** What should happen when a bounded buffer is full?**

**Follow-up answer:** The system needs an explicit policy: block the producer, reject the request, drop the oldest or newest item, or apply backpressure upstream. The choice depends on the data's importance and the user-visible behavior. "Wait forever" is rarely a good default.

**13. Why can disk scheduling improve throughput without changing the device?**

The device's mechanical latency depends on the sequence of requests. Ordering requests to reduce head movement can shorten total service time, especially on rotating media. A scheduler can also merge adjacent requests and prioritize latency-sensitive I/O. The improvement comes from better use of the existing hardware, not from making the disk physically faster.

**Follow-up:** Why can aggressive reordering hurt some workloads?**

**Follow-up answer:** Reordering can increase waiting time for individual requests, causing missed deadlines or poor interactive responsiveness. A scheduler that optimizes aggregate throughput may starve latency-sensitive I/O. Production systems often use multiple queues or priority classes.

**14. How does journaling improve crash consistency?**

A journaling file system records intended metadata changes in a log before applying them. After a crash, recovery can replay completed log entries or discard incomplete ones, avoiding a half-updated metadata structure. The journal does not necessarily protect user data contents; it protects the file system's structural invariants.

**Follow-up:** Is journaling the same as replication?**

**Follow-up answer:** No. Journaling protects against inconsistent on-disk metadata after a crash. Replication copies data to another system for availability or durability. A journaled file system on a single disk can still lose data if the disk fails.

**15. Why can a memory leak occur without a static collection?**

A leak is any unintended retention. A listener registered on a long-lived event bus, a thread-local value, a cache entry, or a closure that captures a large object can keep data alive. The reference may originate from application code rather than a global field. Heap analysis traces the reference path to a GC root.

**Follow-up:** Is a bounded cache still a leak?**

**Follow-up answer:** Not necessarily. A bounded cache intentionally retains a limited amount of data; once it reaches its bound, old entries are evicted. The concern is unbounded growth or a bound so large that memory pressure becomes unacceptable.

**16. Why can a stop-the-world pause hurt latency even if the average throughput is fine?**

A pause stops all application threads for a period. Even if pauses are infrequent, a single long pause can exceed a latency service-level objective and cause a timeout. Throughput averages can hide this tail behavior. Collectors with concurrent phases may reduce pause time at the cost of CPU overhead or complexity.

**Follow-up:** Is a longer GC pause always caused by more heap?**

**Follow-up answer:** Not necessarily. Heap size, object graph shape, allocation rate, reference structure, and collector phase all matter. A larger heap can reduce collection frequency but sometimes increase the time spent in a major collection.

### Advanced

**17. Why can a file be deleted while its disk space is not immediately reclaimed?**

On Unix-like file systems, deleting a name removes the directory entry, but an open file descriptor keeps the inode and its data blocks alive. The space is reclaimed when the last reference is closed. This is why a process can continue reading an unlinked file and why monitoring open deleted files can be important in production.

**Follow-up:** How would you find such files in a live system?**

**Follow-up answer:** On Linux, tools such as `lsof` can list open file descriptors and their deleted paths; file-system and process metrics can reveal space that is not accounted for by visible files. The exact tooling depends on the platform.

**18. Why can a DMA transfer be dangerous if the buffer is freed too early?**

The device may still be reading from or writing to the buffer after the CPU has freed or reused it. That can corrupt memory or cause a use-after-free. The OS must keep the buffer valid until the transfer completes and handle the completion interrupt before releasing it. Cache coherence and memory barriers may also be required so the CPU sees the device's writes correctly.

**Follow-up:** Does an IOMMU solve this?**

**Follow-up answer:** An IOMMU adds address translation and protection for device DMA, which can contain faults or malicious devices. It does not by itself solve buffer-lifetime bugs; the driver must still manage synchronization and ownership.

**19. Why can a generational GC promote an object and then later collect it?**

Promotion is an optimization based on survival, not a promise that the object will live forever. An object that survives several young-generation collections may be promoted to the old generation, but it can still become unreachable later. A major collection can reclaim it. Promotion changes the collection strategy, not the reachability semantics.

**Follow-up:** Can promotion cause premature collection?**

**Follow-up answer:** Promotion itself does not collect the object; it moves it to a different generation. A later collection may reclaim it if no roots reach it. The risk is spending time promoting objects that die soon afterward, which is a workload-dependent efficiency issue.

**20. Why can a cache improve throughput while increasing consistency risk?**

A cache avoids repeated slow access, but its copy can diverge from the source of truth. If the underlying data changes, the cache may serve stale values until invalidation or expiration. The faster path is therefore also a consistency decision. Cache invalidation, TTLs, and write-through policies determine how stale the copy can be.

**21. Why can a cache line be larger than the data a program needs?**

Caches fetch blocks because spatial locality makes neighboring data likely to be useful. A line larger than the immediate access amortizes the cost of a miss, but it also brings data that may never be used. The optimal line size balances miss latency and bandwidth against cache pollution and wasted transfer.

**Follow-up:** Can a cache line cause false sharing?**

**Follow-up answer:** Yes. If two threads write to different variables that happen to occupy the same cache line, the line may bounce between cores even though the data is logically separate. This is false sharing, and it can degrade performance in fine-grained concurrent code.

**22. Why is spooling still relevant in modern systems?**

Spooling persists wherever a device or service needs a stable queue and cannot safely process overlapping requests. Print spoolers are the classic example, but job schedulers, message queues, and device command queues use the same idea. The disk or durable store provides a buffer that survives process restarts and lets producers and consumers operate at different rates.

**Follow-up:** What is the main risk of spooling?**

**Follow-up answer:** The queue can grow without bound, hiding a slow consumer and consuming disk space. A spool also introduces ordering and cleanup questions: failed jobs, retries, and partial output must be handled explicitly.

**23. Why can a file system's directory structure be slower than reading a flat list of files?**

Directory lookup may require searching a data structure, updating metadata, and resolving multiple components of a path. A flat namespace can be faster for simple enumeration but is harder to organize and secure. Hierarchical directories trade some lookup complexity for human-readable organization, permissions, and containment.

**Follow-up:** Does a deep directory hierarchy always hurt performance?**

**Follow-up answer:** Not necessarily. Many file systems use efficient indexing structures for directories, and caching helps repeated lookups. The cost depends on the implementation, the size of the directory, and the access pattern.

**24. Why can a garbage collector not simply free every object whose reference count reaches zero?**

Reference counting can reclaim immediately, but it struggles with cycles: two objects that reference each other keep their counts above zero even when they are unreachable from the program. Tracing collectors mark from roots and can reclaim cyclic garbage. Some runtimes combine reference counting with cycle detection, but the basic limitation remains.

**Follow-up:** Does tracing collection have a disadvantage?**

**Follow-up answer:** It typically requires pausing or coordinating with application threads to traverse the object graph, and it may retain unreachable objects until the next collection. Reference counting spreads the cost across assignments but can introduce overhead and cycle problems.

**25. Why is measuring only the heap size insufficient when diagnosing memory pressure?**

A process's memory footprint includes the heap, thread stacks, metaspace, code cache, direct buffers, native libraries, and OS page tables. A JVM can have a modest heap and still exhaust a container limit because of native allocations or many threads. Conversely, a large virtual heap reservation may not consume physical memory if most pages are untouched. The diagnosis needs resident memory, allocation behavior, and the relevant region metrics.
