# Chapter 6 — Memory Management

Virtual memory gives every process the illusion of a private, contiguous address space. The machinery behind that illusion — page tables, translation caches, fault handling — is what interviewers probe.

## The mechanism

A **page table** maps virtual pages to physical frames. The CPU walks it via the MMU on every memory access; a **TLB** caches recent translations so that most accesses never reach memory for a table lookup. A TLB miss triggers a page-table walk, which is cheap compared to a disk read but expensive compared to a cache hit.

A **page fault** is not an error. When a page is not resident, the MMU traps to the kernel, which finds a free frame, loads the page from disk or zeroes it for demand-zero allocations, updates the table, and restarts the instruction. This is **demand paging**: pages arrive only when touched, which is why a program can start with a 100 MB heap and use 2 MB.

**Replacement policies** decide which resident page to evict. True LRU is expensive to maintain; real systems approximate it with reference bits (clock/second-chance) or working-set heuristics. The choice matters because a bad policy thrashes — repeatedly evicting pages that are about to be needed.

**Thrashing** is the failure mode: the working set of all runnable processes exceeds available frames, so the system spends its time paging instead of computing. The remedy is fewer runnable processes, not faster disks.

**Segmentation** divides memory into logical units (code, stack, heap) with variable sizes; **paging** divides it into fixed-size frames. Modern systems use paging for translation and may expose segments for protection, but the page is the unit of movement and protection.

## Where it breaks

Virtual memory also creates subtle bugs. A `fork()` of a large process duplicates page tables; copy-on-write keeps it cheap until writes spread. A missing `MAP_POPULATE` or a hostile access pattern can turn a supposedly lazy allocation into a storm of faults. And overcommitting memory — promising more virtual address space than RAM plus swap — can produce a kill at allocation time rather than at write time.

## Interview answer

"Virtual memory decouples the address the CPU uses from the frame in physical memory. The MMU walks per-process page tables, with the TLB caching recent translations. A fault means the page is not resident; the kernel loads it, updates the table, and restarts the instruction, which is why demand paging works. Replacement is approximate LRU because exact LRU is too costly. When the combined working set exceeds available frames, the system thrashes — it spends its time swapping rather than computing — and the fix is to reduce concurrency or add memory, not to tune the disk."

## Traps

- **"A page fault is a crash."** Only an invalid access is fatal; a valid access to a non-resident page is routine.
- **"Virtual memory is just swap."** Swap is one backing store; the abstraction exists even with no swap file.
- **"LRU is what the kernel uses."** It is approximated; clock-style algorithms dominate for cost reasons.

## Key terms

- **Page / frame** — the virtual and physical units of the same fixed size.
- **TLB** — translation cache inside the MMU.
- **Demand paging** — loading pages on first touch.
- **Thrashing** — performance collapse from excessive paging.
- **Copy-on-write** — sharing pages until one side writes.

## Questions

**1. Why is a TLB essential?** — Without it, every memory access would require one or more additional memory accesses to walk the page table, multiplying latency.

*Follow-up:* What invalidates TLB entries? — Context switches, explicit unmap operations, and page-table changes; kernels use ASIDs or flushes to manage this.

**2. How does the kernel handle a write to a read-only page?** — It traps, checks whether the mapping is copy-on-write or shared, then either copies the page or enforces protection and delivers SIGSEGV.

*Follow-up:* Where does copy-on-write appear in practice? — `fork()` and snapshot-style duplication of process memory.

**3. What causes thrashing?** — The sum of active working sets exceeding available frames, so evictions immediately precede re-references.

*Follow-up:* What is the immediate remedy? — Reduce the number of runnable processes or increase memory; adding CPU does not help.

**4. Why is the stack contiguous while the heap is fragmented?** — The stack grows and shrinks predictably at the top of the address space; the heap is allocated in arbitrary order and freed in arbitrary order, so fragmentation is inherent.

*Follow-up:* How do allocators cope? — Size-class free lists and compaction (where available) trade fragmentation against relocation cost.

**5. What is the difference between a page fault and a segmentation fault?** — A page fault is a normal, recoverable trap for demand paging; a segmentation fault is an invalid access that the kernel cannot resolve and terminates the process.