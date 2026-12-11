# Chapter 3 — CPU Scheduling

## 3.1 Why scheduling is necessary

A CPU can execute one instruction stream at a time on a given core. A modern system usually has more runnable threads than cores, and many threads spend part of their lives waiting for I/O, locks, timers, or network responses. The **scheduler** decides which ready thread gets to use a core and for how long. Its choices affect throughput, latency, fairness, responsiveness, and energy consumption.

Scheduling is not the same as concurrency. Concurrency is the ability of multiple tasks to make progress; scheduling is the policy that determines how processor time is divided. A system can have concurrent tasks on a single core because the scheduler interleaves them. It can also have parallel tasks on multiple cores. In both cases, the scheduler is the mechanism that allocates processor time.

A useful analogy is a restaurant with one or several stoves. The head chef decides which order goes on which burner and when. If the chef always finishes one elaborate dish before starting the next, quick orders may wait a long time. If the chef constantly switches between dishes, the kitchen spends time cleaning and rearranging rather than cooking. Scheduling policies encode different answers to that trade-off.

### Scheduling goals

Operating-system schedulers typically try to balance several objectives:

- **Throughput:** maximize the number of completed tasks per unit time.
- **Turnaround time:** minimize the total time from task arrival to completion.
- **Response time:** minimize the time from arrival to the first response.
- **Waiting time:** minimize the time spent in the ready queue.
- **Fairness:** avoid starving some tasks indefinitely.
- **Predictability:** provide bounded or understandable latency.
- **Overhead:** avoid spending more time switching than executing.

These goals can conflict. A policy that minimizes average waiting time may delay interactive users. A policy that gives every task a tiny time slice improves responsiveness but increases switching overhead. A policy that favors short jobs improves average turnaround but can starve long jobs. Real schedulers combine several mechanisms rather than optimizing a single metric.

## 3.2 Preemptive versus non-preemptive scheduling

A **non-preemptive scheduler** lets a running process keep the CPU until it blocks, yields, or terminates. A **preemptive scheduler** can interrupt a running process and transfer the CPU to another ready process. Preemption is what allows a system to remain responsive when a single process misbehaves or runs a long computation.

The timer interrupt is the usual mechanism for preemption. On each tick, the kernel can check whether the current process has used its time slice and whether a higher-priority process has become runnable. If so, it saves the current context and dispatches another process. Without a timer or another preemption point, a CPU-bound process could hold the core indefinitely.

Preemption is not free. Every forced switch may interrupt a process in the middle of an operation, requiring careful synchronization and potentially wasting cache locality. Some kernels use cooperative yielding for certain workloads, but general-purpose systems generally rely on preemption for responsiveness and isolation.

### A note on "time slice"

A **time slice** or **quantum** is the amount of CPU time a process receives before the scheduler may preempt it. A process can also voluntarily yield earlier. The quantum is a policy parameter, not a guarantee: the scheduler may remove a process before its quantum expires if a higher-priority process becomes runnable, or it may let a blocked process's quantum expire while it is not running.

## 3.3 The metrics: waiting, turnaround, and response

Scheduling examples usually use three timing metrics. They measure different things, and confusing them is a common source of errors.

Let **arrival time** be when a process becomes ready, **burst time** be the amount of CPU time it needs, and **completion time** be when its execution finishes.

- **Waiting time** = completion time − arrival time − burst time. It is the total time the process spends ready to run but not running. It excludes time spent blocked on I/O or sleeping.
- **Turnaround time** = completion time − arrival time. It is the total elapsed time from arrival to completion, including both waiting and execution.
- **Response time** = time from arrival to the first time the CPU actually runs the process. It measures how quickly the system acknowledges or starts the task, not how long it takes to finish.

A process that is waiting for a database query is not "waiting for CPU" in the scheduling sense. Its turnaround time may include the database latency, but its CPU waiting time does not. This distinction matters when interpreting performance data: a request can be slow because of I/O while its CPU scheduling metrics look healthy.

### Worked example: FCFS versus SJF

Suppose three processes arrive at the same time, each needing CPU:

| Process | Arrival | Burst |
|---|---:|---:|
| P1 | 0 | 24 |
| P2 | 0 | 3 |
| P3 | 0 | 3 |

Under **First-Come, First-Served (FCFS)**, the order is P1, P2, P3:

| Process | Start | Finish | Waiting | Turnaround |
|---|---:|---:|---:|---:|
| P1 | 0 | 24 | 0 | 24 |
| P2 | 24 | 27 | 24 | 27 |
| P3 | 27 | 30 | 27 | 30 |

Average waiting time = (0 + 24 + 27) / 3 = **17**. Average turnaround = (24 + 27 + 30) / 3 = **27**.

Under **Shortest Job First (SJF)**, the order is P2, P3, P1:

| Process | Start | Finish | Waiting | Turnaround |
|---|---:|---:|---:|---:|
| P2 | 0 | 3 | 0 | 3 |
| P3 | 3 | 6 | 3 | 6 |
| P1 | 6 | 30 | 6 | 30 |

Average waiting time = (0 + 3 + 6) / 3 = **3**. Average turnaround = (3 + 6 + 30) / 3 = **13**.

SJF dramatically improves the average because two short jobs complete early. The long job P1 waits longer, but the average is better. This is the core intuition behind shortest-job-first scheduling: finish the small jobs quickly, and the average completion time drops. The example also exposes the fairness cost: P1's individual turnaround is much worse under SJF than under FCFS.

## 3.4 First-Come, First-Served

**FCFS** is the simplest non-preemptive policy: the process that arrives first gets the CPU first. It is easy to implement and intuitively fair in the sense of arrival order. Its weakness is the **convoy effect**. If a long CPU-bound process arrives just before several short interactive processes, the short processes all wait behind the long one. The CPU may be busy the entire time, so utilization looks high, but average waiting time and response time can be poor.

FCFS is still useful as a baseline and in contexts where arrival order has semantic meaning. It is also a reasonable default for batch workloads where fairness is defined by submission order. But it is not a good general-purpose interactive scheduler.

## 3.5 Shortest Job First and Shortest Remaining Time First

**SJF** selects the ready process with the smallest total CPU burst. For a set of processes that all arrive at the same time, SJF minimizes average waiting time. That optimality is a useful theoretical property, but it comes with a practical problem: the scheduler usually does not know how long a process will run. It can estimate from history, but the estimate may be wrong, and a process that turns out to be long can still delay others.

**Shortest Remaining Time First (SRTF)** is the preemptive version of SJF. If a new process arrives with a shorter remaining burst than the currently running process, the scheduler preempts the current process and runs the shorter one. SRTF can improve average turnaround further, but it increases preemption frequency and can starve long jobs if short jobs keep arriving.

Consider the earlier example with a new process P4 arriving at time 5 with a burst of 1. Under SJF, P1 would already be running from time 6; under SRTF, P4 would preempt P1 immediately at time 5, run for one unit, and then P1 would resume. The average may improve, but the number of context switches increases. The scheduler must weigh the benefit against the overhead and the fairness impact.

### Why SJF is not the whole story

SJF's optimality result assumes known burst times and focuses on a single metric. Real systems care about response time for interactive users, fairness, and predictability. A batch scheduler might use SJF-like estimates; an interactive scheduler might use round-robin or priority-based preemption. The algorithm is a tool, not a universal law.

## 3.6 Round Robin

**Round Robin (RR)** gives each ready process a fixed time quantum. The scheduler runs the first process in the queue for the quantum, then moves it to the back if it is still ready. RR is preemptive and designed for time-sharing systems. It provides good response time and avoids the convoy effect of FCFS because no process can monopolize the CPU for an unbounded period.

The quantum size is critical:

- **Very small quantum:** Processes alternate frequently, which improves response time but increases context-switch overhead. If the quantum is smaller than the cost of a switch, the CPU spends more time switching than executing.
- **Very large quantum:** RR behaves more like FCFS; a long process can delay others for a long time, reducing responsiveness.

A common rule of thumb is to choose a quantum large enough that most short bursts complete within one slice, but small enough that interactive tasks remain responsive. The right value is workload-dependent; there is no universal number.

### RR example

Consider three processes with these arrival and burst times:

| Process | Arrival | Burst |
|---|---:|---:|
| P1 | 0 | 5 |
| P2 | 1 | 3 |
| P3 | 2 | 2 |

Use a quantum of 2. A possible timeline is:

```text
Time:   0    2    4    6    8    9
P1:     [==2==]
P2:          [==2==]        [1]
P3:               [==2==]
```

- P1 runs from 0 to 2, leaving 3 units.
- P2 arrives at 1 and runs from 2 to 4, leaving 1 unit.
- P3 arrives at 2 and runs from 4 to 6, completing.
- P1 runs from 6 to 8, completing.
- P2 runs from 8 to 9, completing.

Completion times are P1 = 8, P2 = 9, P3 = 6. Waiting times are P1 = 8 − 0 − 5 = 3; P2 = 9 − 1 − 3 = 5; P3 = 6 − 2 − 2 = 2. Average waiting time = 10 / 3 ≈ **3.33**. Response times are P1 = 0, P2 = 1 (it arrives at 1 and starts at 2), P3 = 2 (arrives at 2 and starts at 4). RR gives each process a prompt first turn, which is often more important for interactive systems than the exact average waiting time.

## 3.7 Priority scheduling and aging

In **priority scheduling**, each process has a priority, and the highest-priority ready process runs. Priorities may be static or dynamic. A real-time system might assign high priority to a control loop; a batch job might run at low priority. The danger is **starvation**: if high-priority processes keep arriving, low-priority processes may never run.

**Aging** is a common remedy. The scheduler gradually increases the priority of processes that have waited a long time. Eventually, an old low-priority process rises to the top and gets CPU time. Aging converts an unbounded wait into a bounded one, at the cost of some scheduling complexity. The priority increase must be designed to avoid oscillations or excessive preemption.

Priority scheduling can be preemptive or non-preemptive. In a preemptive version, a newly arrived higher-priority process can interrupt the current one. In a non-preemptive version, the current process runs until it blocks or yields, which can create priority inversion if a low-priority process holds a resource needed by a high-priority one. Priority inversion is discussed more fully in the synchronization chapter.

## 3.8 Multilevel queues and feedback queues

A **multilevel queue** scheduler partitions processes into separate queues, each with its own policy. For example, interactive processes might use a round-robin queue, while batch processes use a lower-priority FCFS queue. A **multilevel feedback queue (MLFQ)** allows processes to move between queues based on their behavior. A process that consumes a lot of CPU may be demoted; a process that waits on I/O may be promoted to improve responsiveness.

MLFQ designs are powerful but easy to misconfigure. They can starve a queue if its priority is never adjusted, and they can create incentives for programs to behave in ways that game the scheduler. Real systems often use more principled mechanisms, such as fair-share scheduling or deadline-aware scheduling, rather than a hand-tuned set of queues.

### Linux's scheduler in context

Linux's Completely Fair Scheduler (CFS) is often described as a fair-share scheduler rather than a strict priority scheduler. It maintains a notion of virtual runtime and tries to give runnable tasks a fair share of CPU over time. The scheduler is not a simple implementation of round-robin or SJF; it is a complex production system with many heuristics. When an interview asks "which scheduling algorithm does Linux use?", the honest answer is that the question is too broad for a single label. You can say that Linux uses a fair-share scheduler with priority and affinity controls, and that the details depend on the kernel version and configuration.

## 3.9 A comparison of common policies

| Policy | Preemptive? | Strength | Weakness | Typical use |
|---|---|---|---|---|
| FCFS | No | Simple; preserves arrival order | Convoy effect; poor response time | Batch queues; baseline |
| SJF | No | Minimizes average waiting time when bursts are known | Requires burst estimates; can starve long jobs | Batch scheduling theory |
| SRTF | Yes | Can improve average turnaround further | Frequent preemption; starvation; estimation problems | Theoretical extension of SJF |
| Round Robin | Yes | Good response time and fairness | Quantum tuning; switching overhead | Time-sharing systems |
| Priority | Either | Encodes importance and deadlines | Starvation; priority inversion | Real-time and policy-driven systems |
| MLFQ | Yes | Adapts to process behavior | Complex; can starve queues | General-purpose kernels |

## 3.10 Scheduling in a backend service

Scheduling is not only a kernel concern. A backend service has its own scheduling layers:

- The **OS scheduler** decides which platform thread runs on a core.
- The **JVM scheduler** decides which Java thread is ready and how virtual threads are mounted.
- The **thread pool** decides which request handlers are admitted to execute.
- The **event loop** in a reactive framework decides which continuation runs next.

These layers interact. A thread pool with one hundred threads may look generous, but if each request blocks on a database call, the pool can saturate while CPU utilization remains low. Increasing the pool size can increase concurrency, but it can also increase database load and context-switch overhead. The right design depends on the latency and resource profile of the downstream work.

## 3.11 How to explain this in an interview

A concise answer might be:

> "Scheduling is the OS's policy for allocating CPU time to runnable threads. FCFS is simple but suffers from the convoy effect. SJF minimizes average waiting time when burst times are known, but burst times are usually estimated, and long jobs can starve. Round Robin gives each process a time slice and provides good response time, at the cost of context-switch overhead. Priority scheduling encodes importance but needs aging to prevent starvation. In real systems, the scheduler is a compromise among throughput, latency, fairness, and overhead."

If the interviewer asks for a specific algorithm, explain the mechanism and then name the trade-off. A list of algorithms without trade-offs is not yet a model.

## 3.12 Common misconceptions

**"The scheduler runs the highest-priority thread first."** Many systems use priorities, but priority is not the only factor. Fairness, affinity, load balancing, and real-time constraints also matter. A high-priority thread may still wait if it is not runnable or if the scheduler is protecting a deadline.

**"Round Robin always has the lowest average waiting time."** RR improves response time and fairness, but it does not minimize average waiting time. SJF has better average waiting-time properties when burst times are known. RR's advantage is bounded response time, not optimality on every metric.

**"A context switch is instantaneous."** It consumes CPU time and may disturb caches and the TLB. The cost is one reason schedulers avoid switching more often than necessary.

**"Starvation and deadlock are the same."** Starvation is a scheduling fairness problem: a runnable process is repeatedly passed over. Deadlock is a circular wait in which processes are blocked and none can proceed. A starving process is not necessarily blocked; it may simply never win scheduling priority.

**"More cores solve scheduling problems."** Additional cores can increase parallel capacity, but they also introduce load-balancing and contention challenges. A poorly parallelized workload may see little benefit.

## 3.13 Key takeaways

- The scheduler allocates CPU time among runnable threads; it does not change the total amount of work.
- FCFS is simple but vulnerable to the convoy effect.
- SJF minimizes average waiting time under idealized assumptions; SRTF is its preemptive counterpart.
- Round Robin provides bounded response time and is well suited to interactive systems, but the quantum must be tuned.
- Priority scheduling needs aging or another fairness mechanism to avoid starvation.
- Waiting time, turnaround time, and response time measure different things.
- Real schedulers combine policies and are shaped by workload, latency goals, and implementation constraints.

---

## Chapter 3 question bank

### Basic

**1. What is CPU scheduling?**

**Answer:** CPU scheduling is the process of selecting which ready thread or process will execute on a processor and for how long.

**Plain-English explanation:** When more tasks are ready than there are cores, the OS must decide who goes next.

**Follow-up:** Does the scheduler execute the application's code?**

**Follow-up answer:** No. The scheduler selects a thread; the CPU executes that thread's instructions. The scheduler decides allocation, not application logic.

**2. What is the difference between preemptive and non-preemptive scheduling?**

**Answer:** A non-preemptive scheduler lets a running process keep the CPU until it blocks or yields. A preemptive scheduler can interrupt it and give time to another ready process.

**Plain-English explanation:** Non-preemptive scheduling is "run until you can't"; preemptive scheduling is "run for a slice, then reconsider."

**Follow-up:** What makes preemption possible?**

**Follow-up answer:** A timer interrupt or another asynchronous event gives the kernel a safe point to regain control and switch tasks.

**3. What is turnaround time?**

**Answer:** Turnaround time is the elapsed time from process arrival to completion.

**Plain-English explanation:** It is how long the job took from submission to finished, including waiting and execution.

**Follow-up:** Does turnaround time include time spent blocked on I/O?**

**Follow-up answer:** Yes, if the process arrived before I/O and completion happens after the I/O finishes. It measures wall-clock elapsed time, not CPU time alone.

**4. What is waiting time?**

**Answer:** Waiting time is the time a process spends ready to run but not running.

**Plain-English explanation:** It is time in the ready queue, not time spent asleep on a disk or network read.

**Follow-up:** How is waiting time calculated from completion time?**

**Follow-up answer:** Waiting time = completion time − arrival time − burst time, assuming the process was ready at arrival and received its full CPU burst.

**5. What is response time?**

**Answer:** Response time is the time from arrival until a process first gets the CPU.

**Plain-English explanation:** It measures how quickly the system starts responding to the task, not how long the task ultimately takes.

**Follow-up:** Why is response time especially important for interactive systems?**

**Follow-up answer:** Users perceive latency before they perceive total completion time. A system that starts a command quickly feels responsive even if the command takes several seconds to finish.

**6. What is the convoy effect?**

**Answer:** The convoy effect occurs when a long CPU-bound process holds a resource, causing the CPU, or often a shared device, to be occupied while many shorter processes wait behind it.

**Plain-English explanation:** One slow truck at the front of a narrow road delays everyone behind it.

**Follow-up:** Which scheduling policy is most associated with it?**

**Follow-up answer:** FCFS is the classic example, because arrival order can put a long job ahead of short ones. Other non-preemptive policies can exhibit similar effects.

**7. What is a time quantum in round-robin scheduling?**

**Answer:** It is the fixed maximum amount of CPU time a process receives before the scheduler moves it to the back of the ready queue.

**Plain-English explanation:** It is the length of the turn each process gets.

**Follow-up:** What happens if the quantum is extremely small?**

**Follow-up answer:** The scheduler switches very frequently, so overhead and cache disruption can dominate; throughput may fall even though response time looks good.

**8. What is starvation?**

**Answer:** Starvation is a situation in which a process is ready to run but is repeatedly denied CPU time, often because higher-priority processes keep arriving.

**Plain-English explanation:** The process is eligible but never gets its turn.

**Follow-up:** How does aging address starvation?**

**Follow-up answer:** Aging gradually increases the priority of waiting processes, so a long-waiting process eventually becomes competitive and gets scheduled.

**9. What is the difference between waiting time and turnaround time?**

**Answer:** Waiting time excludes the process's own CPU execution; turnaround time includes it.

**Plain-English explanation:** Waiting time is time in the queue; turnaround time is the whole elapsed journey.

**Follow-up:** Which metric would a user care about for an interactive request?**

**Follow-up answer:** Response time often matters most for perceived responsiveness, while turnaround time matters for batch completion. Waiting time is a diagnostic metric.

**10. Why can round-robin scheduling be fair even if processes have different burst lengths?**

**Answer:** Each ready process receives a turn in rotation, so no process is indefinitely postponed solely because another process has a longer total burst.

**Plain-English explanation:** Everyone gets regular access to the CPU, even if some finish sooner.

**Follow-up:** Does fairness guarantee equal completion times?**

**Follow-up answer:** No. A process with a much longer burst will still finish later; fairness here means regular opportunity, not identical outcomes.

### Intermediate

**11. Compare FCFS and SJF using the earlier three-process example.**

**Answer:** With bursts 24, 3, and 3 arriving together, FCFS runs the 24-unit job first, producing average waiting time 17 and average turnaround 27. SJF runs the two short jobs first, producing average waiting time 3 and average turnaround 13.

**Plain-English explanation:** SJF finishes the small jobs quickly, which improves the average, while the long job waits longer.

**Follow-up:** Why is SJF not always used in practice?**

**Follow-up answer:** The scheduler rarely knows the future burst time. It can estimate, but estimates can be wrong, and favoring short jobs can starve long ones.

**12. Why is SJF optimal for average waiting time under its assumptions?**

**Answer:** If all jobs are available and burst times are known, running the shortest job first minimizes the sum of waiting times. Exchanging a longer job before a shorter one can only increase the waiting time of the shorter job and the total.

**Plain-English explanation:** Completing short jobs early removes their waiting cost and lets more jobs finish sooner.

**Follow-up:** Does that optimality apply to response time?**

**Follow-up answer:** Not necessarily. SJF can delay a long job's first execution; response time depends on when a job first runs, not only on total waiting time.

**13. How does SRTF differ from SJF?**

**Answer:** SRTF is preemptive. If a new process arrives with a shorter remaining CPU time than the currently running process, SRTF preempts the current process and runs the shorter one.

**Plain-English explanation:** SJF chooses the shortest job when a CPU becomes free; SRTF can switch mid-job when an even shorter job appears.

**Follow-up:** What new problem does preemption introduce?**

**Follow-up answer:** More context switches, more overhead, and potentially more starvation for long jobs. The scheduler must decide whether preempting is worthwhile.

**14. How does the time quantum affect round-robin performance?**

**Answer:** A small quantum improves responsiveness but increases switching overhead; a large quantum reduces overhead but behaves more like FCFS and can delay short jobs.

**Plain-English explanation:** The quantum trades fairness and responsiveness against efficiency.

**Follow-up:** Is there a universally optimal quantum?**

**Follow-up answer:** No. The best value depends on the cost of context switching, the workload's burst distribution, and the latency requirements.

**15. Explain priority inversion.**

**Answer:** Priority inversion occurs when a high-priority task is effectively blocked by a lower-priority task holding a resource it needs, while medium-priority tasks prevent the low-priority task from running.

**Plain-English explanation:** The important task waits for the least important one, which cannot make progress because middle-priority work is running.

**Follow-up:** What is a common mitigation?**

**Follow-up answer:** Priority inheritance: the low-priority holder temporarily inherits the high priority of the task waiting on it, so it can finish and release the resource promptly.

**16. What is aging, and why is it useful?**

**Answer:** Aging gradually increases the priority of a process that has waited a long time. It bounds the waiting time of low-priority processes and prevents indefinite starvation.

**Plain-English explanation:** The longer you wait, the more important you become to the scheduler.

**Follow-up:** What is the risk of aging?**

**Follow-up answer:** If implemented poorly, it can cause priority oscillations or excessive preemption. The rate of increase must be tuned.

**17. How does a multilevel feedback queue adapt to workload behavior?**

**Answer:** It places processes in different queues and moves them based on observed behavior, such as CPU usage or I/O frequency. A CPU-heavy process may be demoted; an interactive process may be promoted.

**Plain-English explanation:** The scheduler learns whether a process behaves like a short interactive task or a long batch job and treats it accordingly.

**Follow-up:** Why can MLFQ be difficult to tune?**

**Follow-up answer:** The promotion and demotion rules can create starvation or encourage gaming. A queue that is never serviced can remain starved unless explicit aging or guarantees are added.

**18. Why is Linux's CFS not simply round-robin?**

**Answer:** CFS aims to provide proportional fair sharing rather than fixed turns. It tracks virtual runtime and tries to keep runnable tasks' CPU allocations balanced according to their weights.

**Plain-English explanation:** It is a fair-share scheduler, not a strict rotation. The details are complex and version-dependent.

**Follow-up:** Does CFS ignore priorities?**

**Follow-up answer:** No. It uses scheduling weights and priorities to adjust how much CPU different tasks receive. The mechanism is not a simple integer-priority queue.

**19. What is scheduling overhead, and why does it matter?**

**Answer:** Scheduling overhead is the CPU time spent selecting tasks, saving and restoring contexts, and maintaining scheduler data structures rather than executing application instructions.

**Plain-English explanation:** If switching takes almost as long as the work itself, frequent switching destroys throughput.

**Follow-up:** How can an application reduce unnecessary scheduling pressure?**

**Follow-up answer:** Use appropriate batch sizes, avoid excessive thread creation, reduce lock contention, and choose blocking or nonblocking I/O models that match its workload.

**20. Why might an interactive process be prioritized over a CPU-bound batch job?**

**Answer:** Interactive work is latency-sensitive: users notice delays immediately. Batch work is often throughput-oriented and can tolerate longer waits.

**Plain-English explanation:** A text editor needs to respond to a keystroke quickly; a nightly report can finish later.

**Follow-up:** Is that always the right policy?**

**Follow-up answer:** No. Priorities must reflect service-level objectives. A batch job with a hard deadline may need priority, and poorly chosen priorities can cause starvation or priority inversion.

### Advanced

**21. A process has a 10 ms CPU burst and performs a disk read that takes 50 ms. Which scheduling metrics include the disk time?**

**Answer:** Turnaround time includes the disk time. CPU waiting time does not, because the process is not ready to run while blocked on the disk.

**Plain-English explanation:** The process is asleep, not waiting in the run queue. Its elapsed completion time still includes the I/O latency.

**Follow-up:** How would you measure CPU waiting time separately?**

**Follow-up answer:** Track the time the process spends in the ready queue, or use scheduler accounting that distinguishes running, runnable, and blocked states.

**22. Can a scheduler guarantee both minimum average waiting time and bounded response time?**

**Answer:** Not in general. Policies that minimize average waiting time, such as SJF, can delay some jobs; policies that bound response time, such as round-robin, may increase average waiting time.

**Plain-English explanation:** Different metrics impose different pressures on the schedule.

**Follow-up:** How do real systems handle this tension?**

**Follow-up answer:** They use multiple classes or priorities, deadlines, fair-share mechanisms, and workload-specific policies. No single ordering rule optimizes every objective.

**23. Why can increasing the number of threads reduce throughput even if CPU utilization rises?**

**Answer:** More threads can increase contention for locks, cache-coherence traffic, and context-switch overhead. The CPU may be busy but not making useful progress.

**Plain-English explanation:** A kitchen can be full of cooks who keep bumping into each other.

**Follow-up:** How would you diagnose this?**

**Follow-up answer:** Measure context-switch rates, lock contention, queue lengths, and per-thread CPU utilization. Look for whether threads are runnable but blocked on synchronization.

**24. What is a priority inversion scenario, and how does priority inheritance help?**

**Answer:** A low-priority task holds a lock needed by a high-priority task. A medium-priority task preempts the low-priority task, so the high-priority task waits even though the medium-priority task is not using the lock. Priority inheritance temporarily raises the lock holder's priority so it can release the lock.

**Plain-English explanation:** The least important worker holds the key, and middle-priority work keeps interrupting it; inheritance lets the key holder finish quickly.

**Follow-up:** Does priority inheritance solve all priority-related problems?**

**Follow-up answer:** No. It reduces one class of unbounded inversion, but deadlocks, starvation, and poorly chosen priorities can still occur.

**25. How would you explain scheduler behavior to someone debugging a latency spike?**

**Answer:** I would first distinguish CPU scheduling from I/O and downstream latency. Then I would check run-queue length, context-switch rate, CPU utilization, thread-pool saturation, and whether threads are blocked on locks or external calls.

**Plain-English explanation:** A latency spike can be caused by the scheduler, but it can also be caused by a database, a network, or a lock. The metric tells you which layer to inspect.

**Follow-up:** What evidence would suggest CPU contention rather than I/O?**

**Follow-up answer:** High run-queue length, high context-switch rates, CPU saturation, and latency that correlates with load rather than with a particular downstream dependency.
