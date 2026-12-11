# Chapter 3 — CPU Scheduling

Scheduling is the art of choosing which runnable thread gets the CPU next. Every policy encodes a value judgment — throughput, fairness, responsiveness, or predictability — and each one pays for it elsewhere.

## The mechanism

Four metrics describe a schedule. **Turnaround time** is completion minus arrival. **Waiting time** is turnaround minus burst time: the time spent ready but not running. **Response time** is the delay from arrival to first execution, which is what users feel. **Throughput** is work completed per unit time. Optimizing one often worsens another: shortest-job-first minimizes average waiting time but maximizes the variance in individual waits.

**First-Come, First-Served** runs processes to completion in arrival order. It is simple and has no context-switch overhead, but it produces the **convoy effect**: one long CPU-bound job delays everyone behind it.

**Shortest Job First** picks the smallest burst next. It is provably optimal for average waiting time when burst lengths are known — which, in practice, they are not. Shortest Remaining Time First is its preemptive form and can starve long jobs.

**Round Robin** gives each run a fixed **time quantum**. Small quanta improve response time but increase switching overhead; large quanta degrade to FCFS. A common default is 10–100 ms, tuned so that the majority of CPU bursts finish within one quantum.

**Priority scheduling** assigns weights; without **aging**, low-priority work can starve indefinitely. **Multilevel feedback queues** let processes migrate between queues based on observed behavior, which approximates SJF without knowing burst lengths in advance.

## A worked example

Three processes arrive at time 0 with bursts 24, 3, and 3.

- FCFS order P1, P2, P3: completion times 24, 27, 30; waiting times 0, 24, 27 → average 17.
- SJF order P2, P3, P1: completion times 3, 6, 30; waiting times 0, 3, 6 → average 3.

Same work, same arrivals — only the order changed. That is the entire argument for scheduling policy, and also its limit: SJF needed knowledge nobody has at dispatch time.

## Where it breaks

Preemption is not free: each switch costs registers, cache, and TLB. Time-slicing also interacts badly with cache-warm workloads — a process preempted mid-phase restarts cold. In real systems, the scheduler must balance latency-sensitive interactive work against batch throughput, which is why Linux uses an entirely different design from the textbook policies: a fair, weighted, deadline-aware scheduler rather than a single FIFO queue.

## Interview answer

"Scheduling decides the order in which runnable threads consume the CPU. The classic policies trade different metrics: FCFS is simple but suffers the convoy effect; SJF minimizes average waiting time but needs burst predictions; round robin bounds response time at the cost of switching overhead; priority scheduling needs aging to avoid starvation. In practice, general-purpose kernels use weighted fair-share designs with time slices and priority classes rather than any single textbook algorithm, because the goal is a defensible compromise across interactive and batch workloads."

## Traps

- **"Round robin is always fair."** It is fair in turns, not in CPU share; weights and priorities change the actual distribution.
- **"Preemption is free."** Every switch disturbs caches and the TLB.
- **"Lower average waiting time means better."** SJF's average is excellent while individual long jobs suffer badly — a fairness question, not just a math question.

## Key terms

- **Time quantum** — the slice of CPU granted before a forced switch.
- **Convoy effect** — head-of-line blocking caused by a long job at the front.
- **Aging** — gradually raising priority to prevent starvation.
- **Weighted fair share** — proportional CPU allocation rather than strict round-robin.

## Questions

**1. Compute the average waiting time for processes with bursts 5, 3, 8 arriving at 0, 1, 2 under FCFS.** — Completion times: 5, 8, 16. Waiting: 5−5=0, 8−1−3=4, 16−2−8=6 → average 10/3 ≈ 3.33.

*Follow-up:* Under SJF? — Order 3 (0–3), 5 (3–8), 8 (8–16): waiting 0, 3, 4 → average 2.33.

**2. What happens to response time as the quantum shrinks?** — It improves, because each process waits less before its first slice; overhead rises at the same time.

*Follow-up:* Where is the knee of the curve? — Where switching overhead becomes comparable to the work per slice; empirically tens of milliseconds for general-purpose systems.

**3. Why does priority scheduling need aging?** — Without it, a steady stream of higher-priority arrivals can postpone a low-priority task indefinitely.

*Follow-up:* Is starvation always unacceptable? — In batch systems it may be tolerable; in interactive systems it violates responsiveness guarantees.

**4. How does preemption differ from yielding?** — Preemption is forced by the kernel at a timer or interrupt; yielding is voluntary and gives up the CPU early.

*Follow-up:* Why prefer preemption for interactive fairness? — A yielding process may never yield; a timer guarantees progress.

**5. What does a scheduler optimize that a CPU utilization number hides?** — Tail latency and fairness. A system can be 100% busy while individual requests wait a long time, which is exactly what scheduling policy controls.

*Follow-up:* Give an example — FCFS with a long job at the head keeps utilization high while response times spike.