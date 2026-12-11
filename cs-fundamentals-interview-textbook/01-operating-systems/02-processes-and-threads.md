# Chapter 2 — Processes, Threads, and Concurrency

## 2.1 Program, process, and thread

A **program** is a passive collection of instructions and data stored on disk: an executable file, a class file, or a script. A **process** is a program in execution. The OS creates a process when a program is loaded, assigns it a virtual address space, and gives it one or more execution contexts. A **thread** is the smallest unit of execution that the scheduler can independently dispatch. A process contains at least one thread; a multithreaded process contains several.

The distinction matters because interview questions often use "program," "process," and "thread" loosely. A Java application is one OS process while it runs, but it may contain many Java threads. A `java` command starts a process; the JVM inside that process creates and manages threads. The OS does not see Java methods or objects as scheduling units; it sees threads and processes.

A useful analogy is a restaurant kitchen. The **program** is the recipe book. A **process** is a kitchen that is currently cooking a particular meal: it has its own workspace, ingredients, and equipment reservations. A **thread** is one cook working in that kitchen. Multiple cooks share the kitchen's oven and refrigerator, but each has their own cutting board, utensils, and task list. If one cook makes a mistake with a shared pot, other cooks are affected; if one cook needs a new cutting board, the others can keep working. The analogy is not perfect, but it captures the key distinction between shared resources and per-thread execution state.

## 2.2 The process control block

The OS cannot manage a process without kernel bookkeeping. That bookkeeping is traditionally represented by a **process control block (PCB)**. The PCB is not a user-visible object; it is an internal kernel structure. Its contents vary by OS, but typically include:

- **Process identity:** a unique process ID, parent process ID, and credentials.
- **Scheduling state:** process state, priority, scheduling queue links, and CPU time accounting.
- **CPU context:** the program counter, stack pointer, general-purpose registers, and condition flags that must be restored when the process runs again.
- **Memory management:** pointers to the process's page tables, address-space metadata, and memory limits.
- **Resource ownership:** open file descriptors, sockets, child processes, and other handles.
- **Signals and accounting:** pending signals, signal dispositions, and resource usage.

The PCB is the kernel's "save file" for the process. When the process is not running, the kernel keeps its execution context in the PCB or a related structure. When it is scheduled, the kernel restores that context onto the CPU. In user space, you cannot inspect or modify the PCB directly; doing so would be a privilege violation.

## 2.3 Process states and transitions

Processes move through a small set of states. The exact names vary, but the standard model is useful:

```text
        +--------+
        |  new   |
        +--------+
             | admission / creation
             v
        +--------+       dispatch        +--------+
        | ready  | --------------------> | running|
        +--------+ <-------------------- |        |
             ^                           +--------+
             |                              |
             | wakeup                       | timeout / preemption
             |                              v
             |                         +---------+
             +-------------------------| waiting |
                                      | (blocked)|
                                      +---------+
                                            |
                                            | event occurs
                                            v
                                         ready
```

- **New:** The process is being created. The kernel has allocated some structures but may not yet be ready to run.
- **Ready:** The process is eligible to run and is waiting for a CPU. It has all the resources it needs except processor time.
- **Running:** The process's instructions are executing on a CPU core.
- **Waiting/blocked:** The process is alive but cannot proceed until a specified event occurs: I/O completion, a lock becoming available, a timer, a message, or a child process exiting.
- **Terminated:** The process has finished or been killed; its resources are being reclaimed.

Transitions are caused by events:

- **Admission:** the OS accepts a new process into the system.
- **Dispatch:** the scheduler selects a ready process and moves it to running.
- **Preemption:** a timer interrupt or higher-priority process causes the running process to return to ready.
- **Blocking:** the process requests something it cannot immediately obtain, so it moves to waiting.
- **Wakeup:** the event occurs; the process moves from waiting to ready.
- **Termination:** the process exits or is signaled to terminate.

A process can be ready to run but not currently running because another process owns the CPU. This distinction is central to scheduling: the scheduler does not magically make a process execute; it chooses among ready processes when CPU time becomes available.

### Blocking is not the same as busy waiting

A blocked process consumes no CPU while waiting. A busy-waiting process spins in a loop, repeatedly checking a condition, and consumes CPU time. Blocking is usually preferable for I/O and long waits because the kernel can run other work. Busy waiting can be reasonable for very short, high-performance synchronization where the expected wait is tiny, but it becomes wasteful if the wait is long or the process could be descheduled.

## 2.4 Creation, termination, zombies, and orphans

Process creation usually involves cooperation between the OS and the program. On Unix-like systems, `fork()` creates a child process that is a copy of the parent's address space; `exec()` then replaces the child's program image with a new program. The child inherits many resources — open file descriptors, environment variables, working directory — while receiving its own address space and process identity. On Windows, process creation is a more direct API, but the underlying idea is similar: the OS creates an execution context and loads a program image.

Termination can be voluntary or forced. A process may exit normally after `main` returns or after an explicit exit call. It may also be terminated by a signal, an uncaught exception that escapes the runtime, a failed security check, or an administrative kill. When a process exits, the kernel reclaims its memory, closes its file descriptors, removes it from scheduling queues, and notifies its parent. Open files are usually closed; buffered data may be lost unless it was flushed. The OS does not generally save the process's heap or reconstruct its state.

Two special relationships are worth knowing:

- **Zombie process:** A child has terminated, but its parent has not yet read its exit status. The child's process table entry remains so the parent can retrieve the result. The zombie consumes a small amount of kernel metadata, not its former memory. If many zombies accumulate, the parent is not reaping them, and the process table can eventually be exhausted.
- **Orphan process:** A process whose parent has terminated. The OS reassigns it to a suitable ancestor, often an init or systemd process, which reaps it when it exits. An orphan is not inherently dangerous; it simply has a different parent.

In production, zombie processes often indicate a supervisor or parent process that is not waiting for its children. Container entrypoints and process managers need to handle child-process cleanup deliberately.

## 2.5 Context switching

A **context switch** is the act of saving one execution context and restoring another so that the CPU can run a different thread or process. At a minimum, the switch involves saving the current program counter and registers, updating scheduler state, selecting the next entity, and restoring its saved registers. If the switch crosses process boundaries, the kernel also changes the memory-translation context and may flush or tag TLB entries.

The cost of a context switch is not just the few instructions that save registers. It includes:

- scheduler bookkeeping and cache pressure;
- changes to virtual memory mappings and TLB state;
- possible cache and branch-predictor disruption;
- the indirect cost of losing locality in the instruction and data caches.

A context switch is therefore not free, and it is not the same as a function call. It is also not the same as blocking on I/O: a process can block without another process immediately taking its place, and a context switch can occur between two runnable threads even when neither is blocked.

### Why context switches are expensive

Modern CPUs rely heavily on caches and speculative execution. When a thread runs for a while, its instructions, data, and branch history are warm in the CPU's caches. A context switch introduces another thread whose working set may be different. The processor may waste cycles fetching new instructions and data and mispredicting branches. This cost is especially noticeable in workloads that switch very frequently.

### Voluntary and involuntary switches

A **voluntary context switch** occurs when a thread yields, blocks on I/O, or calls a sleeping operation. An **involuntary switch** occurs when the scheduler preempts a running thread, typically after a timer interrupt or because a higher-priority thread becomes runnable. The distinction is useful for performance analysis: a workload with many involuntary switches may be contending for CPU or suffering from too-small time slices; a workload with many voluntary switches may be I/O-bound or waiting on locks.

## 2.6 Threads: shared execution contexts

A thread is an execution path inside a process. Multiple threads in the same process share the process's address space, including the heap, global variables, open file descriptors, current working directory, and many runtime resources. Each thread has its own:

- program counter and register set;
- call stack;
- thread-local storage;
- signal mask and pending signals (implementation-dependent);
- scheduling state and thread ID.

The shared address space is what makes threads convenient: threads can communicate by reading and writing shared variables without explicit IPC. It is also what makes threads dangerous: a shared write can be observed or interleaved by another thread, producing a race condition. Chapter 4 examines synchronization in detail.

The stack deserves special attention. The stack holds local variables, method-call frames, and return addresses. Each thread needs a separate stack because its call history is independent. If two threads shared a stack, one thread's function return could pop another thread's frame. The heap, by contrast, is shared because it is where objects live and where the program's shared state often resides.

### Thread creation and lifetime

Creating a thread is usually cheaper than creating a process because the OS does not need to build a new address space from scratch. The new thread can share the parent's memory mappings and resources. But "cheaper" is relative: thread creation still involves kernel bookkeeping, stack allocation, and synchronization. Destroying a thread also requires care, especially if other threads hold references to its stack or objects.

A thread may terminate by returning from its entry function, by throwing an uncaught exception, or by an explicit termination mechanism. In Java, a thread's `run()` method returning ends that thread; the JVM does not necessarily terminate the whole process if other non-daemon threads remain. Threads can be daemon or non-daemon, and the JVM waits for non-daemon threads at shutdown.

## 2.7 User-level, kernel-level, and hybrid threads

Threads can be implemented at different layers.

### User-level threads

In a **user-level threading** model, a runtime library creates and schedules threads entirely in user space. The kernel sees only one process, or one kernel thread, for the entire user-level thread pool. The library saves and restores user-space registers and maintains its own run queue.

Advantages:

- Thread creation and switching can be very fast because they avoid kernel transitions.
- The runtime can implement scheduling policies tailored to the application.

Disadvantages:

- The kernel is unaware of the individual threads. If one user-level thread makes a blocking system call, the entire process may block, because the kernel sees only the process's single kernel thread.
- A user-level thread cannot run in parallel on multiple cores unless the runtime maps multiple kernel threads underneath it.
- A crash or blocking call in one thread can affect the whole process.

### Kernel-level threads

In a **kernel-level threading** model, the OS scheduler knows about each thread. The kernel can schedule different threads onto different cores, and a blocking system call in one thread need not block the others. This is the model most general-purpose operating systems use for application threads.

Advantages:

- True parallelism across cores.
- Blocking calls are isolated to the calling thread.
- The kernel can prioritize threads and enforce CPU limits.

Disadvantages:

- Thread creation and switching require kernel transitions and are generally more expensive.
- The kernel's scheduling decisions may not match the application's preferred policy.

### Hybrid models

A **hybrid** or many-to-many model maps multiple user-level threads onto a smaller or equal number of kernel threads. The runtime can multiplex user threads over kernel threads, potentially combining fast user-level scheduling with kernel-level parallelism. The design space is complex: the runtime must handle blocking calls, stack management, and wake-up semantics carefully. Modern runtimes often choose simpler mappings because the complexity of hybrid models is easy to underestimate.

## 2.8 Multicore execution, concurrency, and parallelism

A **uniprocessor** has one CPU core. A **multicore** processor has several cores that can execute instructions at the same time. This distinction matters because concurrency and parallelism are not the same thing.

**Concurrency** means that multiple tasks are in progress during a period; their lifetimes overlap. A single-core system can interleave tasks so quickly that they appear simultaneous. **Parallelism** means that multiple tasks are literally executing at the same instant on different cores. Concurrency is about structure and progress; parallelism is about simultaneous physical execution.

A useful analogy is a single-lane road with several cars. The cars can be on the road at the same time (concurrent), but only one can pass a given point at a time. A multi-lane highway allows several cars to move past the same point simultaneously (parallel). Adding lanes can increase throughput, but only if the traffic can actually be divided into independent streams.

### Why more cores do not automatically make a program faster

Amdahl's law describes the limit: if part of a workload must run serially, the maximum speedup from adding cores is bounded. A program that spends 90% of its time in a parallelizable phase and 10% in a serial phase cannot become more than ten times faster, no matter how many cores are added. Real programs also have synchronization, memory bandwidth, and I/O limits. Adding threads can increase contention and context-switch overhead, making a program slower than a well-tuned single-threaded version.

### Shared-memory multicore and caches

On multicore systems, each core may have private caches. A write by one core may not be immediately visible to another core's cache unless the hardware coherence protocol propagates it. This is why memory-model questions matter. In Java, the Java Memory Model defines visibility and ordering guarantees for threads; in C and C++, the language memory model and atomic operations play a similar role. "The variable is in shared memory" does not by itself guarantee that one thread sees another thread's write promptly or that a compound update is atomic.

## 2.9 Threads in Java: platform threads and virtual threads

Java's threading model is worth separating from the OS model because interviews often mix them.

A **platform thread** in Java is the traditional `Thread` abstraction. In most JVM implementations, platform threads map closely to operating-system threads. Creating many platform threads has a kernel-level cost: each thread needs a kernel scheduling entity and typically a separate stack. A server that creates one platform thread per request can exhaust memory or spend significant time context-switching under high load.

A **virtual thread** is a JVM-level abstraction introduced in modern Java. Virtual threads are lightweight, JVM-managed execution contexts. Many virtual threads can be multiplexed over a smaller number of carrier platform threads. When a virtual thread performs a blocking I/O operation, the JVM can unmount it from its carrier thread so another virtual thread can run. Virtual threads are not a replacement for OS threads at the kernel level; they are a scheduling and resource-management layer above them. They make it practical to write straightforward blocking-style code for many concurrent tasks, but they do not make CPU-bound work free: CPU-bound virtual threads still compete for carrier threads and CPU cores.

The distinction matters in interviews because "Java threads are lightweight" is not universally true. A platform thread is relatively heavy compared with a virtual thread; a virtual thread is not a separate kernel thread in the usual sense. The correct answer depends on which abstraction is being discussed.

## 2.10 A backend example: a request handler

Consider a Spring Boot controller method that reads from a database and calls an external service.

1. A TCP connection arrives. The kernel's network stack accepts the connection and makes the socket readable.
2. The application server's thread pool obtains a thread. That thread may be a platform thread mapped to an OS thread.
3. The thread reads the HTTP request, deserializes it, and invokes the controller.
4. The controller calls a repository method. The repository opens or reuses a database connection and sends SQL. The thread blocks while the database processes the query and returns rows.
5. The controller calls an external HTTP API. The thread blocks on the network response.
6. The response is written back to the socket, and the thread returns to the pool.

At any moment, thousands of such requests may be in flight. The server's ability to handle them depends on thread-pool sizing, blocking behavior, connection-pool limits, and the OS scheduler. If the pool has 100 threads and each request blocks on a slow database, the 101st request waits even if CPU cores are idle. This is a resource-contention problem, not merely a CPU problem. Virtual threads can change the economics of blocking by allowing many more in-flight tasks, but database connections and other bounded resources still impose limits.

## 2.11 How to explain this in an interview

A strong answer might say:

> "A process is an instance of a running program with its own virtual address space and kernel bookkeeping. A thread is an execution context inside that process; threads share the address space, heap, and open resources, but each has its own stack, registers, and program counter. The OS scheduler dispatches threads, not Java methods. In Java, platform threads are typically backed by OS threads, while virtual threads are a JVM-level multiplexing abstraction over a smaller number of carrier threads. The practical consequence is that threads make communication easy but also make data races possible; shared mutable state needs synchronization."

That answer distinguishes the levels without pretending they are identical. It also sets up the next chapters on synchronization and scheduling.

## 2.12 Common misconceptions

**"A thread is just a lightweight process."** A thread is lighter in the sense that it does not need a separate address space, but it shares memory and therefore has different isolation and failure characteristics. A bug in one thread can corrupt data used by every other thread.

**"More threads always improve performance."** Threads add scheduling, synchronization, and memory overhead. CPU-bound work may benefit from parallelism up to a point, but too many threads cause contention and context-switch costs. I/O-bound work may benefit from concurrency, but bounded resources such as database connections still constrain throughput.

**"If a thread blocks, the whole process blocks."** With kernel-level threads, only the blocking thread waits; other threads can run. With user-level threads mapped to a single kernel thread, a blocking system call can block the entire process. The statement is implementation-dependent.

**"A context switch always involves saving the entire memory of the process."** The kernel saves CPU context and changes address-space metadata; it does not copy the whole heap from one process to another. Memory is mapped, not serialized, during a switch.

**"Java virtual threads are the same as user-level threads."** Virtual threads are a modern JVM abstraction with specific mounting and unmounting behavior. They are not simply the classic user-level thread model, and they are not OS threads. The comparison is useful only if the differences are stated.

## 2.13 Key takeaways

- A process is a running program with its own address space and kernel metadata; a thread is an execution context within a process.
- The PCB stores the kernel's scheduling and execution bookkeeping.
- Process states describe the lifecycle from creation to termination; ready, running, and waiting are distinct.
- Context switches save and restore execution state and may have significant cache and TLB costs.
- Threads share memory and resources, which enables fast communication but requires synchronization.
- User-level threads are managed by a library; kernel-level threads are visible to the OS; hybrid models combine both.
- Concurrency is overlapping progress; parallelism is simultaneous execution. Multicore hardware enables parallelism but does not guarantee speedup.
- Java platform threads and virtual threads are different abstractions; virtual threads are multiplexed by the JVM and are not simply OS threads.

---

## Chapter 2 question bank

### Basic

**1. What is the difference between a program and a process?**

**Answer:** A program is a file or set of instructions; a process is a running instance of that program with its own address space, resources, and execution state.

**Plain-English explanation:** The recipe is not the meal. The executable on disk becomes an actual running program only when the OS loads it and gives it a process context.

**Follow-up:** Can the same program be running in multiple processes at once?

**Follow-up answer:** Yes. You can launch two instances of the same application; each gets a separate process, separate virtual address space, and separate open resources.

**2. What is a thread?**

**Answer:** A thread is an independently schedulable execution path inside a process. It has its own program counter, registers, and stack, while sharing the process's address space and resources.

**Plain-English explanation:** Threads are like multiple workers in the same kitchen: they share the kitchen but each has their own station and task.

**Follow-up:** Why does each thread need its own stack?**

**Follow-up answer:** Each thread has its own sequence of function calls and local variables. A shared stack would mix return addresses and local frames, making normal function calls impossible.

**3. What is a process control block?**

**Answer:** The PCB is the kernel's internal record for a process, containing its identity, scheduling state, CPU context, memory-management information, and owned resources.

**Plain-English explanation:** It is the kernel's notebook for that process. When the process is not running, the notebook holds the state needed to resume it.

**Follow-up:** Can application code read the PCB?**

**Follow-up answer:** Not directly. It is kernel data protected by privilege levels. Application-visible APIs expose selected information, such as process IDs or resource usage, but not the full PCB.

**4. What are the main process states?**

**Answer:** The usual model is new, ready, running, waiting/blocked, and terminated.

**Plain-English explanation:** A process is being created, eligible to run, currently running, waiting for an event, or finished.

**Follow-up:** Why is the ready state different from the waiting state?**

**Follow-up answer:** A ready process needs only CPU time; a waiting process is blocked on an event such as I/O or a lock and cannot run even if the CPU is idle.

**5. What is a context switch?**

**Answer:** A context switch is the kernel saving one execution context and restoring another so the CPU can run a different thread or process.

**Plain-English explanation:** It is the overhead of changing which task the CPU is currently working on.

**Follow-up:** Is a context switch the same as blocking on I/O?**

**Follow-up answer:** No. A process can block on I/O without a switch if no other runnable work exists, and a context switch can occur between two runnable threads without either blocking. Blocking is a state transition; switching is a scheduling action.

**6. What is a zombie process?**

**Answer:** A zombie is a terminated child whose parent has not yet collected its exit status. Its process-table entry remains, but its memory has been reclaimed.

**Plain-English explanation:** The child is finished, but the parent still has a receipt to pick up. The receipt takes a little kernel metadata.

**Follow-up:** How can zombies be eliminated?**

**Follow-up answer:** The parent must wait for the child or call an equivalent reaping API. If a parent cannot do so, a supervisor or process manager may need to handle the relationship.

**7. What is an orphan process?**

**Answer:** An orphan is a process whose parent has terminated. The OS reassigns it to a suitable ancestor process.

**Plain-English explanation:** The process loses its original parent but continues running; the system does not simply kill it because the parent exited.

**Follow-up:** Are orphans necessarily a problem?**

**Follow-up answer:** Not inherently. They become a problem if they are unintended, run indefinitely, or consume resources. In containers, orphaned processes can make shutdown behavior harder to predict.

**8. Why can threads communicate more easily than processes?**

**Answer:** Threads in the same process share the same address space, so they can read and write shared variables directly. Processes are isolated and generally need explicit IPC such as pipes, sockets, or shared memory.

**Plain-English explanation:** Threads are coworkers in the same office; processes are separate offices with their own locked filing cabinets.

**Follow-up:** What is the downside of that easy communication?**

**Follow-up answer:** Shared mutable state creates race conditions. Without synchronization, one thread's write can interleave with another's read or write, producing lost updates or inconsistent observations.

**9. What is concurrency?**

**Answer:** Concurrency is the property that multiple tasks make progress during overlapping time intervals. It does not require literal simultaneous execution.

**Plain-English explanation:** A single-core CPU can interleave tasks so quickly that they appear to be doing things at once.

**Follow-up:** How is concurrency different from parallelism?**

**Follow-up answer:** Parallelism is literal simultaneous execution, usually on multiple cores. Concurrency is about structuring and interleaving work; parallelism is about physical execution at the same time.

**10. Why is creating many threads not always a good idea?**

**Answer:** Threads consume memory for stacks and kernel bookkeeping, and switching between them has overhead. Excessive threads can increase contention and cache disruption without improving throughput.

**Plain-English explanation:** More workers can help up to a point, but too many workers crowd the kitchen and spend more time coordinating than cooking.

**Follow-up:** What resource can limit a thread-per-request server?**

**Follow-up answer:** Often a bounded downstream resource such as a database connection pool. Even if CPU cores are idle, requests may queue waiting for a connection.

### Intermediate

**11. How is a process created on a Unix-like system?**

**Answer:** A process is often created with `fork()`, which duplicates the calling process, followed by `exec()`, which replaces the child's program image with a new executable. The kernel allocates a new process identity and address-space structures; `exec` loads the new program and transfers control to its entry point.

**Plain-English explanation:** `fork` makes a copy of the current process; `exec` throws away the copy's old program and loads a new one. The copy step preserves inherited resources such as open file descriptors.

**Follow-up:** Why use both operations instead of one?**

**Follow-up answer:** Separating them lets the child adjust its environment, close files, or change credentials before loading the new program. It also reflects a historical Unix design that remains useful.

**12. What happens when a process calls `exit`?**

**Answer:** The process's user-space resources are released, its kernel bookkeeping is updated, open file descriptors are closed, and its parent is notified. The memory is reclaimed, though shared pages may remain mapped by other processes.

**Plain-English explanation:** The process stops; the OS cleans up its private handles and tells the parent that it has finished.

**Follow-up:** Why might a process still appear after it has exited?**

**Follow-up answer:** It may be a zombie: the parent has not yet reaped it, so the kernel retains a small exit-status entry.

**13. What exactly is saved during a context switch?**

**Answer:** The CPU context is saved and restored: program counter, stack pointer, general-purpose registers, and status flags. The kernel also updates scheduling metadata and, across processes, changes the memory-translation context.

**Plain-English explanation:** The switch preserves each task's place in the instruction stream. It does not copy the entire heap or all memory contents.

**Follow-up:** Why can a context switch hurt cache performance?**

**Follow-up answer:** The new thread may have a different working set, so the caches and branch predictor contain data that is less useful. The CPU spends time refilling caches and recovering prediction state.

**14. Can a thread block while other threads in the same process continue?**

**Answer:** With kernel-level threads, generally yes. The kernel can schedule another runnable thread in the same process while the blocked thread waits for I/O or a lock.

**Plain-English explanation:** One worker can step away to wait for a delivery while the other workers keep cooking.

**Follow-up:** Under what threading model might a blocking call block the whole process?**

**Follow-up answer:** In a user-level threading model where all user threads share a single kernel thread, a blocking system call can block the kernel thread and therefore the entire process.

**15. What is the difference between a user-level thread and a kernel-level thread?**

**Answer:** A user-level thread is managed by a library in user space and is not individually visible to the kernel. A kernel-level thread is managed by the OS scheduler and can be independently dispatched, including onto different cores.

**Plain-English explanation:** User-level threads are scheduled by the runtime; kernel-level threads are scheduled by the operating system.

**Follow-up:** Which model is better?**

**Follow-up answer:** Neither is universally better. User-level threads can be cheap but suffer from blocking and lack multicore parallelism. Kernel-level threads provide true parallelism and isolation of blocking calls but cost more to create and switch. Hybrid models attempt to combine the advantages.

**16. How can a Java virtual thread block without blocking its carrier thread?**

**Answer:** The JVM detects that the virtual thread is performing an operation that would block, unmounts it from the carrier platform thread, and schedules another virtual thread on that carrier. When the operation completes, the virtual thread is rescheduled.

**Plain-English explanation:** The JVM parks the virtual thread and lends the physical thread to someone else, rather than leaving the OS thread idle.

**Follow-up:** Does this make blocking I/O free?**

**Follow-up answer:** No. The underlying I/O still consumes resources and has latency. Virtual threads reduce the cost of waiting by allowing many more in-flight tasks, but connection pools, memory, and downstream services remain bounded.

**17. Why can a multithreaded program run slower than a single-threaded one?**

**Answer:** Threads introduce synchronization overhead, contention for shared data, cache-coherence traffic, and scheduling overhead. If the work is mostly serial or the threads frequently lock the same resource, adding threads can reduce throughput.

**Plain-English explanation:** Coordination costs can outweigh the benefit of doing work in parallel.

**Follow-up:** What is an example of work that does not benefit from threading?**

**Follow-up answer:** A CPU-bound loop that updates one shared accumulator with a lock. The lock serializes the updates, so the threads may add overhead without reducing the total work.

**18. How does the OS know which thread to schedule?**

**Answer:** The kernel maintains run queues of ready threads and applies its scheduling policy to select one when CPU time is available. The policy may consider priority, time slice, affinity, fairness, and resource constraints.

**Plain-English explanation:** The scheduler is the dispatcher. It does not execute the application's logic; it chooses which eligible execution context gets the processor.

**Follow-up:** Can an application control thread scheduling directly?**

**Follow-up answer:** Only indirectly. It can set priorities or hints in some APIs, but the OS remains free to schedule as it sees fit. Java does not guarantee that a higher-priority thread will always run first.

**19. What is the difference between blocking and spinning?**

**Answer:** Blocking puts a thread into a waiting state and lets the CPU run other work; spinning repeatedly checks a condition while consuming CPU time.

**Plain-English explanation:** Blocking is calling the front desk and waiting; spinning is standing at the door and checking every second.

**Follow-up:** When might spinning be reasonable?**

**Follow-up answer:** For very short critical sections or low-level synchronization primitives where the expected wait is tiny, spinning can avoid the cost of a context switch. For long waits, it is wasteful.

**20. Why can't a process simply read another process's memory by guessing an address?**

**Answer:** Each process has its own virtual address space, and the MMU translates its addresses through page tables controlled by the kernel. A virtual address valid in one process generally has no meaning in another.

**Plain-English explanation:** Two houses can use the same room number internally, but the addresses do not lead to the same physical location. The kernel maintains the mapping.

**Follow-up:** How do debuggers or profiling tools inspect another process?**

**Follow-up answer:** They use operating-system facilities that grant controlled access, such as ptrace, process-memory APIs, or privileged profiling interfaces. The access is mediated; it is not ordinary user-mode memory access.

### Advanced

**21. What happens to the threads of a process when the process exits?**

**Answer:** The entire process address space is destroyed, so all threads terminate. The kernel reclaims the process's memory and resources and closes its file descriptors.

**Plain-English explanation:** Threads cannot outlive the process whose address space they share. When the process exits, there is no shared heap or stack for them to continue using.

**Follow-up:** Can one thread "kill" the process cleanly?**

**Follow-up answer:** A thread can request process termination, but the kernel tears down the whole process. Cleanup of shared resources must be coordinated; one thread cannot safely dismantle the process while other threads are still using its memory.

**22. Why can a thread's stack overflow be dangerous to other threads?**

**Answer:** A stack overflow in one thread can corrupt adjacent memory if the runtime or OS does not catch it promptly. Because threads share the address space, the corruption may affect shared data or other threads' stacks.

**Plain-English explanation:** Each thread has its own stack, but the stacks live in the same process memory. A runaway recursion can write beyond its allocation.

**Follow-up:** How is this usually prevented?**

**Follow-up answer:** The runtime allocates guard pages or checks stack limits, and the OS may deliver a fault when a thread crosses its stack boundary. The exact mechanism depends on the platform.

**23. Why is a thread's user-space stack not used by the kernel during an interrupt?**

**Answer:** The user stack may be too small, unmapped, or corrupted, and its contents are controlled by an untrusted program. The kernel needs a predictable stack for its own state and interrupt handling.

**Plain-English explanation:** If the kernel borrowed the user's stack, a malicious user program could potentially influence the kernel's execution environment.

**Follow-up:** Does the kernel stack belong to the process or to the thread?**

**Follow-up answer:** The design varies. Many kernels associate a kernel stack with each thread or execution context, while sharing other kernel resources. The important point is that it is kernel-controlled memory, not the user's stack.

**24. Can two threads in the same process have different views of the same global variable?**

**Answer:** Yes, temporarily, because of caching and memory-model effects. A write by one thread may not be immediately visible to another without synchronization or atomic operations.

**Plain-English explanation:** Each core may have a cached copy. Coherence protocols eventually propagate writes, but the language's memory model determines what guarantees the program can rely on.

**Follow-up:** Does `volatile` in Java make a compound update atomic?**

**Follow-up answer:** No. `volatile` provides visibility and ordering guarantees for a single variable, but `count++` is a read-modify-write sequence and can still lose updates. Atomic classes or synchronization are needed for atomic compound operations.

**25. Is a virtual thread always cheaper than a platform thread?**

**Answer:** Not in every dimension. Virtual threads reduce per-thread memory and scheduling overhead for many blocking tasks, but they still consume carrier threads and CPU, and their scheduling and unmounting have costs.

**Plain-English explanation:** "Cheaper" depends on the workload. For millions of mostly waiting tasks, virtual threads can be dramatically more efficient. For CPU-bound work, they do not create additional cores.

**Follow-up:** What kind of workload benefits most?**

**Follow-up answer:** Workloads with many concurrent tasks that spend time waiting on I/O or downstream services, such as network servers and orchestration code. CPU-bound workloads benefit mainly from parallelism, not from lighter thread representations.
