# Chapter 1 — What the Operating System Actually Does

The operating system is not a program you invoke; it is the layer that makes every other program's assumptions true. Interviewers test whether you understand it as a resource manager with a security boundary, not as a collection of utilities.

## The mechanism

An OS performs four jobs at once. **Multiplexing** lets many processes share one CPU, one memory, and one disk by switching between them. **Isolation** guarantees that a bug in one process cannot silently corrupt another's state. **Abstraction** presents a stable interface — files, sockets, virtual memory — over hardware that varies wildly. **Policy** decides who gets resources, in what order, and under what conditions.

Privilege is enforced by hardware. CPUs provide at least two modes: **user mode**, where ordinary instructions run and privileged ones trap, and **kernel mode**, where the OS can execute privileged instructions, touch physical memory, and reprogram interrupt controllers. The boundary is not a convention; the CPU refuses the instruction and transfers control to the kernel.

A **system call** is the controlled doorway between modes. User code places arguments in registers (or on the stack), executes a trap instruction, and the kernel validates everything before acting. The call is a function call with a security check in the middle: the kernel must treat every pointer as hostile until it has validated it. This is why `read()` can fail with `EFAULT` — the kernel checked the user buffer and found it unmapped.

**Interrupts** are how the kernel learns about events it did not ask for: a timer tick, a packet arriving, a disk completing a transfer. The CPU saves a small amount of state, jumps to a handler, and returns. Handlers must be short, because they run with interrupts disabled or with limited scheduling. Long work is deferred to a **bottom half** (softirq, work queue, or thread) so the rest of the system keeps making progress.

**Exceptions** look like interrupts but come from the instruction stream: a page fault, a divide-by-zero, a system call. The distinction matters diagnostically. An interrupt means "the world changed"; an exception usually means "this instruction could not complete as written," and the kernel may either fix it (demand paging) or kill the process.

## Where it breaks

The naive picture — "the OS gives each process its own machine" — hides the coupling. Virtual memory pages are shared, page tables are per-process but backed by shared physical frames, and page faults cause global lock contention. Isolation is also leaky in performance: cache behavior, NUMA placement, and noisy neighbors affect co-located workloads even when memory is protected. And system calls are not free; context switches plus cache pollution explain why syscall-heavy designs need batching (e.g., `io_uring`, `sendmmsg`) rather than one call per operation.

## Interview answer

"The OS is the privileged layer that multiplexes hardware among processes and enforces isolation. User code runs unprivileged; it requests services through system calls, which trap into the kernel, and the kernel validates every argument before acting. Hardware interrupts let devices signal the kernel asynchronously, and exceptions report instructions that cannot complete — a page fault being the useful case, where the kernel loads the missing page and restarts the instruction. Architecturally, most systems are monolithic or hybrid: a core kernel with loadable modules, rather than a strict microkernel, because the performance and complexity trade-offs of crossing address-space boundaries for every driver are severe."

## Traps

- **"The OS manages memory"** — true but incomplete. The interesting part is virtual-to-physical translation, protection bits, and the policy for reclaiming frames.
- **"A system call is just a function call"** — the trap-and-validate step is the whole point; it also explains why syscall costs dominate in hot paths.
- **"Interrupts are errors"** — most interrupts are routine events; exceptions are the ones tied to a specific instruction.

## Key terms

- **Privilege modes** — user vs. kernel execution levels enforced by the CPU.
- **Trap / system call** — a deliberate transfer of control into the kernel.
- **Interrupt vector** — the table mapping a hardware or software event to its handler.
- **Bottom half** — deferred work that runs after the immediate interrupt handler returns.
- **Monolithic vs. microkernel** — one privileged image vs. a minimal kernel with services in separate address spaces.

## Questions

**1. Why can't a user program simply call a kernel function directly?** — The call would execute with user privileges, so the CPU would refuse privileged instructions; worse, the kernel's internal invariants assume validated inputs. The trap instruction is what changes the mode and routes control safely.

*Follow-up:* What happens if the kernel trusts a user pointer? — It reads or writes memory outside the intended buffer, which is a correctness bug and potentially a privilege-escalation vulnerability.

**2. What is the difference between an interrupt and an exception?** — Interrupts are asynchronous events from outside the instruction stream; exceptions are synchronous consequences of executing an instruction. Both transfer control to the kernel, but only exceptions are tied to a specific instruction that may be restarted or terminated.

*Follow-up:* Can an interrupt handler be preempted? — On most systems, no while interrupts are disabled; a handler runs with scheduling typically deferred, which is exactly why it must stay short.

**3. Why does the kernel need its own stack?** — The user stack may be exhausted, corrupted, or deliberately malformed. Switching to a known-good kernel stack keeps the handler's state independent from anything user code controls.

*Follow-up:* How does the kernel know which stack to use? — The CPU or the kernel's per-thread state records it; on entry the kernel switches to a saved kernel stack pointer.

**4. What problem does a microkernel solve, and what does it cost?** — It moves services (drivers, filesystems) out of the privileged core so that a driver crash does not take down the machine. The cost is inter-process communication for every operation that previously was a direct function call, plus more complexity in scheduling and shared-memory management.

*Follow-up:* Why are monolithic kernels still common? — Path length matters: a direct call inside the kernel is cheaper than a message round trip, and most security boundaries are enforced by user/kernel separation rather than by isolating every driver.

**5. Name two resources the OS multiplexes and one mechanism for each.** — CPU time (scheduling and time slicing) and network sockets (buffering plus per-socket queues). Memory is multiplexed by mapping virtual pages onto shared physical frames.

*Follow-up:* What makes multiplexing more than just "sharing"? — It requires isolation, fairness policy, and a way to reclaim resources when a consumer misbehaves.