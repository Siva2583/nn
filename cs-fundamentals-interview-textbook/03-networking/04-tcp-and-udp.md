# Chapter 4 — TCP and UDP

## 4.1 The transport layer's job

The transport layer provides communication between processes on different hosts. It sits above the network layer, which moves packets between networks, and below the application layer, which defines the message semantics. The transport layer's central questions are:

- **Delivery:** should the sender be notified of loss, and should the receiver see every byte?
- **Ordering:** must bytes arrive in the same order they were sent?
- **Multiplexing:** how are multiple applications on one host distinguished?
- **Flow control:** how fast should the sender transmit without overwhelming the receiver?
- **Congestion control:** how much traffic should the network carry?
- **Connection state:** is there a handshake, and what state do both endpoints maintain?

TCP and UDP give different answers to these questions. TCP provides a reliable, ordered byte stream with connection state and congestion control. UDP provides a minimal datagram service that leaves most of those responsibilities to the application or to a protocol built on top of it.

## 4.2 TCP: a reliable byte stream

TCP is **connection-oriented**. Before exchanging application data, the endpoints establish a connection through a handshake. TCP then treats the data as a continuous stream of bytes. It does not preserve message boundaries: if the application writes three messages of 100 bytes each, the receiver may read them as 300 bytes in one call, or as 100, 200, and 100 bytes in three calls. The application must add its own framing, such as a length prefix or a delimiter.

A TCP connection is identified by the pair of IP addresses and the pair of ports — the four-tuple of source IP, source port, destination IP, and destination port. Multiple connections between the same two hosts can exist simultaneously, distinguished by their port pairs. This is how a web server can handle many clients on the same IP address.

### The three-way handshake

TCP establishes a connection with a three-way handshake:

```text
Client                                             Server
  |                                                  |
  | -------------- SYN, seq = x -------------->     |
  |                                                  |
  | <---------- SYN + ACK, seq = y, ack = x + 1 ---- |
  |                                                  |
  | -------------- ACK, ack = y + 1 --------------> |
  |                                                  |
  |           connection established                 |
```

The client sends a SYN segment with a random initial sequence number `x`. The server replies with a SYN-ACK: its own sequence number `y` and an acknowledgement of `x + 1`, meaning "I received your SYN and the next byte I expect from you is x+1." The client sends a final ACK acknowledging `y + 1`. At this point both sides have agreed on initial sequence numbers and know the connection exists.

The handshake does more than exchange sequence numbers. It confirms that both directions are reachable, establishes the connection state, and allows the endpoints to negotiate options such as maximum segment size. The random initial sequence numbers make it harder for an attacker to inject packets into an existing connection by guessing sequence numbers.

### Sequence numbers and byte numbering

TCP sequence numbers count bytes, not segments. If the client sends a 1,000-byte application message, the sequence number advances by 1,000, regardless of how many TCP segments the bytes are split into. The acknowledgement number sent by the receiver indicates the next byte it expects. An ACK of 1,001 means "all bytes up to 1,000 have been received."

This byte-oriented numbering is what allows TCP to reassemble data that arrives out of order. If segments arrive as 1,000–1,999, 2,000–2,999, and 3,000–3,999, the receiver can place them in a buffer and deliver a contiguous stream to the application. Missing bytes create a gap; the receiver can acknowledge the bytes it has and request retransmission of the missing range.

### Reliability and retransmission

TCP provides reliability through acknowledgements, sequence numbers, checksums, and retransmission. When a segment arrives, the receiver acknowledges the bytes it received. If the sender does not receive an acknowledgement within a timeout, it retransmits the segment. The sender may also use **fast retransmit**: if the receiver sends duplicate acknowledgements for the same missing byte, the sender can infer that a segment was lost and retransmit before the timeout expires. **Selective acknowledgement (SACK)** allows the receiver to tell the sender exactly which ranges arrived, reducing unnecessary retransmissions.

TCP's checksum detects accidental corruption in the segment. A corrupted segment is discarded, and the missing data is retransmitted. The checksum is not a cryptographic integrity mechanism; it protects against transmission errors, not deliberate tampering. TLS or an application-level integrity mechanism is needed for security.

### Flow control: protecting the receiver

TCP uses a **receive window** to prevent the sender from overwhelming the receiver. The receiver advertises how much data it can buffer beyond the last acknowledged byte. The sender may transmit only within that window. If the receiver's buffer fills, it can advertise a zero window, telling the sender to stop. When the receiver processes data, it sends a new window size.

Flow control is about the receiver's capacity. It is not the same as congestion control, which is about the network's capacity. A sender can be limited by either: the receiver says "I cannot accept more," or the network says "too much traffic is being sent."

### Congestion control: protecting the network

TCP's congestion control tries to use available network capacity without overwhelming routers and links. A simplified description involves two windows:

- The **congestion window (cwnd)** limits how much unacknowledged data the sender may have in flight based on network conditions.
- The **receiver window (rwnd)** limits how much the receiver can buffer.
- The effective window is the smaller of the two, along with other constraints.

At the start of a connection, TCP often uses **slow start**: the congestion window grows rapidly as acknowledgements arrive, then transitions to **congestion avoidance**, where it grows more conservatively. If a packet is lost, the sender infers congestion and reduces the window. Additive-increase, multiplicative-decrease (AIMD) is a classic strategy: increase the window gradually, then cut it sharply when loss is detected. Modern variants such as CUBIC and BBR use different algorithms, but the underlying goal is similar: share capacity fairly and adapt to changing conditions.

Congestion control is not a single fixed rule, and it is not the same as a bandwidth reservation. TCP treats loss as a signal of congestion, although loss can also be caused by corruption or a wireless link. This is a known limitation of loss-based congestion control; newer approaches try to distinguish congestion from other loss.

### Connection termination

A TCP connection can be closed by one side sending a FIN segment, which indicates that it has finished sending data. The other side acknowledges the FIN and may continue sending its own data. When it is ready to close, it sends its own FIN, and the first side acknowledges. This is the familiar four-way exchange:

```text
A: FIN, seq = a
B: ACK, ack = a + 1
B: FIN, seq = b
A: ACK, ack = b + 1
```

The connection is not fully closed until both sides have completed their closes. The side that initiates the close may enter `TIME_WAIT` for a period (often two maximum segment lifetimes) to ensure that late segments are handled and that a delayed duplicate FIN does not confuse a new connection. `TIME_WAIT` is not a leak; it is a deliberate state that protects the reliability of the protocol. Many short-lived connections can accumulate `TIME_WAIT` sockets, which is a capacity consideration for servers, but each one is temporary.

In practice, the close can involve fewer packets if both sides send FINs together or if the application closes the socket immediately. The four-way sequence is the canonical explanation, not a requirement that every connection uses exactly four segments.

## 4.3 UDP: a minimal datagram service

UDP provides a much simpler transport service. A UDP header is small — source port, destination port, length, and checksum — and UDP does not establish a connection before sending. Each call to send data produces a datagram with its own destination and length. The receiver gets datagrams as they arrive; there is no handshake, no ordered delivery guarantee, no retransmission, and no congestion control.

UDP's simplicity is its strength and its risk. It is useful when:

- the application needs low overhead and low latency;
- occasional loss is acceptable or handled at a higher layer;
- the application needs multicast or broadcast;
- the application implements its own reliability or timing semantics;
- a protocol such as QUIC wants to build reliability and congestion control in user space.

DNS queries, VoIP, live video, online games, and telemetry are common UDP use cases. In many of these, a late packet is less useful than a fresh one, and retransmitting stale data may increase latency without improving the experience. UDP is not "unreliable" in the sense of being broken; it is a different contract. The application must decide what to do with loss, duplication, and reordering.

The UDP checksum provides a basic integrity check. In IPv4 it is optional in some implementations; in IPv6 it is mandatory for UDP. A checksum failure typically causes the datagram to be discarded. Like TCP's checksum, it is not a cryptographic authentication mechanism.

## 4.4 TCP versus UDP: a comparison

| Property | TCP | UDP |
|---|---|---|
| Connection | Connection-oriented handshake | Connectionless datagrams |
| Reliability | Acknowledgements and retransmission | No delivery guarantee |
| Ordering | Ordered byte stream | No ordering guarantee |
| Message boundaries | No boundaries; byte stream | Datagram boundaries preserved |
| Flow control | Receive window | None |
| Congestion control | Yes | None (application or QUIC must provide it) |
| Header size | 20 bytes minimum, plus options | 8 bytes |
| Typical use | HTTP/1.1, HTTP/2, email, file transfer, database protocols | DNS, VoIP, live media, games, QUIC/HTTP/3 |

The table can invite a simplistic "TCP is reliable, UDP is fast" summary. A better framing is that TCP optimizes for a reliable, ordered stream and adapts to network congestion; UDP optimizes for a small, flexible datagram primitive. UDP is not inherently faster in every case: a UDP application that implements its own retransmission and congestion control may spend more CPU than TCP. The right choice depends on the protocol semantics the application needs.

### Why HTTP/3 uses QUIC over UDP

HTTP/2 multiplexes many streams over one TCP connection, but all streams share the same byte stream. If a TCP segment is lost, TCP must deliver bytes in order to higher layers, so a lost segment can block delivery of later streams — a transport-level head-of-line blocking problem. QUIC, which runs over UDP, provides multiplexed streams with per-stream reliability and congestion control. A lost packet affects only the streams whose data was in that packet, rather than stalling every stream behind the TCP byte-order requirement. QUIC also integrates TLS 1.3 into the handshake and can reduce connection setup latency. This is a good example of a protocol deliberately choosing UDP's minimal service and then adding the guarantees it needs.

## 4.5 TCP and the application's message boundaries

Because TCP is a byte stream, application protocols must define their own framing. A common approach is a length prefix: the first few bytes indicate the length of the payload, and the receiver reads exactly that many bytes. Another approach is a delimiter, such as a newline, but that requires the protocol to ensure the delimiter cannot appear inside payload data or to escape it. HTTP defines message framing through headers such as `Content-Length` or chunked transfer encoding. A database protocol defines its own message format.

A common bug is to assume that one `read` call returns exactly one application message. TCP makes no such promise. A single read may return part of a message, multiple messages, or a partial header. Robust application code loops until it has the complete message or handles the partial data explicitly.

## 4.6 How to explain TCP and UDP in an interview

A concise answer might be:

> "TCP provides a connection-oriented, reliable, ordered byte stream. It establishes state with a three-way handshake, numbers bytes, acknowledges received data, retransmits lost segments, and uses flow and congestion control. UDP is a connectionless datagram service: it preserves message boundaries but provides no reliability, ordering, or congestion control. TCP's reliability comes with overhead and head-of-line blocking; UDP's minimalism lets applications or protocols such as QUIC implement the semantics they need. The choice depends on the application's tolerance for loss, latency, and ordering."

If the interviewer asks why a TCP connection takes time to establish, explain the handshake and the optional TLS negotiation that follows. If they ask why a file transfer uses TCP while a video call uses UDP, connect the answer to correctness versus timeliness: a missing file byte is unacceptable, while a late video frame may be worse than a dropped one.

## 4.7 Common misconceptions

**"UDP is unreliable, so it is bad."** UDP makes no delivery guarantee, but that is often exactly what a real-time application wants. Reliability can be added above UDP when it is needed, as QUIC does.

**"TCP guarantees message boundaries."** TCP guarantees a byte stream, not messages. The application must define framing.

**"A TCP ACK means the application received the data."** An ACK means the transport layer received a segment; the application may not have processed it yet. Application-level acknowledgements are a separate concern.

**"Congestion control is the same as flow control."** Flow control protects the receiver's buffer; congestion control protects the network. Both limit the sender, but for different reasons.

**"Retransmission always makes TCP slow."** Retransmission is a recovery mechanism. Under normal conditions, TCP delivers data without retransmitting every segment. The overhead comes from acknowledgements, connection state, and congestion control, not from retransmission alone.

## 4.8 Key takeaways

- TCP provides a reliable, ordered byte stream with connection state, acknowledgements, retransmission, flow control, and congestion control.
- The three-way handshake establishes the connection and exchanges initial sequence numbers.
- TCP sequence numbers count bytes; application protocols must add their own message framing.
- Flow control protects the receiver; congestion control protects the network.
- UDP provides a minimal datagram service with no delivery, ordering, or congestion guarantees; applications or protocols above it must add those properties if needed.
- QUIC and HTTP/3 show that UDP can be a foundation for reliable, secure transport when the application or protocol layer supplies the missing guarantees.

## Chapter 4 question bank

### Basic

**1. What is TCP?**

TCP is a connection-oriented transport protocol that provides a reliable, ordered byte stream. It establishes a connection with a three-way handshake, numbers bytes, acknowledges received data, retransmits lost segments, and uses flow and congestion control. Applications that use TCP must add their own message framing because TCP does not preserve message boundaries.

**Follow-up:** Does TCP guarantee that data is delivered exactly once?**

**Follow-up answer:** TCP provides a reliable byte stream, but duplicate segments can occur and the application may see repeated data after a connection disruption. Exactly-once semantics require application-level idempotency or a protocol designed for it; TCP's guarantee is closer to reliable ordered delivery than to exactly-once message processing.

**2. What is UDP?**

UDP is a connectionless transport protocol that sends datagrams without a handshake, without delivery guarantees, and without ordering or congestion control. It preserves datagram boundaries and adds a small header. UDP is useful when the application wants low overhead or needs to implement its own reliability, timing, or multicast semantics.

**Follow-up:** Is UDP unreliable?**

**Follow-up answer:** UDP does not provide reliability, but that is a contract, not necessarily a defect. A real-time application may prefer a fresh datagram to a late retransmission. A protocol such as QUIC can build reliability on top of UDP when it needs it.

**3. What is a TCP port?**

A TCP port is a 16-bit number that identifies a transport-layer endpoint on a host. Together with the source and destination IP addresses, it helps form a connection's identity. A web server typically listens on port 80 or 443, while a client uses an ephemeral local port for its side of the connection.

**Follow-up:** Is a port the same as an IP address?**

**Follow-up answer:** No. An IP address identifies a network interface; a port identifies a process or service endpoint on that interface. Multiple connections can share an IP address while using different port pairs.

**4. What is a socket?**

A socket is an API endpoint for network communication. In TCP, a connected socket represents a connection identified by the local and remote addresses and ports. In UDP, a socket can send and receive datagrams to multiple destinations. The socket abstraction hides the underlying protocol details while exposing operations such as connect, send, receive, and close.

**Follow-up:** Is a socket the same as a connection?**

**Follow-up answer:** Not exactly. A socket is the programming interface; a connection is the protocol state established between endpoints. A UDP socket can exist without a connection, while a TCP socket often represents one after `connect` or a successful accept.

**5. What is the TCP three-way handshake?**

The client sends a SYN segment with its initial sequence number. The server replies with a SYN-ACK, acknowledging the client's sequence number and sending its own. The client sends a final ACK acknowledging the server's sequence number. Both sides then have established connection state and know the other side is reachable.

**Follow-up:** Why not use a two-way handshake?**

**Follow-up answer:** A two-way exchange could establish one direction's state but not confirm that both endpoints can send and receive reliably. The third ACK ensures the server knows the client received its SYN-ACK and that the client's address is reachable. It also completes the sequence-number negotiation in both directions.

**6. What does a TCP acknowledgement number mean?**

The acknowledgement number indicates the next byte the receiver expects to receive. An ACK of 1,001 means all bytes up to 1,000 have been received. It is not a count of segments or messages; TCP numbers bytes in the stream.

**Follow-up:** What happens if the receiver gets bytes out of order?**

**Follow-up answer:** It buffers the out-of-order bytes and acknowledges the contiguous prefix it has received. The missing range can be retransmitted. The application reads only the contiguous stream, so it does not see gaps.

**7. What is TCP flow control?**

Flow control prevents a sender from overwhelming a receiver's buffer. The receiver advertises a window indicating how much data it can accept beyond the last acknowledged byte. If the buffer fills, the receiver can advertise a zero window and ask the sender to pause. When the receiver processes data, it sends an updated window.

**Follow-up:** Is flow control the same as congestion control?**

**Follow-up answer:** No. Flow control protects the receiver; congestion control protects the network. Both can limit the sender, but they respond to different signals and different bottlenecks.

**8. What is TCP congestion control?**

Congestion control adjusts the sender's rate to avoid overwhelming the network. A sender maintains a congestion window and increases it gradually when acknowledgements arrive; when loss is detected, it reduces the window. Algorithms such as slow start, congestion avoidance, CUBIC, and BBR implement different strategies, but the goal is to share capacity and adapt to changing conditions.

**Follow-up:** Why does TCP treat packet loss as congestion?**

**Follow-up answer:** In many networks, queue overflow is a common cause of loss, so loss is a useful signal that demand exceeds available capacity. This is a heuristic; loss can also come from corruption or wireless interference, which can make loss-based congestion control suboptimal in some environments.

**9. What is retransmission?**

Retransmission is the sender's recovery mechanism for lost or corrupted data. If an acknowledgement does not arrive within a timeout, the sender retransmits the segment. Fast retransmit can trigger earlier retransmission when duplicate acknowledgements indicate a missing segment. Selective acknowledgements can identify exactly which ranges are missing.

**Follow-up:** Does retransmission always mean the packet was lost?**

**Follow-up answer:** Not necessarily. An acknowledgement may have been lost, or the timeout may be shorter than the round-trip time. The sender retransmits defensively; the receiver's sequence numbers allow it to discard duplicates.

**10. Why does TCP use a byte stream rather than preserving message boundaries?**

TCP is designed as a general-purpose reliable transport, not a message-oriented protocol. Treating data as a continuous byte stream lets it segment and reassemble arbitrarily without requiring the application to align messages with packet boundaries. The trade-off is that application protocols must define their own framing, such as length prefixes or delimiters.

**Follow-up:** What are the advantages of this design?**

**Follow-up answer:** It is flexible and efficient. The transport does not need to understand application message sizes, and applications can use different framing schemes. The cost is that application code must handle partial reads and reassembly.

### Intermediate

**11. Explain the TCP connection termination sequence.**

One side sends a FIN to indicate that it has finished sending data. The other side acknowledges the FIN and may continue sending its own data. When that side is ready, it sends its own FIN, and the first side acknowledges. The connection is closed after both sides have completed their closes. The side that actively closes may enter `TIME_WAIT` to handle late segments and delayed duplicates.

**Follow-up:** Why is termination not simply one FIN and one ACK?**

**Follow-up answer:** Each direction is independent. One side may be finished sending while the other still has data to send. A single FIN/ACK exchange could close the connection prematurely and discard the second side's pending data. The four-way exchange allows each direction to close separately.

**12. What is `TIME_WAIT`, and why does it exist?**

`TIME_WAIT` is a state entered by the side that actively closes a connection. It keeps the connection around for a period (often two maximum segment lifetimes) so that late duplicate segments can be handled and so a delayed FIN from an old connection is not mistaken for part of a new one. It is not a leak; it is a deliberate reliability mechanism.

**Follow-up:** Why can many `TIME_WAIT` sockets be a problem?**

**Follow-up answer:** Each one consumes a port and kernel state. A server that handles many short-lived connections can accumulate a large number of `TIME_WAIT` sockets. This is usually manageable, but under extreme connection churn it can exhaust ephemeral ports or memory. Connection reuse and tuning can reduce the impact.

**13. How does TCP avoid overwhelming a slow receiver?**

The receiver advertises a window based on its available buffer. The sender limits unacknowledged data to that window. If the receiver cannot keep up, the window shrinks; if it becomes zero, the sender pauses until the receiver advertises space again. This flow control is separate from congestion control, which responds to network conditions.

**Follow-up:** Can the receiver's window change during a connection?**

**Follow-up answer:** Yes. The window is updated as application data arrives and buffers free up. A connection's throughput can vary because the receiver's available buffer changes over time.

**14. Why can UDP be used for DNS if DNS sometimes needs reliability?**

DNS uses UDP for ordinary queries because they are small and a timeout can be followed by a retry. For larger responses, zone transfers, or situations where UDP is unsuitable, DNS can use TCP. DNS also uses its own retry and caching behavior; it does not rely on the network to guarantee delivery of every query.

**Follow-up:** Does DNS over HTTPS change the transport?**

**Follow-up answer:** DNS over HTTPS carries DNS queries inside HTTPS, which typically runs over TCP and TLS. It changes the path and the privacy properties, but the DNS message format and resolution semantics remain. DNS over TLS similarly encapsulates DNS in a TLS channel.

**15. Why can a UDP application still experience head-of-line blocking?**

UDP itself does not impose ordering, but the application may process messages sequentially or wait for a missing message before acting. A real-time application might skip late packets rather than wait, while another might buffer them. Head-of-line blocking is not only a transport property; it depends on how the application handles arrival order and loss.

**Follow-up:** How does QUIC address head-of-line blocking?**

**Follow-up answer:** QUIC provides multiple independent streams over one connection. A lost packet affects only the streams whose data was in that packet, rather than blocking all later bytes as TCP's single ordered byte stream would. The application still has to handle stream-level flow control and retransmission.

### Advanced

**16. Why can TCP throughput be limited by the congestion window rather than the receiver window?**

The sender may have plenty of receiver buffer space but still be constrained by the network. The congestion window limits in-flight data based on loss and delay signals. If the congestion window is small, the sender cannot keep the link full even if the receiver advertises a large window. The two windows interact; the effective limit is the smaller one, along with other protocol constraints.

**Follow-up:** How would you distinguish the two limits?**

**Follow-up answer:** Measure the receiver-advertised window and the sender's congestion behavior. If the receiver window is large but throughput remains low, congestion or loss is likely. If the receiver window is small, the receiver's buffer or processing rate is the bottleneck.

**17. Why can a TCP connection survive a temporary increase in latency but fail after a path change?**

TCP adapts its congestion window and retransmission timers to measured latency, so a temporary increase may reduce throughput without breaking the connection. A path change can alter the IP address or route, invalidating the connection's four-tuple; it may also change the round-trip time enough to cause timeouts. TCP does not automatically re-establish itself on a new path.

**Follow-up:** What mechanisms help with mobility?**

**Follow-up answer:** Application-level reconnection, session resumption, and specialized mobility protocols can help. Some networks use NAT traversal or tunneling to maintain reachability. Ordinary TCP remains tied to its endpoints and path.

**18. Why can UDP be preferable for real-time media even though it lacks reliability?**

Real-time media values timeliness over completeness. A retransmitted audio packet may arrive after the moment it was needed, adding latency without improving the conversation. UDP lets the application drop late packets, use forward error correction, or adapt the encoding to current conditions. The application still needs to handle loss, jitter, and congestion, but it can do so with policies suited to real time.

**Follow-up:** Does UDP guarantee low latency?**

**Follow-up answer:** No. UDP removes TCP's handshake and congestion-control behavior, but the network path, queueing, and application processing still contribute latency. UDP gives the application more control; it does not make the network instantaneous.

**19. Why can TCP's congestion control be unfair to certain flows?**

Congestion control algorithms differ in how aggressively they increase their sending rate and how they respond to loss. A flow with a shorter round-trip time may complete a round trip faster and increase its window more quickly; a flow using a different algorithm may behave differently. Fairness depends on the algorithm, the network, and the traffic mix. Researchers and operators study these effects because unfairness can harm latency-sensitive applications.

**Follow-up:** Is TCP always fair?**

**Follow-up answer:** No. TCP's fairness is a design goal under specific assumptions, not a universal guarantee. Different versions, options, and network conditions can produce different shares of capacity.

**20. Why can a firewall or middlebox interfere with a protocol?**

Middleboxes often make assumptions about ports, packet patterns, or payloads. A firewall may block UDP or unexpected ports; a NAT may not rewrite application-embedded addresses; a proxy may terminate TLS. These devices were designed for a different network model, and new protocols must work within their constraints or provide fallback behavior.

**21. Why can a TCP connection be slow to start even on a fast network?**

The handshake requires at least one round trip before data can flow, and TLS adds another exchange for HTTPS. Slow start may begin with a small congestion window, so the first few packets do not immediately use the full path capacity. DNS resolution may add another round trip if the address is not cached. On a fast link, these fixed costs can still dominate a small request.

**Follow-up:** How can session resumption reduce startup cost?**

**Follow-up answer:** A resumed TLS session can skip some of the certificate and key-exchange work, and a reused TCP connection avoids a new handshake. HTTP/3's 0-RTT mode can send data even earlier, but it introduces replay risks and is suitable only for operations that are safe to repeat.

**22. Why can a TCP zero-window condition occur even when the receiver is not slow?**

The receiver's advertised window reflects available buffer space, not just application processing speed. A burst of incoming data can fill the buffer before the application reads it, even if the application is fast overall. The window can shrink to zero temporarily and then reopen. Flow control protects the receiver's memory; it does not necessarily indicate a permanently slow consumer.

**Follow-up:** How does the sender recover from a zero window?**

**Follow-up answer:** It stops sending new data and waits for a window update. When the receiver processes buffered data, it advertises new space, and the sender resumes. If the zero window persists, the connection can stall; the application may time out.

**23. Why can a TCP checksum fail to detect some errors?**

A checksum is designed to detect common accidental corruption, not to provide cryptographic integrity. Certain patterns of bit errors can cancel each other, and an attacker can recompute the checksum. Higher-layer cryptographic integrity checks are needed when tampering is a concern. The checksum is still useful for catching ordinary transmission errors.

**Follow-up:** Does TLS replace the TCP checksum?**

**Follow-up answer:** TLS adds its own integrity protection for the application data, but it does not make the TCP checksum meaningless. The TCP checksum protects the transport segment; TLS protects the encrypted application stream. They operate at different layers.

**24. Why can a UDP datagram be duplicated or reordered?**

UDP does not provide sequencing or duplicate suppression. The network may duplicate a packet, or packets may take different paths and arrive out of order. The application must include a sequence number, timestamp, or transaction identifier if it needs to detect duplicates or reorder data. This is one reason UDP protocols often define their own reliability semantics.

**Follow-up:** Does QUIC solve duplication and reordering?**

**Follow-up answer:** QUIC provides connection-level reliability and ordering within streams, including duplicate detection and retransmission. It still relies on UDP as the underlying transport, but it adds the guarantees that UDP itself does not provide.

**25. Why can a TCP connection be reset rather than closed gracefully?**

A reset can be sent when a host receives data for a connection it no longer has, when an application closes an associated socket abruptly, or when a middlebox detects an invalid state. A reset is a stronger failure signal than a FIN: it tells the peer that the connection is being torn down immediately. Applications should treat a reset as a connection failure and decide whether to retry safely.
