# Chapter 3 — IP Addressing, MAC, ARP, NAT, and DHCP

## 3.1 IP addresses: logical identifiers for networks

An **IP address** is a logical address assigned to an interface so that packets can be routed across networks. It is not a permanent hardware identifier, and it is not the same as a port number. An IP address identifies a host or interface at the network layer; a port identifies a process or service on that host at the transport layer. A single device can have multiple IP addresses, and an IP address can change when the device moves to another network.

IPv4 addresses are 32-bit numbers, conventionally written as four decimal octets separated by dots:

```text
192.168.1.25
```

Each octet ranges from 0 to 255. The address is divided conceptually into a **network portion** and a **host portion**. The boundary is not fixed; it depends on the subnet mask or prefix length. This division is what allows routers to aggregate routes: a router can send traffic for an entire subnet toward one next hop rather than learning a route for every individual host.

IPv6 addresses are 128 bits, written in hexadecimal with colon-separated groups:

```text
2001:0db8:85a3:0000:0000:8a2e:0370:7334
```

Leading zeros in a group can be omitted, and one run of zero groups can be compressed with `::`. IPv6 provides a vastly larger address space, simplifies some header fields, and changes how addresses are configured and discovered. The address is still a network-layer identifier; the rest of this chapter's concepts — subnets, gateways, neighbor discovery — have IPv6 analogues.

### Why logical addresses change

A laptop moving from a home network to a coffee shop receives a different IP address. A cloud instance may be assigned a new private address when it is recreated. A mobile device may switch between Wi-Fi and cellular networks. The network layer is designed around reachability, not around a permanent identity. Persistent identity is usually handled at a higher layer: a DNS name, a username, a TLS certificate, or an application-level account.

## 3.2 Public, private, static, and dynamic addresses

A **public IP address** is globally routable on the internet. A server that clients reach directly usually has one. Public addresses are allocated by regional internet registries and internet service providers; they are a finite resource.

A **private IP address** is used inside a private network and is not routed on the public internet. IPv4 defines private ranges by RFC 1918:

- `10.0.0.0/8`
- `172.16.0.0/12`
- `192.168.0.0/16`

Many home and office networks use `192.168.x.x`. A private address is meaningful only within its local network; a packet with a private destination address should not be forwarded across the public internet. NAT, discussed later, allows many private addresses to share a public address.

A **static IP address** is configured manually and remains stable until changed. A **dynamic IP address** is assigned automatically, often by DHCP, and may change when a device reconnects or a lease expires. Static addressing is common for servers, network infrastructure, and services that other systems must reach reliably. Dynamic addressing is convenient for endpoints and reduces the risk of duplicate manual configuration.

Static does not necessarily mean public, and dynamic does not necessarily mean private. A server can have a static private address inside a cloud virtual network; a home device can have a dynamic public address from an ISP. The dimensions are independent.

## 3.3 Subnet masks and CIDR

A **subnet mask** tells a host which part of an IPv4 address identifies its local network and which part identifies a host on that network. For example, `255.255.255.0` corresponds to a `/24` prefix: the first 24 bits are the network portion, and the last 8 bits are the host portion. In a `/24`, there are 256 addresses; two are reserved for the network and broadcast addresses in traditional IPv4 subnetting, leaving 254 usable host addresses.

**CIDR (Classless Inter-Domain Routing)** notation expresses the prefix length directly: `192.168.1.0/24`. The `/24` means the network prefix is 24 bits. CIDR replaced the older class-based scheme (Class A, B, C) and allows networks of arbitrary size. A `/30` provides four addresses, often enough for a point-to-point link; a `/16` provides a large address block.

A host determines whether a destination is on-link by comparing the destination address with its own address and subnet mask. If the destination is in the same subnet, the host sends the packet directly to that destination at the data-link layer. If the destination is outside the subnet, the host sends the packet to its **default gateway**, a router on the local network that will forward it onward.

### A small subnet example

Suppose a host has address `192.168.1.10` with mask `255.255.255.0` (`/24`). The local network is `192.168.1.0/24`. A destination of `192.168.1.25` is on-link; the host needs that destination's MAC address and sends the frame directly. A destination of `192.168.2.25` is outside the local subnet; the host sends the packet to its default gateway, which routes it toward the `192.168.2.0/24` network. The host does not need to know the gateway's full path to the destination; it only needs to know the next hop.

Subnetting is not just arithmetic. It affects routing, broadcast domains, security boundaries, and how addresses are allocated. A subnet that is too small can be exhausted; a subnet that is too large wastes address space and increases broadcast traffic. In IPv6, the prefix length is typically much longer, and the concept of a broadcast address is replaced by multicast and neighbor discovery.

## 3.4 MAC addresses: link-local identifiers

A **MAC address** is a link-layer identifier used by Ethernet and Wi-Fi. It is typically 48 bits and written as six hexadecimal octets, such as `00:1a:2b:3c:4d:5e`. The first portion often identifies the manufacturer; the second identifies the interface. MAC addresses are intended to be unique within a local network segment, but they are not globally routable and they do not provide end-to-end identity.

When a host sends a frame to another host on the same local network, it needs the destination's MAC address. The IP address remains the logical destination, but the frame must be addressed to a link-layer address that the local network can deliver. MAC addresses are used on the local link; routers strip and rebuild frames as packets cross networks. A MAC address can change when a device moves to a different network interface or when a virtual machine is migrated.

MAC addresses are sometimes treated as permanent, but modern systems can assign locally administered addresses, virtual machines can use synthetic addresses, and privacy features can randomize Wi-Fi MAC addresses. The address is an interface identifier, not a security credential.

## 3.5 ARP: mapping IP addresses to MAC addresses

**ARP (Address Resolution Protocol)** solves a local delivery problem: a host knows the destination IP address but needs the destination MAC address to build a frame. On an IPv4 Ethernet network, the host broadcasts an ARP request: "Who has IP address 192.168.1.25? Tell 192.168.1.10." The host that owns that IP replies with its MAC address. The sender caches the mapping in an ARP table for a period of time.

```text
Host A (192.168.1.10)                Host B (192.168.1.25)
       | ARP request: who has .25?         |
       |------------------------------->|
       |                                   |
       | ARP reply: .25 is at 00:1a:...    |
       |<-------------------------------|
       |                                   |
       | Ethernet frame to 00:1a:...       |
       |------------------------------->|
```

ARP is local to the broadcast domain. A host does not use ARP to resolve an address on a remote subnet; it uses ARP to resolve its default gateway's MAC address and sends the packet to the gateway. The gateway then handles the next hop.

ARP has no authentication in the basic protocol. An attacker on the same local network can send forged ARP replies, claiming that an IP address belongs to the attacker's MAC address. This is **ARP spoofing** or **ARP poisoning**, and it can enable man-in-the-middle attacks. Defenses include network segmentation, dynamic ARP inspection, and encrypted protocols, but ARP itself is not a security boundary.

IPv6 does not use ARP in the same way. It uses **Neighbor Discovery Protocol (NDP)** over ICMPv6, with neighbor solicitations and advertisements. The conceptual problem is similar — mapping a network-layer address to a link-layer address — but the protocol and message types differ.

## 3.6 Default gateways and routing

A **default gateway** is the router a host uses for destinations outside its local subnet. The host sends the packet to the gateway's link-layer address; the gateway examines the IP destination and forwards the packet toward its destination. The host's routing table may contain more specific routes, but the default route is the catch-all.

Routing is the process of moving packets from a source network to a destination network. Within a LAN, delivery is often direct. Across the internet, a packet may traverse many routers. Each router makes a forwarding decision based on its routing table, which is populated by routing protocols and configured routes. The router does not need to know the full path in advance; it needs to know the next hop for the destination prefix.

A common interview question is "Can a host on one subnet communicate with a host on another without a router?" The precise answer is usually no, unless there is a bridge, a layer-2 extension, or some other mechanism that connects the networks. IP routing requires a device that can forward between networks. A switch alone, within one broadcast domain, does not route IP packets between subnets.

## 3.7 NAT and port forwarding

**NAT (Network Address Translation)** allows devices with private IP addresses to communicate with devices on the public internet by translating addresses, and often ports, at a gateway. A home router typically assigns private addresses to devices and uses NAT to map their outbound connections to its single public address. When an internal device sends a packet to an external server, the router rewrites the source address (and usually the source port) to its public address. Return traffic is translated back to the correct internal device based on the connection state.

NAT is often described as "hiding" devices, but its primary purpose is address conservation and topology hiding. It also creates a stateful firewall-like behavior: unsolicited inbound connections do not automatically reach internal devices unless port forwarding is configured. NAT is not a security protocol, and it does not encrypt traffic. It is a translation mechanism with security side effects.

**Port forwarding** configures the NAT device to map an external port to an internal host and port. For example, a home server might be reachable at `public-ip:8080` and forwarded to `192.168.1.20:8080`. Port forwarding can be convenient, but it also exposes internal services; authentication and patching remain necessary.

NAT has practical limitations. Some protocols embed IP addresses or port numbers in their payloads, which can break when the addresses are translated unless the application is NAT-aware. Peer-to-peer applications may struggle unless they use techniques such as hole punching. End-to-end connectivity is weakened because two endpoints may not have a direct address relationship. These are architectural consequences, not merely implementation details.

## 3.8 DHCP: dynamic address configuration

**DHCP (Dynamic Host Configuration Protocol)** automates address assignment and related network settings. A device with no address broadcasts a DHCP discover message. A DHCP server responds with an offer containing an IP address, subnet mask, default gateway, DNS servers, and a lease duration. The client requests the offer, the server acknowledges, and the client can use the configuration until the lease expires.

The common sequence is **DORA**: Discover, Offer, Request, Acknowledge. DHCP typically uses UDP ports 67 and 68. A DHCP relay agent can forward messages between subnets where broadcasts do not travel. Leases allow a server to reclaim addresses from devices that leave, and renewal lets a client extend its lease before it expires.

DHCP is not the same as DNS. DHCP assigns an IP address and related settings; DNS maps names to addresses. A device can receive a dynamic IP address from DHCP and still have a stable DNS name, or a static IP address and no DHCP configuration. DHCP also does not by itself provide a secure identity; a rogue DHCP server can hand out malicious gateway or DNS settings, which is why DHCP snooping and network access controls matter in hostile environments.

## 3.9 Switches, routers, and the boundary between them

A **switch** forwards Ethernet frames within a local network based on MAC addresses. It learns which MAC addresses appear on which ports and forwards frames only where needed. A switch does not normally route between IP subnets; it keeps traffic within the same broadcast domain.

A **router** forwards IP packets between networks. It examines the destination IP address, consults its routing table, and sends the packet to the next hop. A router also separates broadcast domains and enforces network-layer boundaries.

A home "router" is usually a combination: a router, a switch, a wireless access point, a DHCP server, and a NAT device. The product category can hide the distinct functions. In an interview, it is useful to separate them: "The routing function chooses the next hop; the switching function forwards frames within the LAN; the NAT function translates private addresses to the public address."

## 3.9 How to explain addressing in an interview

A concise answer might be:

> "An IP address is a logical network-layer identifier; a MAC address is a link-layer identifier used on the local segment. A host uses ARP to map a known local IP to a MAC address. If the destination is outside the local subnet, the host sends the packet to its default gateway, which routes it onward. NAT translates private addresses to a public address at a boundary, and DHCP assigns addresses and related configuration dynamically. These are separate mechanisms: addressing, neighbor discovery, routing, translation, and configuration."

If the interviewer asks why a server can have one IP address and many connections, distinguish the IP address from the TCP port. The IP address identifies the host; the port identifies the connection or process. NAT often rewrites both, which is why port translation is sometimes called NAPT (Network Address Port Translation).

## 3.10 Common misconceptions

**"A MAC address is the same as an IP address."** They operate at different layers and serve different purposes. A MAC address is a local link-layer identifier; an IP address is a logical network-layer identifier that can be routed.

**"Private IP addresses are a security mechanism."** Private addressing limits direct reachability from the public internet, but it is not authentication or encryption. A private network can still be attacked by an insider or a compromised device.

**"NAT makes the internet secure."** NAT provides some incidental protection because unsolicited inbound connections are not automatically forwarded, but it is not a firewall replacement. Services exposed through port forwarding still need secure authentication and patching.

**"DHCP and DNS are the same."** DHCP configures an interface with an address and related settings; DNS resolves names. A DHCP server often tells the client which DNS servers to use, but the protocols and solve different problems.

**"A static IP address never changes."** A statically configured address remains until someone changes it, but it can still be reassigned administratively or conflict with another device. Static addressing is a configuration choice, not a guarantee of permanence.

## 3.11 Key takeaways

- IP addresses are logical, routable identifiers; MAC addresses are link-local identifiers used within a local network.
- Subnet masks and CIDR notation define which destinations are on-link and which are reached through a gateway.
- ARP resolves a local IPv4 address to a MAC address; IPv6 uses Neighbor Discovery instead.
- NAT translates private addresses to a public address and creates stateful connection mappings.
- DHCP automates address and network configuration through leases.
- Switches forward frames within a LAN; routers forward packets between networks.

## Chapter 3 question bank

### Basic

**1. What is an IP address?**

An IP address is a logical network-layer identifier assigned to an interface so that packets can be routed. IPv4 addresses are 32-bit values written as four decimal octets; IPv6 addresses are 128-bit values written in hexadecimal. An IP address identifies a network interface, not a process; a port identifies a transport-layer endpoint.

**Follow-up:** Can a device have more than one IP address?**

**Follow-up answer:** Yes. A device may have multiple interfaces, each with its own address, or a single interface may carry multiple addresses for different networks or purposes. IPv6 commonly uses several addresses on one interface.

**2. What is the difference between IPv4 and IPv6?**

IPv4 uses 32-bit addresses, typically written in dotted decimal, and relies on technologies such as NAT to conserve address space. IPv6 uses 128-bit addresses, written in hexadecimal, providing a vastly larger address space. IPv6 also changes some mechanisms: it has no broadcast in the same way, uses Neighbor Discovery rather than ARP, and commonly uses prefix delegation and stateless address autoconfiguration.

**Follow-up:** Does IPv6 eliminate the need for NAT?**

**Follow-up answer:** It reduces the address-shortage reason for NAT, but NAT can still be used for other purposes such as topology hiding or policy. IPv6 does not automatically make all addresses globally reachable; firewalls and routing policies still apply.

**3. What is a private IP address?**

A private IPv4 address comes from a range reserved for internal networks and is not routed on the public internet. The standard ranges are `10.0.0.0/8`, `172.16.0.0/12`, and `192.168.0.0/16`. Private addresses are meaningful within their local network; reaching the public internet usually requires a gateway that performs NAT.

**Follow-up:** Are private addresses a security mechanism?**

**Follow-up answer:** They limit direct public reachability, but they are not authentication or encryption. A private network can still be attacked by an insider or a compromised device. Security requires firewalls, access control, and secure application design.

**4. What is a static IP address?**

A static IP address is configured manually and remains stable until an administrator changes it. It is common for servers, network infrastructure, and services that other systems must reach reliably. Static addressing does not necessarily mean the address is public; a server can have a static private address inside a cloud network.

**Follow-up:** What is the alternative?**

**Follow-up answer:** A dynamic address is assigned automatically, usually by DHCP, and may change when a device reconnects or a lease expires. Dynamic addressing is convenient for endpoints and reduces the risk of duplicate manual configuration.

**5. What is a subnet mask?**

A subnet mask tells a host which portion of an IPv4 address identifies the local network and which portion identifies a host on that network. For example, `255.255.255.0` corresponds to a `/24` prefix. The host compares the destination address with its own address and mask to decide whether the destination is on-link or must be sent to a gateway.

**Follow-up:** What is a subnet?**

**Follow-up answer:** A subnet is a logical IP network with a common prefix. Devices in the same subnet can usually deliver frames directly to one another; traffic to other subnets goes through a router. Subnetting affects routing, broadcast domains, and security boundaries.

**6. What is CIDR notation?**

CIDR notation expresses the network prefix length with a slash, such as `192.168.1.0/24`. The number after the slash is the number of leading bits that identify the network. CIDR replaced the older class-based addressing scheme and allows networks of arbitrary size. It is used for routing and address allocation.

**Follow-up:** How many usable addresses are in a `/24`?**

**Follow-up answer:** A `/24` has 256 total IPv4 addresses. In traditional subnetting, two are reserved for the network and broadcast addresses, leaving 254 usable host addresses. The exact reservation rules can vary with point-to-point or special-purpose configurations.

**7. What is a MAC address?**

A MAC address is a link-layer identifier used by Ethernet and Wi-Fi. It is typically 48 bits and written as six hexadecimal octets. It is used within a local network segment to deliver frames; it is not a globally routable address and does not provide end-to-end identity.

**Follow-up:** Is a MAC address permanent?**

**Follow-up answer:** Not necessarily. It is often burned into a network interface card, but operating systems can assign locally administered addresses, virtual machines can use synthetic addresses, and privacy features can randomize Wi-Fi MAC addresses. The address is an interface identifier, not a security credential.

**8. What is ARP?**

ARP, the Address Resolution Protocol, maps a known IPv4 address on a local network to the corresponding MAC address. A host broadcasts an ARP request, the owner of the address replies with its MAC address, and the sender caches the mapping. ARP is local to the broadcast domain; it is not used to resolve addresses on a remote subnet.

**Follow-up:** Why can ARP be abused?**

**Follow-up answer:** Basic ARP has no authentication. An attacker on the same local network can send forged replies claiming that an IP address belongs to the attacker's MAC address, redirecting traffic. Defenses include network segmentation, dynamic ARP inspection, and higher-layer encryption.

**9. What is a default gateway?**

A default gateway is the router a host uses for destinations outside its local subnet. The host sends the packet to the gateway's link-layer address; the gateway forwards it toward its destination. A routing table may contain more specific routes, but the default route is the catch-all for addresses that do not match a more specific prefix.

**Follow-up:** Does the host need to know the full path to the destination?**

**Follow-up answer:** No. The host only needs the next hop. Routers along the path make their own forwarding decisions. This hop-by-hop design is what allows the internet to scale.

**10. What is NAT?**

NAT, Network Address Translation, rewrites IP addresses — and often port numbers — at a network boundary. A home router commonly translates many private addresses to one public address. Return traffic is mapped back using the connection state. NAT conserves public addresses and hides internal topology, but it is not encryption or a complete security boundary.

**Follow-up:** What is port forwarding?**

**Follow-up answer:** Port forwarding configures the NAT device to map an external port to an internal host and port, allowing inbound connections to reach a specific service. It is convenient but exposes that service; authentication and patching remain necessary.

### Intermediate

**11. How does DHCP work?**

DHCP assigns an IP address and related configuration through a lease. A client broadcasts a Discover message; a server responds with an Offer; the client requests the offered configuration; the server acknowledges. The client receives an address, subnet mask, gateway, DNS servers, and a lease duration. DHCP typically uses UDP ports 67 and 68, and a relay agent can forward messages between subnets.

**Follow-up:** What happens when a DHCP lease expires?**

**Follow-up answer:** The client should stop using the address or attempt to renew it. Renewal usually occurs before expiry; if the lease expires without renewal, the address may be reclaimed and assigned to another device. A well-behaved client avoids using an expired address.

**12. How does NAT affect inbound connections?**

NAT normally allows outbound connections to create mappings that return traffic can follow. Unsolicited inbound connections do not automatically have a mapping, so they are usually dropped or rejected. Port forwarding creates an explicit mapping for a specific external port to an internal host and service. NAT therefore provides a degree of inbound filtering, but it is not a substitute for a firewall.

**Follow-up:** Why can NAT break some applications?**

**Follow-up answer:** Some protocols embed IP addresses or port numbers in their payloads, so a NAT device must rewrite those fields or the application cannot establish a connection. Peer-to-peer applications may also struggle because they cannot accept unsolicited inbound connections. NAT-aware protocols and techniques such as hole punching help.

**13. How does IPv6 Neighbor Discovery differ from ARP?**

IPv6 uses Neighbor Discovery, which runs over ICMPv6, to resolve a neighbor's link-layer address and to detect duplicate addresses, discover routers, and manage reachability. ARP uses broadcast requests and replies on IPv4. The conceptual problem is similar — mapping a network-layer address to a link-layer address — but the protocol, message types, and multicast behavior differ.

**Follow-up:** Does IPv6 still need link-layer addresses?**

**Follow-up answer:** Yes. IPv6 packets are still delivered over link-layer technologies such as Ethernet or Wi-Fi, which use MAC addresses. Neighbor Discovery is the mechanism that maps an IPv6 address to the link-layer address.

**14. Why can a host's IP address change without breaking a TCP connection?**

A TCP connection is identified by the four-tuple of source IP, source port, destination IP, and destination port. If the address changes mid-connection, the connection generally breaks because the tuple no longer matches; a new connection is needed. Some mobility protocols can preserve connections by updating mappings, but ordinary TCP does not automatically survive an address change.

**Follow-up:** Does that mean a laptop moving between Wi-Fi networks loses its downloads?**

**Follow-up answer:** Typically yes, unless the application or network uses mobility mechanisms. The new network may assign a different address, and the existing TCP connection is no longer reachable. Applications often reconnect or resume at a higher level.

**15. Why can a subnet be too large?**

A very large subnet can increase broadcast and discovery traffic, make address management harder, and weaken security boundaries. It may also be inefficient if the address space is fragmented or reserved for future growth. The right size depends on the number of hosts, traffic patterns, and operational needs.

**Follow-up:** Why can a subnet be too small?**

**Follow-up answer:** It can exhaust available addresses, forcing devices onto other subnets or requiring frequent reconfiguration. Point-to-point links can use very small prefixes, but general-purpose networks need headroom for growth and DHCP.

### Advanced

**16. How would you diagnose an intermittent connectivity problem on a local network?**

Check link-layer errors, switch port statistics, duplex mismatches, and wireless signal quality. ARP table changes, duplicate IP addresses, and DHCP lease conflicts can also cause intermittent failures. A packet capture can show whether frames are being dropped or corrupted. The goal is to distinguish a physical/link problem from an addressing or routing problem.

**Follow-up:** Why can a duplex mismatch cause intermittent failures?**

**Follow-up answer:** If one side uses full duplex and the other half duplex, collisions and late collisions can occur on one direction, causing retransmissions, dropped packets, and reduced throughput. The symptoms may be intermittent and load-dependent.

**17. How would you design a network for a new office with public and private services?**

Segment the network into zones: guest Wi-Fi, employee devices, application servers, and databases. Use VLANs or separate subnets with firewall rules between them. Give guests internet access without access to the internal application tier. Place public services behind a load balancer or reverse proxy, and keep database access restricted to the application tier. Use DHCP for endpoints and static or reserved addresses for infrastructure.

**Follow-up:** Why not put everything on one flat network?**

**Follow-up answer:** A flat network simplifies connectivity but weakens isolation. A compromised guest device could reach internal services, and a broadcast storm could affect everyone. Segmentation limits lateral movement and makes traffic patterns easier to monitor.

**18. How can NAT coexist with end-to-end security?**

NAT translates addresses, but security can be preserved at higher layers. TLS protects the application payload between the client and the server, even if the NAT device rewrites IP headers. Authentication and authorization are enforced by the application. NAT is not part of the security boundary; it is a translation mechanism. The design must ensure that translation does not bypass authentication or expose unintended services.

**Follow-up:** Does NAT break TLS?**

**Follow-up answer:** Ordinary NAT usually does not break TLS because TLS operates above the transport connection and the client validates the server's certificate by hostname. NAT can break protocols that embed IP addresses or rely on inbound connections, but TLS itself is generally compatible.

**19. Why can a DHCP server become a security risk?**

A rogue DHCP server can hand out malicious gateway or DNS settings, redirecting users to attacker-controlled services. A legitimate DHCP server can also leak information about clients if it logs addresses without protection. Defenses include DHCP snooping, network access control, monitoring for rogue servers, and using encrypted DNS where appropriate.

**Follow-up:** Does DHCP authenticate clients?**

**Follow-up answer:** Standard DHCP does not provide a strong client authentication mechanism. It relies on network access controls and the trustworthiness of the local network. A client should not treat DHCP-provided configuration as a security guarantee.

**20. How would you explain the difference between a private address and a loopback address?**

A private address identifies an interface on an internal network and may be routable within that network. A loopback address, such as `127.0.0.1` in IPv4 or `::1` in IPv6, refers to the local host itself. Traffic to a loopback address does not leave the machine; it is handled by the local network stack.

**Follow-up:** Why is loopback useful for local services?**

**Follow-up answer:** It allows a service to bind to a local address without exposing it to the network. Testing, local development, and inter-process communication can use it. It is not a substitute for a real network address when other machines need connectivity.

**21. Why can two devices have the same private IP address without conflict?**

They can be on different private networks, where the address is only meaningful locally. If those networks are connected without a routing boundary, duplicate addresses can cause conflicts. NAT also allows many networks to reuse the same private ranges because each network's addresses are translated at its own boundary.

**Follow-up:** Does duplicate address detection exist in IPv4?**

**Follow-up answer:** IPv4 has no universal duplicate-address detection equivalent to IPv6's Neighbor Discovery. DHCP servers and network administrators must avoid assigning the same address twice, and ARP conflicts can reveal duplicates. IPv6 includes address autoconfiguration and duplicate address detection mechanisms.

**22. Why does a NAT device need a mapping table?**

When a private host sends a packet to a public server, the NAT device rewrites the source address and port. Return traffic arrives with the public address and port, so the device must remember which internal host and port that mapping belongs to. The mapping table is the state that makes translation reversible. Without it, the return packet cannot be delivered to the correct internal endpoint.

**Follow-up:** How long do NAT mappings last?**

**Follow-up answer:** The duration depends on the protocol, the application, and the NAT implementation. TCP mappings often persist until the connection closes or times out; UDP mappings may expire after a shorter idle period. Applications that need long-lived inbound reachability must account for these timeouts.

**23. Why can a load balancer or firewall see only the public address of a client behind NAT?**

The NAT device rewrites the source address before the packet reaches the public internet. The destination server sees the NAT device's public address, not the original private address. To preserve client information, the application may use headers such as `X-Forwarded-For`, but those headers can be spoofed unless a trusted proxy adds them. NAT therefore complicates logging, rate limiting, and access control.

**Follow-up:** How can an application identify a client behind NAT?**

**Follow-up answer:** It can use authenticated identifiers, cookies, API keys, or trusted proxy headers. IP-based identification is inherently limited when many clients share an address. Rate limiting by IP may also need to account for shared-address fairness.

**24. Why can a link-layer address change while a connection remains active?**

A connection's identity is primarily the transport-layer four-tuple, not the MAC address. If a device moves to a different network, its IP address usually changes too, which breaks the connection. Within a single link, the MAC address could change — for example, through virtualization or a network interface replacement — but the connection may survive if the IP/port tuple remains valid. In ordinary Ethernet, MAC addresses are not part of the end-to-end connection identity.

**Follow-up:** Does that mean MAC addresses are irrelevant to TCP?**

**Follow-up answer:** They are relevant to local frame delivery, but TCP does not use them as part of the connection's end-to-end identity. Routers strip and rebuild link-layer frames; the transport connection is tracked by IP addresses and ports.

**25. What is the difference between a network address and a service address?**

A network address identifies an interface or host at the network layer. A service address, such as a DNS name plus port, identifies an application endpoint. A single host can run many services, and one service can be spread across many hosts. Confusing the two can lead to assumptions about identity, load balancing, and failover that do not hold.
