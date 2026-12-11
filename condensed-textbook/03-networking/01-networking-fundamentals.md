# Chapter 1 — Networks: Bandwidth, Latency, and Topology

Network performance questions are usually really about which of two limits binds: the pipe's capacity or the round-trip delay. Confusing them produces the wrong fix.

## The mechanism

A network moves data between endpoints using agreed protocols. **Topology** describes how nodes connect: a star centralizes traffic and creates a single point of failure; a mesh offers multiple paths and resilience at the cost of routing complexity; hierarchical designs (core, distribution, access) scale by adding layers rather than by connecting every node to every other.

Two quantities describe transport. **Bandwidth** is the maximum data rate of the link, measured in bits per second. **Latency** is the time a unit of data takes to travel from source to destination, dominated by propagation delay (distance divided by the signal's speed) and serialization delay (packet size divided by link rate). Queues add delay under load. **Throughput** is the rate actually achieved, which is always below the link's nominal bandwidth once headers, contention, and protocol overhead are counted.

**Packet switching** divides data into packets that share links and take independent routes. It contrasts with **circuit switching**, which reserves a dedicated path for the duration of a session. Packet switching uses capacity efficiently and degrades gracefully, at the cost of variable delay and the need for per-packet forwarding decisions.

## Where it breaks

The classic error is buying bandwidth to fix latency. Adding capacity does not shorten a round trip; only reducing distance or round trips does. Another failure is treating throughput numbers as additive: ten parallel streams do not produce ten times a single stream's rate when packets reorder or when congestion control backs off. And large buffers do not eliminate delay — they convert loss into queuing delay, which hurts interactive traffic.

## Interview answer

"A network is a set of links and nodes that forward packets according to protocols. Two numbers dominate design: bandwidth, the capacity of a link, and latency, the delay imposed by distance and serialization. Throughput is what you actually get, and it is always below the link rate because of headers and contention. Topology determines resilience and failure modes; packet switching gives efficient sharing and graceful degradation compared with circuit reservation. When performance is poor, the first question is whether the system is bandwidth-bound or latency-bound, because the remedies are completely different."

## Traps

- **"Faster network means lower latency."** Bandwidth and propagation delay are independent.
- **"Adding retries improves reliability."** Retries add load and can amplify congestion.
- **"A full link is always the bottleneck."** Queuing delay can dominate even at moderate utilization.

## Key terms

- **Bandwidth-delay product** — the amount of data "in flight" needed to saturate a link.
- **Propagation delay** — distance divided by signal speed.
- **Serialization delay** — packet size divided by link rate.
- **Throughput** — achieved goodput, not nominal capacity.

## Questions

**1. A 1 GB file over a 1 Gbps link: how long does the transfer take?** — At least 8 seconds (1 GB = 8 Gbit), plus per-packet overhead and protocol delays; the round-trip time adds startup latency but not proportional cost for a large transfer.

*Follow-up:* When would latency dominate instead? — For many small requests, where each pays a full round trip.

**2. Why does increasing bandwidth not reduce ping time?** — Propagation delay depends on distance and medium, not on link capacity.

*Follow-up:* What reduces it? — Fewer hops, shorter paths, or avoiding extra round trips.

**3. What is the bandwidth-delay product?** — The amount of data that can be in flight: bandwidth multiplied by round-trip time. It explains why window sizes must scale with bandwidth for high-latency links.

*Follow-up:* What happens if the window is smaller? — The sender stalls waiting for acknowledgements and underutilizes the link.

**4. Why can packet reordering hurt TCP?** — Duplicate acknowledgements are interpreted as loss signals, triggering unnecessary retransmissions and reduced congestion windows.

*Follow-up:* How do modern transports handle it? — Better loss-recovery heuristics and optional reordering-tolerant designs.