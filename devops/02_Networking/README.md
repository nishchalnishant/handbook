---
module: "DevOps"
topic: "Networking for DevOps"
subtopic: "Module overview"
prerequisites: ["../01_Linux_and_Scripting/README.md"]
difficulty: "intermediate"
tags: [networking, tcp-ip, dns, tls, vpc, kubernetes-networking, load-balancers]
status: "unread"
---

# Networking for DevOps

Networks stay invisible until they break. When a pod cannot reach an upstream database, a health check flaps every 350 seconds, or staging succeeds while production hangs, the root cause almost always hides in packet paths: DNS search amplification, mismatched security groups vs stateless NACLs, or TCP/TLS state mismatches.

```mermaid
flowchart LR
    A["Client Pod"] -->|"1. DNS Lookup (CoreDNS)"| B["Service ClusterIP"]
    B -->|"2. kube-proxy iptables / eBPF"| C["DNAT to Healthy Pod IP"]
    C -->|"3. TCP + App HTTP"| D["Backend Pod"]
    EXT["External Client"] -->|"HTTPS / SNI"| E["Cloud Load Balancer (L4/L7)"]
    E -->|"TLS Terminated / Forwarded"| F["Ingress Controller"]
    F --> D
```

## 1. The Problem & Intuition

Kubernetes networking appears deceptively seamless — every Pod has a private IP and every Service exposes a tidy DNS hostname. Underneath sit layered abstractions (`iptables` / `eBPF`, `conntrack` tables, `ndots:5` search chains, cloud route tables, SNAT gateways). When packets drop silently, security rules drop them *without logging an error*, and wrong `ndots` configs multiply DNS query traffic `5x`. Tracing problems methodically top-to-bottom (`L7 -> L4 -> L3 -> L2`) turns mysterious timeouts into clear fixes.

## 2. First-Principles Mechanics

- **TCP vs. UDP & Idle Timeouts:** TCP provides ordered, retransmitted byte streams after a 3-way handshake (`1 RTT`), plus `1–2 RTT` for TLS. Cloud L4 load balancers (AWS NLB `350s`, Azure LB `4m`) drop idle NAT/conntrack entries silently — long-lived pooled DB/HTTP connections fail with `"connection reset by peer"` unless TCP keepalives or app pool TTLs sit safely below the LB idle window. UDP skips handshakes entirely, suited for single-packet DNS and QUIC/HTTP3.
- **DNS Resolution & Kubernetes `ndots:5`:** Kubelet writes `options ndots:5` plus search domains into every pod `/etc/resolv.conf`. Any hostname containing fewer than **5 dots** (like `api.stripe.com`, which has 2) walks every internal search suffix (`api.stripe.com.ns.svc.cluster.local`, `.svc.cluster.local`, `.cluster.local`) **before** trying root DNS — magnifying external lookups up to `6–8x` (A + AAAA queries per step)!
- **TLS Trust & SNI:** Modern multi-tenant reverse proxies rely on TLS **SNI (Server Name Indication)** inside the plaintext `ClientHello` to select the right certificate before encryption starts. Missing intermediate CA chains or mismatched SANs fail TLS handshakes before a single HTTP byte sends.
- **Cloud VPC Security Groups vs. NACLs:** Security Groups attach to ENIs and evaluate **statefully** (allow inbound port 443 and outbound return packets flow automatically; deny-only rules do not exist). NACLs attach at **subnet boundaries** and operate **statelessly** — requiring explicit allow rules for *both* inbound ports and outbound ephemeral ports (`1024–65535`).

| Layer | Protocol / Primitive | Key Failure Symptom | Primary Triage Tool |
|---|---|---|---|
| **L7 (Application)** | HTTP, TLS SNI, DNS | `502/504`, cert verify failed, `NXDOMAIN` | `curl -v --resolve`, `openssl s_client`, `dig` |
| **L4 (Transport)** | TCP SYN/RST, ports, Security Groups | Timeout (`DROP`) vs Instant `Connection refused` (`RST`) | `ss -tulpn`, `nc -zv`, VPC Flow Logs |
| **L3 (Network)** | CIDR subnets, Route Tables, CNI | Asymmetric return path, missing NAT/IGW route | `ip route`, `traceroute`, `tcpdump` |

## 3. Worked Numerical / Trace Example

Calculate **subnet sizing + Kubernetes DNS amplification math** before launching an EKS/AKS VPC:
1. **CIDR IP allocation (`VPC 10.0.0.0/16` = `65,536` IPs):**
   - Suppose 3 private AKS/EKS subnets use `/24` (`256` raw IPs; AWS reserves `5` per subnet $\to$ `251` usable).
   - With VPC-native CNI (`aws-vpc-cni` or `Azure CNI`), each pod consumes a real subnet IP. At `30` pods/node, **only `8` nodes** exhaust `240` IPs, leaving zero room for **rolling upgrade node surge (`+1` node = +30 IPs)** — causing upgrades to fail silently (`InsufficientFreeAddresses`). Switching app subnets to `/22` (`1,024 - 5 = 1,019` usable IPs per AZ $\times 3 = 3,057$ IPs) absorbs node bursts cleanly.
2. **DNS query amplification trace:** A microservice makes `2,000 req/s` to `payments.stripe.com` (`2` dots < `ndots:5`) with `IPv6` + `IPv4` lookups enabled (`A` + `AAAA`):
   - `4` search suffixes $\times 2$ record types = **`8` upstream CoreDNS queries per request** = **`16,000 QPS` hitting CoreDNS** instead of `2,000 QPS` cached root queries! Calling `payments.stripe.com.` (trailing dot FQDN) or lowering `ndots:2` drops CoreDNS load by **75%+**.

## 4. Minimal Configuration Pattern

Methodical pod/host network triage pipeline:

```bash
# 1. Verify DNS lookup & search-domain amplification
dig payments.stripe.com +search
kubectl exec -it debug-pod -- cat /etc/resolv.conf

# 2. Verify TCP reachability directly vs Service ClusterIP
kubectl get endpoints my-service -n prod
kubectl exec -it debug-pod -- nc -zv 10.96.42.10 8080

# 3. Isolate TLS/SNI vs DNS using explicit IP pinning
curl -sv --resolve api.company.com:443:203.0.113.10 https://api.company.com/healthz
openssl s_client -connect api.company.com:443 -servername api.company.com </dev/null

# 4. Capture dropped SYNs / RSTs at interface boundary
tcpdump -i eth0 -nn 'tcp[tcpflags] & (tcp-rst|tcp-syn) != 0 and port 8080'
```

Pod DNS tuning to eliminate external `ndots:5` amplification:

```yaml
spec:
  dnsConfig:
    options:
      - name: ndots
        value: "2"
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Silent timeout vs instant failure** | Call hangs `30s` (`ETIMEDOUT`) vs dies in `1ms` (`ECONNREFUSED`) | Timeout = silent firewall drop (SG/NACL/NetworkPolicy); Refused = host reachable, nothing listening on port | Separate firewall drop vs crashed app / wrong `targetPort` |
| **CoreDNS tail latency spikes** | Intermittent 5s `lookup failed` errors under load | Default `ndots:5` + `conntrack` SNAT races on UDP port 53 | Use trailing-dot FQDNs / `ndots:2`, NodeLocal DNSCache |
| **Idle connection reset (`ECONNRESET`)** | Pooled Postgres/HTTP requests die randomly after idle gap | Cloud NLB/NAT idle timeout (`350s`) drops stale NAT state | Enable TCP keepalives + keep app pool idle lifetime `< 240s` |
| **Stateless NACL breaks outbound calls** | TCP SYN leaves subnet, HTTPS response never arrives | NACL allows port `443` outbound but forgets ephemeral ports `1024-65535` inbound | Allow ephemeral return range inbound/outbound on subnet NACLs |
| **Asymmetric `externalTrafficPolicy` outage** | Node health checks or client IP fail behind cloud LB | `Cluster` SNAT hides source IP; `Local` drops traffic hitting nodes without local pods | Match LB health check path (`/healthz` on NodePort) when using `Local` |

*What breaks first in practice:* **Subnets sized too small (`/24`) for VPC-native pod IP allocation** or **stateless NACL ephemeral return rules** forgotten after tightening security policies.

## 6. Interview Angles

- **[Easy]** Differentiate `Connection Timed Out` from `Connection Refused` at the packet level, and give the first check for each.
  - *Answer:* `Connection Refused` means packets reached the target IP and the kernel sent back TCP `RST` because no process owns that port (check `targetPort`, `ss -tulpn`, or crashed app). `Connection Timed Out` means `SYN` packets received zero response (silent packet drop at Security Group, NACL, missing return route, or `NetworkPolicy`).
- **[Medium]** Trace what happens inside the cluster when Pod A calls `http://orders:8080`.
  - *Answer:* Pod A resolves `orders` via `/etc/resolv.conf` (`CoreDNS`), obtaining the stable Service `ClusterIP`. The packet exits via Pod A's `veth` to host netfilter/eBPF where `kube-proxy` (or Cilium) `DNAT`s the `ClusterIP:8080` destination IP to a healthy backend Pod IP from `EndpointSlice` and forwards across CNI routing; conntrack reverses the NAT on reply.
- **[Hard]** External API latency spikes intermittently to `5000 ms` inside EKS under peak load with healthy destination endpoints. Walk through three likely kernel/network causes.
  - *Answer:* (1) **UDP `conntrack` insert race (`5s` Linux DNS timeout)** when parallel `A`/`AAAA` lookups collide over the same `veth` interface — solved with **NodeLocal DNSCache** (`TCP` upstream + local caching) and `single-request-reopen`; (2) **`ndots:5` search fan-out** saturating CoreDNS CPU limits; (3) **`nf_conntrack` table exhaustion** (`dmesg | grep nf_conntrack: table full`) dropping new outbound connections silently under NAT load.
- **Cross-questions to expect:** How do Security Groups vs NACLs differ during ephemeral port replies? When does `externalTrafficPolicy: Local` improve latency vs skew load?
- **Trap:** Assuming `kube-proxy` acts like an L7 proxy handling request bytes — in default `iptables`/`IPVS` mode, `kube-proxy` only writes kernel NAT rules cleanly into netfilter while packets flow directly in kernel space.

## 7. Takeaways & Connections

- Always classify drops fast: **`RST` (`Refused`) = reached host, wrong/dead port; `Timeout` = silent firewall or missing route**.
- Budget cloud subnet CIDRs for **max pods per node plus rolling upgrade surge**, and tune DNS (`NodeLocal DNSCache`, `ndots:2`) before CoreDNS saturates.
- **Deepen:** [Core networking fundamentals](notes/core-fundamentals.md) · [Advanced networking](notes/advanced-networking.md) · [Cheatsheet](cheatsheet.md)
- **Next module:** [03 — Git and Version Control](../03_Git_and_Version_Control/README.md)
