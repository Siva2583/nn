# Chapter 2 — The OSI and TCP/IP Models

## 2.1 Why layered models exist

A network protocol stack solves too many problems at once to be designed as a single monolithic specification. Layering divides the problem: one layer handles addressing and routing, another handles reliable delivery, another handles application semantics. Each layer offers a service to the layer above it and consumes services from the layer below it. This separation lets engineers change one layer without rewriting all the others.

The **OSI model** and the **TCP/IP model** are both attempts to describe this division of labor. They are not physical objects or mandatory implementation standards. They are conceptual maps. A real packet does not carry a label saying "this byte belongs to OSI layer 4"; the layers exist in the design and in the software that processes the data.

A useful analogy is a postal system with standardized envelopes. The application writes a letter; the postal service handles addressing, sorting, and delivery; the transport network moves trucks; the physical infrastructure carries the trucks. Each layer has a different vocabulary and responsibility. If the letter's content changes, the postal routing rules do not necessarily change. If the delivery network changes, the letter's format can remain the same.

### The value of abstraction

Layering makes protocols easier to reason about and easier to evolve. HTTP can run over TCP, and TCP can run over IPv4 or IPv6; the application protocol does not need to be rewritten for every link technology. Conversely, a new physical medium can be introduced without changing HTTP. This modularity is not perfect — real systems leak across boundaries — but it is a powerful design principle.

Layering also helps with troubleshooting. If a web page fails to load, you can ask separate questions: Is DNS resolving? Is TCP connecting? Is TLS negotiating? Is the HTTP request reaching the server? Each question maps to a different layer and a different set of tools.

## 2.2 The seven OSI layers

The OSI model divides communication into seven layers. The exact boundaries are debated, and not every modern protocol maps cleanly onto them, but the model is still a common vocabulary.

| Layer | Name | Core responsibility | Examples |
|---|---|---|---|
| 7 | Application | User-facing network services and message semantics | HTTP, DNS, SMTP, SSH, FTP |
| 6 | Presentation | Data representation, encoding, compression, encryption | TLS/SSL (often placed here), character encodings, serialization formats |
| 5 | Session | Establishing, managing, and terminating sessions | Session tokens, RPC session management, dialogue control |
| 4 | Transport | End-to-end delivery, segmentation, reliability, flow control | TCP, UDP, QUIC |
| 3 | Network | Logical addressing and routing between networks | IP, ICMP, routing protocols |
| 2 | Data link | Framing, local delivery, error detection on a link | Ethernet, Wi-Fi, PPP, MAC addressing |
| 1 | Physical | Bits on the medium: voltages, light, radio waves | Copper, fiber, radio |

### Layer 7 — Application

The application layer contains the protocols that implement user-facing services. HTTP defines request methods, headers, status codes, and message bodies. DNS defines how names are resolved to addresses. SMTP defines how mail is transferred. These protocols are "application" in the sense that they describe application-level messages; they still rely on lower layers for transport.

### Layer 6 — Presentation

The presentation layer is often described as handling data representation: character encoding, compression, encryption, and serialization. In modern Internet architecture, these functions are not always a separate layer. TLS provides encryption and integrity between transport and application; JSON or Protobuf serialization happens inside an application protocol. The OSI presentation layer is a useful conceptual category, but treating it as a rigid layer can lead to confusion. A better statement is that applications must agree on how bytes are interpreted, and protocols such as TLS and HTTP/2 address parts of that problem.

### Layer 5 — Session

The session layer manages dialogues: establishing a session, maintaining state, and ending it. In practice, session management is often implemented by application protocols or libraries. HTTP is stateless at the protocol level; cookies, tokens, and server-side session stores add application-level sessions. Some remote-procedure-call systems manage session state explicitly. The OSI session layer is therefore more visible in conceptual discussions than as a distinct protocol in most web traffic.

### Layer 4 — Transport

The transport layer provides end-to-end communication between processes. It uses **ports** to identify applications on a host. TCP provides connection-oriented, reliable, ordered delivery with flow control and congestion control. UDP provides a minimal datagram service: messages are sent independently, with no handshake, no guaranteed delivery, and no ordering. The transport layer is where many of the reliability and performance trade-offs discussed in Chapter 4 live.

### Layer 3 — Network

The network layer moves packets between networks. IP provides logical addressing and forwarding. Routers examine destination IP addresses and choose a path. IP is best-effort: it does not guarantee delivery, ordering, or duplicate suppression. Routing protocols allow routers to learn paths; ICMP carries diagnostic and error messages such as "destination unreachable" or "time exceeded."

### Layer 2 — Data link

The data-link layer moves frames between directly connected devices. Ethernet and Wi-Fi define how frames are formatted, how medium access is coordinated, and how local addresses are used. Switches forward frames based on MAC addresses. The data-link layer provides error detection, often through a frame check sequence, but it generally does not provide end-to-end reliability. A frame can be corrupted or dropped, and higher layers must detect and recover from that.

### Layer 1 — Physical

The physical layer defines how bits are represented on a medium: electrical voltages, optical signals, or radio frequencies. It also covers connectors, pin assignments, and signaling rates. Physical-layer problems — a damaged cable, interference, a misconfigured radio channel — can look like higher-layer failures because the symptoms are often "the connection does not work."

## 2.3 Encapsulation and decapsulation

**Encapsulation** is the process of wrapping data in the headers (and sometimes trailers) of the protocol at each layer. As a message moves down the stack, each layer adds its own control information. At the receiver, **decapsulation** reverses the process: each layer removes and interprets its header, then passes the payload upward.

A simplified view of an HTTP request traveling over TCP/IP and Ethernet:

```text
Application data:  HTTP request (method, path, headers, body)
        |
        v
Transport:         TCP header + HTTP request bytes
        |
        v
Network:           IP header + TCP segment
        |
        v
Data link:         Ethernet header + IP packet + frame check sequence
        |
        v
Physical:          bits on the wire
```

At the receiver, the process runs in reverse. The Ethernet hardware checks the frame and removes the Ethernet header; the IP layer examines the destination address and removes the IP header; the TCP layer reassembles the byte stream and delivers it to the socket; the application reads the HTTP request.

Encapsulation is not encryption. Adding a header does not make the payload secret; it adds metadata. Encryption, when used, protects the payload's confidentiality and integrity, usually at a layer above the network headers. A packet capture can show TCP and IP headers even when the application payload is encrypted.

### What happens at a router?

A router typically operates at the network layer. It receives a frame, checks the destination MAC address, removes the frame header, examines the IP destination address, chooses a next hop, and builds a new frame for the next link. The IP packet's payload — including the TCP header and application data — remains largely intact, although fields such as TTL may change. The router does not need to understand the HTTP request to forward it. This separation of concerns is what allows routers to scale: they move packets based on addresses, not application content.

### What happens at a switch?

An Ethernet switch operates primarily at the data-link layer. It learns which MAC addresses are reachable on which ports and forwards frames accordingly. A switch does not normally inspect IP addresses or TCP ports. A layer-3 switch or router combines switching and routing, but the conceptual distinction remains useful.

## 2.4 A real request traced through the layers

Consider a browser requesting `https://example.com/page`.

1. **Application layer.** The browser parses the URL, decides it needs an HTTPS GET, and prepares an HTTP request. Before sending it, it needs the server's IP address, which requires a DNS lookup.
2. **DNS.** The browser or operating system resolver sends a DNS query. DNS is often carried over UDP for ordinary queries, with TCP used for larger responses or zone transfers. The resolver returns an IP address, or a CNAME chain that ultimately yields one.
3. **Transport layer.** The browser opens a TCP connection to the server's IP address and port 443. TCP performs a three-way handshake: the client sends SYN, the server replies SYN-ACK, and the client sends ACK. The handshake establishes sequence numbers and confirms that both sides can send and receive.
4. **TLS.** Over the established TCP connection, the browser and server perform a TLS handshake. They negotiate a protocol version and cipher suite, validate the server's certificate, and derive session keys. From this point, HTTP messages are encrypted inside TLS records.
5. **Network layer.** The HTTP request, encrypted by TLS, is passed to TCP, which segments it into pieces that fit the connection's window and the path's constraints. Each TCP segment is wrapped in an IP packet with the destination address.
6. **Data-link and physical layers.** The IP packet is wrapped in a frame appropriate for the local link — Ethernet in a data center, Wi-Fi on a laptop, or a cellular radio protocol. The frame is transmitted as signals. If the packet must cross networks, routers forward it hop by hop, each time using a new link-layer frame.
7. **Server side.** The server's network stack receives the frames, reassembles the IP packets, orders and reassembles the TCP stream, and passes the encrypted bytes to the TLS implementation. TLS decrypts and verifies the records. The HTTP server parses the request and produces a response.
8. **Return path.** The response follows the reverse path: HTTP response, TLS encryption, TCP segmentation, IP routing, link-layer framing, and physical transmission. The browser decrypts, parses, and renders the page, potentially making many more requests for images, scripts, and stylesheets.

This trace spans every layer, but it is not a strict sequence in which each layer finishes before the next begins. Encapsulation happens as data moves down the stack; the server's decapsulation happens concurrently with the client's work. The layered model is a way to organize dependencies, not a stopwatch.

## 2.5 OSI versus TCP/IP

The TCP/IP model is usually described with four layers:

1. **Application layer** — HTTP, DNS, SMTP, SSH, and other application protocols.
2. **Transport layer** — TCP, UDP, and QUIC.
3. **Internet layer** — IP, ICMP, and routing protocols.
4. **Network access / link layer** — Ethernet, Wi-Fi, and the physical media.

Some textbooks use a five-layer model that splits the network-access layer into data link and physical layers. The five-layer version is closer to the OSI model and is convenient for teaching. The four-layer version reflects the original TCP/IP design, where the link layer was assumed to vary and the protocols above it did not need to know its details.

The OSI model is more granular and was designed as a general reference model. The TCP/IP model is more pragmatic and reflects the protocols that actually run the internet. The OSI session and presentation layers do not correspond to separate protocols in most web traffic; TLS and application serialization blur the boundaries. This does not mean OSI is useless. It provides a vocabulary for discussing functions — encryption, session state, framing, routing — that the TCP/IP model leaves implicit or combines.

A good interview answer avoids claiming that one model is "correct" and the other is obsolete. The useful distinction is that OSI is a reference model for classifying functions, while TCP/IP describes the architecture of the internet's core protocols.

## 2.6 Common layer-confusion traps

**"`TLS is layer 6."** TLS is often placed at the presentation layer because it encrypts and encodes data, but it is not a separate OSI layer in practice. It is a protocol that runs between an application protocol and a transport protocol. In HTTP/2 and HTTP/3, TLS is tightly integrated with the application protocol. Treating TLS as a rigid layer can obscure the fact that its security properties depend on the handshake, certificate validation, and record protection.

**"`DNS is always UDP."** Ordinary DNS queries often use UDP because they are small and latency-sensitive. DNS responses that exceed the UDP size limit, zone transfers, and some security extensions use TCP. DNS over HTTPS and DNS over TLS encapsulate DNS in application protocols. The statement "DNS uses UDP" is a useful default, not an absolute rule.

**"`A router is a layer-2 device."** A router forwards packets between networks using IP addresses, which is layer 3. A switch forwards frames within a local network using MAC addresses, which is layer 2. A home "router" often combines a router with an Ethernet switch, a wireless access point, and a NAT device, which is why the product name can obscure the layer.

**"`The transport layer guarantees delivery."** TCP provides reliable, ordered delivery under its assumptions, but UDP does not. Even TCP's reliability is not absolute in the face of network partitions or application crashes; it provides retransmission and connection state, not a guarantee that the application will receive a response.

**"`Encapsulation adds a header at every layer."** Some layers add trailers rather than headers, and some protocols use fixed-length fields or length prefixes. The precise framing varies. The conceptual point is that each layer adds control information relevant to its job.

## 2.7 How to explain layering in an interview

A concise answer might be:

> "Layering separates concerns so that each protocol can rely on the services below it without reimplementing them. The OSI model is a seven-layer reference model; the TCP/IP model is the pragmatic four-layer architecture of the internet. Encapsulation adds protocol headers as data moves down the stack and removes them as it moves up. A router forwards IP packets between networks, while a switch forwards Ethernet frames within a local network. In practice, the boundaries are conceptual: TLS sits between transport and application, and HTTP/3 integrates transport and security in ways that do not map perfectly onto the OSI diagram."

If the interviewer asks where TLS fits, explain that it provides confidentiality and integrity for application data and is commonly described as a presentation-layer or transport-security protocol, but it is not a separate OSI layer. That nuanced answer shows you understand the model without treating it as a rigid taxonomy.

## 2.8 Common misconceptions

**"The OSI model is the protocol stack the internet uses."** The internet's core protocols are better described by TCP/IP. OSI is a reference model; its layer boundaries are not literal packet fields.

**"Every protocol belongs to exactly one layer."** Many protocols span layers or combine functions. TLS, QUIC, and HTTP/2 blur the boundaries. Classification is a teaching tool, not a law of nature.

**"A switch and a router are interchangeable."** A switch forwards frames within a local network; a router forwards packets between networks. A device can perform both functions, but the functions are distinct.

**"The application layer is where user data begins and ends."** Application-layer protocols define message semantics, but they depend on transport, network, and link layers. A browser's HTTP request is not delivered by the application layer alone.

**"More layers mean better design."** Layering is a tool for managing complexity. Adding layers can create overhead and unclear boundaries. The OSI model's seven layers are a reference, not a requirement that every system implement seven distinct components.

## 2.9 Key takeaways

- Layering separates concerns and allows protocols to evolve independently.
- OSI's seven layers provide a vocabulary; TCP/IP's four layers describe the internet's practical architecture.
- Encapsulation adds control information as data moves down the stack; decapsulation removes it at the receiver.
- Routers operate at the network layer; switches operate primarily at the data-link layer.
- A real HTTPS request traverses DNS, TCP, TLS, IP, the link layer, and the physical medium, then reverses the process at the server.
- Layer labels are useful for reasoning, but real protocols often span or combine layers.

## Chapter 2 question bank

### Basic

**1. Why are network protocols organized in layers?**

Layering separates concerns so that each layer can provide a service to the layer above it and rely on the layer below it. Addressing, routing, reliable delivery, and application semantics are different problems; separating them lets engineers change one layer without rewriting all the others. It also makes troubleshooting more systematic.

**Follow-up:** Does layering mean each layer is completely independent?**

**Follow-up answer:** No. Layers depend on one another, and real protocols often span boundaries. Layering is a design abstraction, not a physical wall. TLS, for example, sits between transport and application and blurs the OSI presentation-layer boundary.

**2. What are the seven OSI layers?**

From top to bottom: application, presentation, session, transport, network, data link, and physical. The application layer carries user-facing protocol semantics; presentation handles representation and encryption; session manages dialogue; transport provides end-to-end delivery; network handles logical addressing and routing; data link handles local framing; physical transmits bits.

**Follow-up:** Which OSI layer does HTTP belong to?**

**Follow-up answer:** HTTP is an application-layer protocol. It defines request methods, headers, status codes, and message framing. It relies on lower layers for transport and delivery.

**3. What are the four layers of the TCP/IP model?**

The application layer, transport layer, internet layer, and link/network-access layer. The application layer includes HTTP, DNS, and other user-facing protocols; transport includes TCP and UDP; internet includes IP and routing; the link layer covers Ethernet, Wi-Fi, and the physical media. Some textbooks split the link layer into data link and physical layers.

**Follow-up:** Why do some diagrams show five layers instead of four?**

**Follow-up answer:** The five-layer model separates the data-link and physical layers for teaching convenience. It is closer to the OSI model and makes the framing versus signaling distinction explicit. The four-layer model reflects the original TCP/IP design, where the link layer was treated as a variable foundation.

**4. What is encapsulation?**

Encapsulation is the process of wrapping data in the control information of each protocol layer as it moves down the stack. An HTTP message becomes a TCP segment, which becomes an IP packet, which becomes a frame, which is transmitted as bits. Each layer adds the information it needs to perform its job.

**Follow-up:** Is encapsulation the same as encryption?**

**Follow-up answer:** No. Encapsulation adds headers and framing; it does not make the payload secret. Encryption protects confidentiality and integrity, usually at a higher layer. A packet capture can show TCP and IP headers even when the application payload is encrypted.

**5. What is decapsulation?**

Decapsulation is the reverse process at the receiver. Each layer removes and interprets its own header, then passes the payload upward. The Ethernet layer checks the frame, the IP layer examines the destination address, the TCP layer reassembles the byte stream, and the application reads the message.

**Follow-up:** Does every layer inspect every header?**

**Follow-up answer:** No. A router typically examines the IP header and may not inspect TCP or application headers. A host's TCP stack examines TCP headers; the application examines HTTP headers. Each layer consumes the information relevant to its job.

**6. What is a PDU?**

A protocol data unit is the unit of data exchanged at a particular layer. A common shorthand is application data, TCP segment, IP packet, and Ethernet frame. The names are not perfectly universal, but they help distinguish the layer-specific wrappers around the same payload.

**Follow-up:** Why does the name change from segment to packet to frame?**

**Follow-up answer:** Each layer has a different header and responsibility. TCP's header supports ports, sequence numbers, and reliability; IP's header supports addressing and routing; Ethernet's header supports local delivery and error detection. The terminology reflects those different roles.

**7. What does a router do?**

A router forwards packets between networks. It examines the destination IP address, consults its routing table, chooses a next hop, and sends the packet toward that hop. Routers operate primarily at the network layer; they do not need to understand the HTTP request inside a TCP segment.

**Follow-up:** Does a router modify the application data?**

**Follow-up answer:** Generally no. It may modify network-layer fields such as TTL and may rewrite the link-layer frame for the next hop, but the TCP segment and application payload remain intact. Some middleboxes perform deeper inspection, but that is not ordinary routing.

**8. What does an Ethernet switch do?**

An Ethernet switch forwards frames within a local network based on MAC addresses. It learns which MAC addresses are reachable on which ports and forwards frames only where needed. A switch does not normally route between IP subnets; it keeps traffic within the same broadcast domain.

**Follow-up:** Can a switch inspect IP addresses?**

**Follow-up answer:** A basic layer-2 switch does not need to; it forwards based on MAC addresses. A layer-3 switch or router can inspect IP addresses and make routing decisions, but that is a different function.

**9. What is the difference between the OSI and TCP/IP models?**

OSI is a seven-layer reference model designed to classify network functions. TCP/IP is the practical four-layer architecture of the internet. OSI separates presentation and session functions; TCP/IP tends to combine them into the application layer. OSI is useful for discussion; TCP/IP reflects the protocols that actually run the internet.

**Follow-up:** Is one model more correct than the other?**

**Follow-up answer:** Neither is a literal description of packet structure. They answer different questions: OSI provides a vocabulary for functions, while TCP/IP describes a working protocol suite. Real systems often combine or blur the categories.

**10. Why is layering useful for troubleshooting?**

It gives a structured way to isolate a fault. If a name does not resolve, the problem is likely in DNS; if a connection cannot be established, it may be TCP or routing; if the connection works but the request fails, it may be TLS or HTTP. Each layer has its own tools and observable signals. Layering does not guarantee a clean boundary, but it provides a useful checklist.

**Follow-up:** Can a problem span multiple layers?**

**Follow-up answer:** Yes. A TLS failure may depend on certificate validation, time synchronization, and the network path. A slow request may involve DNS, TCP, server processing, and the client. Layering helps organize the investigation, not pretend the layers are independent.

### Intermediate

**11. Trace an HTTPS request through the layers.**

The browser parses the URL and resolves the host through DNS. It opens a TCP connection to the server's IP address and port 443. Over that connection, it performs a TLS handshake, validates the certificate, and derives session keys. The HTTP request is encrypted inside TLS records, segmented by TCP, wrapped in IP packets, and framed by the link layer. The server reverses the process: link layer, IP, TCP, TLS, HTTP. The response follows the reverse path.

**Follow-up:** Where exactly does TLS sit in the OSI model?**

**Follow-up answer:** It is often described as sitting between the application and transport layers, or loosely at the presentation layer because it encrypts and encodes data. It is not one of the seven OSI layers in practice. The useful description is that TLS provides a secure channel beneath HTTP and above TCP.

**12. What happens to a packet at a router?**

The router receives a frame, checks the destination MAC address, removes the frame header, and examines the IP destination address. It looks up the destination prefix in its routing table and chooses a next hop. It decrements the TTL, builds a new link-layer frame for the next hop, and forwards the packet. The TCP segment and application payload remain intact.

**Follow-up:** Why does the router need to rebuild the frame?**

**Follow-up answer:** The next hop may be on a different link technology with different addressing and framing. The IP packet is the end-to-end unit; the link-layer frame is local to each hop. Rebuilding the frame lets the same packet traverse Ethernet, fiber, or a wireless link.

**13. How does a switch differ from a router?**

A switch forwards frames within a local network using MAC addresses. A router forwards packets between networks using IP addresses. A switch generally does not separate broadcast domains; a router does. A device can combine both functions, but the forwarding decisions are conceptually different.

**Follow-up:** Why is a layer-3 switch sometimes called a router?**

**Follow-up answer:** Because it performs IP routing at high speed, often in hardware. The boundary between a high-end switch and a router can be blurry in products, but the core distinction remains frame forwarding versus packet routing.

**14. What is the role of TCP in HTTP?**

HTTP is an application protocol; TCP provides the reliable, ordered byte stream over which HTTP/1.1 and HTTP/2 messages are carried. TCP handles segmentation, acknowledgements, retransmission, and flow control. HTTP defines request methods, status codes, headers, and message framing. Neither layer alone provides a complete web transaction.

**Follow-up:** Why can HTTP/3 not use TCP?**

**Follow-up answer:** HTTP/3 uses QUIC over UDP to avoid TCP's shared byte-stream head-of-line blocking and to integrate transport security and multiplexing differently. It is not that TCP is unusable; it is a deliberate architectural choice with different trade-offs.

**15. What happens if a packet is corrupted in transit?**

The link-layer frame check sequence or the transport checksum may detect the corruption. The frame or segment is discarded, and a reliable transport protocol retransmits it. If the corruption is not detected, it could cause an application-level error; cryptographic integrity checks at a higher layer provide stronger protection against deliberate tampering.

**Follow-up:** Is a checksum a security mechanism?**

**Follow-up answer:** A basic checksum detects accidental errors, not deliberate modification. An attacker can recompute a checksum. Cryptographic message authentication codes or digital signatures are needed for security-sensitive integrity.

### Advanced

**16. Why does the OSI model not map perfectly onto real protocols?**

OSI was designed as a general reference model, while real protocols evolved pragmatically. TLS combines encryption and authentication in ways that do not fit neatly into presentation; HTTP/2 and HTTP/3 integrate transport concerns; QUIC combines transport, congestion control, and TLS. The model is still useful for naming functions, but treating it as a strict implementation checklist leads to confusion.

**Follow-up:** Is that a weakness of the OSI model?**

**Follow-up answer:** It is a limitation of any abstraction. The model's value is in providing a shared vocabulary, not in prescribing exact boundaries. The TCP/IP model is similarly an abstraction; real stacks are messier than either diagram.

**17. Why can a router forward a packet without understanding the application protocol?**

Routing depends on network-layer addressing, not application content. The router needs to deliver the packet to the correct next network; the application protocol is interpreted by the endpoints. This separation is what allows routers to scale and allows new application protocols to run over existing IP infrastructure.

**Follow-up:** What are the limits of this separation?**

**Follow-up answer:** Middleboxes may inspect or modify application traffic for security, load balancing, or protocol translation. Network address translation can also break protocols that embed addresses. The clean separation is an ideal; production networks add exceptions.

**18. Why can a packet be dropped even on a reliable link?**

A link may have a checksum and retransmission, but queues can overflow, devices can fail, or routes can change. "Reliable" usually means best-effort with error detection, not an absolute guarantee. Higher layers may add retransmission, but they cannot eliminate congestion or hardware failure.

**Follow-up:** How does TCP handle a dropped packet?**

**Follow-up answer:** The sender's acknowledgement timer expires or the receiver sends duplicate acknowledgements, triggering retransmission. The congestion window may be reduced. The application sees a delay, not necessarily an error, unless the connection fails.

**19. Why can a protocol be both simple and complex at the same time?**

A protocol's core rules may be simple — HTTP's request-response structure — while its optional features, security requirements, caching rules, and interoperability edge cases are extensive. Implementations must handle headers, status codes, content negotiation, intermediaries, and many failure modes. Simplicity at the conceptual level does not mean the implementation is trivial.

**Follow-up:** How does that affect interview answers?**

**Follow-up answer:** A good answer starts with the simple model and then qualifies it. "HTTP is request-response" is true but incomplete; adding statelessness, methods, status codes, and the role of intermediaries gives a useful picture without pretending the protocol is simple in every detail.

**20. Why can adding a new protocol layer increase latency?**

Each layer may add processing, encapsulation, buffering, or a round trip. A security layer may perform a handshake; a proxy may add another connection; a gateway may terminate and re-establish TLS. The added function can be worth the latency, but the cost is real. A performance analysis should count the full path, not just the application's own processing.

**21. What is the difference between a packet and a frame?**

A packet is typically a network-layer unit, such as an IP packet, carrying logical addressing information. A frame is a data-link-layer unit, such as an Ethernet frame, carrying link-local addressing and error-detection information. A packet is usually encapsulated inside a frame for transmission over a particular link. The terms are layer-specific, not interchangeable.

**Follow-up:** Can a frame carry multiple packets?**

**Follow-up answer:** In principle, a link-layer protocol could multiplex multiple network-layer packets, and some tunneling or encapsulation schemes do. In common Ethernet/IP networking, one frame carries one IP packet (plus its own header and trailer). The exact relationship depends on the protocol.

**22. Why does a router decrement the TTL?**

The TTL field limits a packet's lifetime in the network. Each router decrements it; if it reaches zero, the packet is discarded and an ICMP error may be sent. This prevents packets from looping forever when routing tables contain inconsistencies. The TTL is not the same as a time-to-live cache value in application protocols, although the names are related.

**Follow-up:** Does TTL guarantee delivery within a certain time?**

**Follow-up answer:** No. It is a hop-count limit, not a deadline. A packet can traverse many routers quickly or be discarded after a small number of hops. The exact semantics depend on the protocol and configuration.

**23. Why can a switch flood a frame?**

If the switch does not know the destination MAC address, it may not know which port leads to that device. It can forward the frame out all ports except the incoming one, a behavior called flooding. The destination replies, and the switch learns its location. Flooding is a normal learning mechanism, but it can expose traffic to unintended ports, which is why network segmentation matters.

**Follow-up:** Does flooding mean the switch is broken?**

**Follow-up answer:** Not necessarily. Unknown unicast flooding is a normal behavior in Ethernet learning. Excessive flooding may indicate a loop, a misconfigured network, or a large broadcast domain; tools such as spanning-tree protocols address some of those cases.

**24. Why can a network interface have multiple IP addresses?**

A host may have multiple interfaces, each with its own address, or a single interface may carry multiple addresses for different networks or services. IPv6 uses multiple addresses for link-local, global, and temporary privacy purposes. Multiple addresses allow a host to participate in several networks without requiring separate physical hardware.

**Follow-up:** Does an IP address identify a process?**

**Follow-up answer:** No. An IP address identifies an interface at the network layer. A port, together with the IP address, identifies a transport-layer endpoint; the application process is then associated with that endpoint.

**25. Why is the physical layer still important in a software-centric world?**

Software depends on the physical medium: bandwidth, latency, error rates, and availability are all shaped by cables, radios, optics, and hardware. A protocol can be elegant, but a damaged cable, interference, or a saturated wireless channel can dominate performance. The physical layer is easy to ignore until it fails, which is exactly why it matters.
