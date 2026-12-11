# Chapter 3 — Addressing: IP, MAC, ARP, NAT, DHCP

Addresses exist at two levels: the network layer routes between networks, and the link layer delivers within one. Keeping those layers distinct explains most of the confusion around NAT, ARP, and subnetting.

## The mechanism

An **IPv4 address** is a 32-bit identifier written as four octets; an **IPv6 address** is 128 bits written in hexadecimal. A **subnet mask** or prefix length (`/24`) separates the network portion from the host portion. A host compares the destination address with its own mask: if the destination is on-link, it resolves the MAC address directly; otherwise it sends the packet to the **default gateway**.

**ARP** resolves an IPv4 address to a MAC address within a local network. The sender broadcasts a request; the owner replies; the mapping is cached. ARP is local by construction — a host never ARPs for a remote subnet, because the packet goes to the router instead. IPv6 replaces ARP with Neighbor Discovery over ICMPv6.

**NAT** rewrites addresses at a boundary, typically translating many private addresses to one public address. The device keeps a mapping table so return traffic can be routed back. NAT conserves addresses and hides internal topology, but it is not encryption and not a security boundary; it also complicates protocols that embed addresses in their payload.

**DHCP** assigns addresses and configuration with a lease: discover, offer, request, acknowledge. The client receives an address, mask, gateway, DNS servers, and a lease duration, and renews before expiry.

## Where it breaks

Duplicate addresses produce intermittent failures that look like flaky hardware. Overlapping subnets break routing when networks merge. NAT breaks peer-to-peer and inbound-initiated connections unless port forwarding or hole punching is used. And DHCP servers that are misconfigured — or rogue servers — can hand out attacker-controlled gateways, which is why DHCP snooping exists.

## Interview answer

"IP addressing is hierarchical: the network prefix identifies the path, the host portion identifies the interface. Routers forward between prefixes; hosts deliver within a prefix by resolving the destination MAC address with ARP. NAT rewrites addresses at a boundary and keeps state to reverse the translation, which is why it complicates inbound connections. DHCP automates configuration with leases, and IPv6 replaces ARP with neighbor discovery while offering a vastly larger address space. The practical consequence is that an address identifies an interface, not a process — ports and service identity live above it."

## Traps

- **"An IP address identifies a machine."** It identifies an interface; a host commonly has several.
- **"NAT is a firewall."** It filters unsolicited inbound traffic as a side effect, but it is not a policy engine.
- **"ARP works across routers."** It is confined to the local broadcast domain.

## Key terms

- **Prefix / subnet** — the network portion of an address and its mask.
- **Default gateway** — the router used for destinations outside the local subnet.
- **Mapping table** — NAT's per-flow state.
- **Lease** — the duration for which a DHCP assignment is valid.

## Questions

**1. How many usable addresses does a `/24` provide?** — 256 total; traditionally two are reserved for network and broadcast, leaving 254 usable hosts.

*Follow-up:* Does that hold for every subnet size? — For `/31` and `/32` the conventions differ; modern point-to-point links use `/31`.

**2. Why does a host send remote traffic to its gateway rather than ARPing for the remote address?** — ARP only resolves addresses on the local link; the gateway is the on-link router that forwards onward.

*Follow-up:* What if the gateway is missing? — Remote destinations become unreachable while local traffic continues.

**3. How does NAT know which internal host should receive a reply?** — It stores a mapping of translated address and port to the original; the reply is matched against that table.

*Follow-up:* What happens for inbound connections with no mapping? — They are dropped or rejected unless a static mapping exists.

**4. Why is DHCP a security concern?** — A rogue server can supply a malicious gateway or DNS server, redirecting traffic.

*Follow-up:* What mitigates it? — DHCP snooping, network access control, and monitoring.