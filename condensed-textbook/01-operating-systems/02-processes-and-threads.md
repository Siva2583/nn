# Chapter 2 — Processes, Threads, and Concurrency

A process is the unit of isolation and resource ownership; a thread is the unit of scheduling. Confusing the two produces wrong answers about memory, failure, and parallelism.

## The mechanism

When the kernel loads a program, it creates a **process**: an address space, a set of file descriptors, credentials, and at least one thread of execution. The kernel's bookkeeping structure — the **process control block** — holds the saved register state, memory-map pointers, scheduling metadata, and signal dispositions. The PCB is kernel memory; user code never sees it, which is why "reading the PCB" is not a thing application programmers can do.

Processes move through a small state machine: *new* (being created), *ready* (eligible to run), *running*, *waiting* (blocked on I/O or a lock), and *terminated*. A **context switch** saves the outgoing thread's registers and stack pointer and restores another's. The switch itself is cheap in instructions and expensive in cache effects: the working set of the next thread is no longer hot.

**Threads** share one address space — heap, file descriptors, signal handlers — while each keeps its own stack, registers, and thread-local state. That sharing is the source of their efficiency and their hazards. Two threads can communicate through a pointer with no copy, but they can also corrupt each other's data without a single system call.

Concurrency and parallelism are different properties. **Concurrency** means tasks make progress in interleaved fashion; **parallelism** means they execute at the same instant on different cores. A single-core machine can run ten threads concurrently; only a multi-core machine runs them simultaneously. The distinction matters for reasoning about races: a race exists whenever correctness depends on timing, even if only one core exists.

## Where it breaks

Forking a multithreaded process is treacherous: only the calling thread survives in the child, and locks held by vanished threads stay locked. Thread pools hide queueing problems: unbounded queues convert latency spikes into memory growth, while tiny pools serialize work and produce timeouts that look like network failures. And "just add a thread" stops scaling once memory bandwidth or lock contention dominates; beyond that, throughput falls as threads are added.

## Interview answer

"A process owns its address space and resources; threads are schedulable units inside it that share that address space. The kernel schedules threads, not processes, so a process with four runnable threads gets four slices of CPU. Sharing makes communication cheap — a pointer instead of a copy — but it also means one thread's write can corrupt another's assumption, so correctness depends on synchronization. In Java, each thread has its own stack and program counter but a shared heap, which is why the JVM's garbage collector and memory model have to reason about concurrent access."

## Traps

- **"Threads are lighter than processes, so always prefer them."** Threads avoid address-space setup, but they share failure modes: one segfault kills the whole process.
- **"Concurrency equals parallelism."** A single-core machine interleaves; it does not run simultaneously.
- **"A context switch is free."** The register save is small; the cache and TLB disturbance is the real cost.

## Key terms

- **PCB** — per-process kernel metadata: state, registers, memory map, credentials.
- **Context switch** — saving one thread's execution state and restoring another's.
- **Thread-local storage** — per-thread data that lives alongside shared globals.
- **Race condition** — a correctness bug whose outcome depends on interleaving.
- **Data race** — unsynchronized concurrent access to the same location where at least one write occurs.

## Questions

**1. Why does a thread need its own stack?** — Each thread has its own call chain and local variables; a shared stack would make return addresses and locals collide. The heap can be shared because objects are explicitly allocated and referenced.

*Follow-up:* What else is per-thread? — Registers, the program counter, and thread-local storage; signal masks and error numbers also vary by thread.

**2. What is the difference between blocking and spinning?** — Blocking yields the CPU and resumes via a wake-up; spinning burns cycles waiting. Blocking is right for long waits; spinning can be right for very short critical sections on multi-core hardware, which is why adaptive mutexes exist.

*Follow-up:* Why can spinning hurt throughput? — It consumes a core that could run other work and can cause priority inversion if the spinner has lower priority than the lock holder.

**3. What happens to a process's threads when the process exits?** — All threads terminate; the kernel reclaims the address space. A thread cannot outlive its process, which is why detached "fire-and-forget" threads in Java must finish before the JVM shuts down.

*Follow-up:* How does a process become a zombie? — It exits, the kernel keeps its exit status until the parent reaps it; the slot is freed only after `wait`.

**4. Why is fork() expensive in theory but often cheap in practice?** — Copying page tables is O(pages), but copy-on-write defers actual copying until a page is written, so the common case shares frames until touched.

*Follow-up:* What is the risk? — A write-heavy child touches many pages, turning the deferred copy into real copying plus page-fault overhead.

**5. How would you diagnose a thread leak?** — Count live threads over time against expected pool size; stack dumps show blocked or parked threads; repeated task submissions that never complete usually indicate a pool whose workers are stuck.

*Follow-up:* What is the difference between a leak and a large pool? — A leak grows without bound as requests arrive; a large pool is stable but may still cause contention.