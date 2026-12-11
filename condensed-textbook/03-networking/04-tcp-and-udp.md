# Chapter 4 — TCP and UDP

TCP and UDP are two contracts over IP. TCP promises a reliable, ordered byte stream and pays for it with connection state and control traffic; UDP promises almost nothing and leaves ordering, reliability, and pacing to the application.

## The mechanism

TCP establishes a connection with a **three-way handshake**: the client sends a SYN with its initial sequence number, the server replies SYN-ACK, and the client acknowledges. Both sides now know the peer is reachable and have agreed on starting sequence numbers. Bytes are numbered, acknowledged, and retransmitted when unacknowledged.

**Flow control** protects the receiver: the advertised window says how much data the receiver can buffer beyond the last acknowledged byte. **Congestion control** protects the network: the sender maintains a congestion window, increases it while acknowledgements arrive, and reduces it when loss or delay signals congestion. Effective sending is limited by the smaller of the receiver window and the congestion window.

Termination is a four-way exchange because each direction closes independently: FIN, ACK, FIN, ACK. The side that closes first enters `TIME_WAIT`, holding the connection briefly so late duplicates are discarded and delayed segments from an old incarnation cannot be mistaken for part of a new connection.

**UDP** sends datagrams with no handshake, no ordering, and no retransmission. It preserves message boundaries, which TCP does not: a TCP read may return half a message or several messages merged. UDP is appropriate when the application supplies its own reliability, when timeliness matters more than completeness, or when multicast/broadcast is required.

## Where it breaks

TCP's reliability is not the same as exactly-once delivery: duplicates can survive a connection reset, and applications must deduplicate. Head-of-line blocking is a TCP property — one lost segment delays everything behind it in the byte stream, which is why HTTP/2 over TCP can stall all streams on one loss. And "UDP is faster" is imprecise: UDP has less protocol overhead, but latency is dominated by the path, not the transport.

## Interview answer

"TCP provides a reliable, ordered byte stream over a connection established by a three-way handshake. Reliability comes from sequence numbers, acknowledgements, and retransmission; ordering comes from reassembly at the receiver. Flow control protects the receiver's buffer via the advertised window, while congestion control protects the network via the congestion window; the sender is limited by whichever is smaller. Termination is per-direction, which is why it takes four segments and why the closing side sits in TIME_WAIT. UDP offers no such guarantees — no handshake, no ordering, no retransmission — and preserves datagram boundaries, which is exactly what real-time and multicast applications need."

## Traps

- **"TCP guarantees exactly-once."** It guarantees reliable ordered delivery; duplicates remain possible after resets.
- **"UDP is unreliable, therefore useless."** Many protocols build reliability selectively on top of UDP.
- **"Congestion control is the same as flow control."** One protects the receiver, the other the network.

## Key terms

- **Sequence number** — byte position used for ordering and acknowledgement.
- **Advertised window** — receiver's available buffer.
- **Congestion window** — sender's estimate of what the network can carry.
- **TIME_WAIT** — state that protects against late duplicates.

## Questions

**1. Why is the handshake three steps rather than two?** — Two steps would establish one direction's state but not confirm that both endpoints can send and receive; the third acknowledgement completes sequence-number negotiation in both directions.

*Follow-up:* What attack does a spoofed handshake enable? — Resource exhaustion on the server, which is why SYN cookies exist.

**2. What is the difference between a retransmission timeout and fast retransmit?** — Timeout waits for an estimate of round-trip time; fast retransmit reacts to duplicate acknowledgements, which indicate a gap.

*Follow-up:* Why use both? — Duplicate ACKs can be ambiguous; timeouts provide a fallback.

**3. When would you choose UDP for a database protocol?** — Rarely for correctness-critical writes; some replication or latency-sensitive telemetry paths accept loss and retransmit at a higher layer.

*Follow-up:* What must the application add? — Sequence numbers, acknowledgements, and retransmission logic.

**4. Why does TCP not preserve message boundaries?** — It is designed as a byte stream so applications can use arbitrary framing without constraining the transport.

*Follow-up:* What is the consequence? — Application protocols need length prefixes or delimiters.