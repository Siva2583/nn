# Chapter 2 — Layering, Encapsulation, and the Models

Layering is not bureaucracy; it is a way to make one layer's changes invisible to the others. Encapsulation is the mechanism that makes that possible.

## The mechanism

The **OSI model** divides communication into seven layers: physical, data link, network, transport, session, presentation, application. The **TCP/IP model** compresses this into four: link, internet, transport, application. The mapping is imperfect — TLS, for instance, encrypts and encodes data but is not a clean fit for "presentation," and HTTP/2 blurs transport concerns. The models are vocabularies for describing functions, not descriptions of packet structure.

**Encapsulation** wraps payload in the control information each layer needs. An HTTP message becomes a TCP segment (ports, sequence numbers, checksum), then an IP packet (addresses, TTL), then an Ethernet frame (MAC addresses, frame check sequence), then bits on the wire. Each layer adds what it needs and passes the rest upward unchanged.

**Decapsulation** is the reverse. A router examines the IP header, decrements the TTL, and forwards; it does not need to parse TCP or HTTP. A host's TCP stack reassembles the byte stream; the application reads the message. This division of labor is why new application protocols can run over existing IP infrastructure without changing routers.

## Where it breaks

Layering leaks in practice. Middleboxes rewrite addresses, terminate TLS, or inspect payloads, which breaks the assumption that lower layers are transparent. NAT rewrites addresses inside headers and breaks protocols that embed addresses in their payload. And "layer 4" versus "layer 7" load balancing is not marketing: a layer-4 device forwards connections without understanding HTTP, while a layer-7 device can route by path, header, or cookie.

## Interview answer

"Layering separates concerns so that each layer provides a service to the layer above and relies on the layer below. Encapsulation adds layer-specific headers as data moves down the stack, and decapsulation removes them on the way up. Routers work at the network layer using destination addresses; switches work at the link layer using MAC addresses; endpoints interpret the application protocol. The OSI seven-layer model is a teaching vocabulary, while the TCP/IP four-layer model reflects the protocols actually deployed; real systems blur the boundaries, and middleboxes such as NAT and TLS terminators are a common source of surprises."

## Traps

- **"OSI is how packets are built."** It is a reference model; real stacks do not map one-to-one.
- **"A router reads the HTTP request."** Ordinary routing examines network-layer headers only.
- **"Encapsulation equals encryption."** Headers make data routable, not secret.

## Key terms

- **PDU** — protocol data unit; segment at transport, packet at network, frame at link.
- **TTL** — hop limit decremented by each router to prevent loops.
- **MTU** — maximum transmission unit; oversized packets are fragmented or dropped.
- **Middlebox** — a device that inspects or modifies traffic beyond ordinary forwarding.

## Questions

**1. Why does a router decrement TTL?** — To bound packet lifetime; when it reaches zero the packet is discarded and an error may be returned, preventing loops.

*Follow-up:* Is TTL a time limit? — No; it is a hop count, so fast links can traverse many routers within the same second.

**2. What happens to a packet larger than the path MTU?** — The sender fragments it, or the router returns "fragmentation needed," and modern stacks use path-MTU discovery to avoid fragmentation.

*Follow-up:* Why avoid fragmentation? — Each fragment must be reassembled, and losing one loses the whole datagram.

**3. Why can a switch flood a frame?** — When it does not yet know the destination MAC address, it forwards the frame out all ports except the incoming one; the reply teaches it the location.

*Follow-up:* Is that harmful? — It exposes traffic to unintended ports, which is why segmentation and port security matter.

**4. Where does TLS sit relative to the models?** — Between transport and application, often loosely described as presentation-layer functionality; it is not one of the seven OSI layers in practice.

*Follow-up:* Why does that matter for troubleshooting? — A TLS failure can be caused by certificate validation, clock skew, or the network path, not by HTTP itself.