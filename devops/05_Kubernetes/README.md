---
module: "DevOps"
topic: "Kubernetes Orchestration"
subtopic: "Module overview"
prerequisites: ["../04_Docker/README.md"]
difficulty: "intermediate"
tags: [kubernetes, pods, deployments, services, networking, rbac, hpa, scheduling]
status: "unread"
---

# Kubernetes Orchestration

Kubernetes is a declarative reconciliation engine. Its control plane watches the actual state of nodes, pods, and endpoints and continuously runs level-triggered control loops (`observe -> diff -> act`) until reality converges toward the desired state stored in `etcd`. Understanding that eventual-consistency model explains why `kubectl apply` returns instantaneously and why every outage boils down to asking: *which controller loop is blocked and why?*

```mermaid
flowchart TD
    A["kubectl apply YAML"] -->|"REST + Auth/RBAC"| B["kube-apiserver"]
    B -->|"persist desired state"| C["etcd (Raft Quorum)"]
    B -->|"watch events"| D["kube-scheduler (Filter + Score)"]
    D -->|"bind nodeName"| B
    B -->|"watch assigned pods"| E["kubelet (Node Agent)"]
    E -->|"CRI gRPC"| F["containerd / Runtime"]
    E -->|"update Pod status"| B
    B -->|"watch ReplicaSets"| G["kube-controller-manager"]
    G -->|"reconcile desired replicas"| B
```

## 1. The Problem & Intuition

Single containers lack automatic recovery, bin-packing across failure domains, stable service routing across ephemeral IPs, and zero-downtime upgrades. Yet blindly running YAML manifests without understanding Kubernetes scheduling contracts causes three daily production outages: pods stall in `Pending` because requests overestimate capacity, pods pass health checks only to crash under live traffic because readiness and liveness probes share bad timeouts, or an `OOMKill` cascades node-wide eviction across unrelated workloads due to misconfigured QoS classes.

## 2. First-Principles Mechanics

- **Control Plane vs. Data Plane:** `kube-apiserver` is the single gatekeeper talking to `etcd`. Neither `kube-scheduler` (binding unscheduled pods via **filtering** capacity/taints/affinity and **scoring** spread/locality) nor `kube-controller-manager` touches nodes directly; every state change routes asynchronously through the API server, while node-local `kubelet` and `kube-proxy` execute pods and service DNAT rules.
- **QoS Classes & Eviction Order:** Kubernetes assigns Quality of Service strictly from container resource requests and limits:
  - **Guaranteed:** Every container sets equal `requests == limits` for both CPU and memory (evicted **last** under node memory pressure).
  - **Burstable:** Requests set lower than limits (or only one set).
  - **BestEffort:** Zero requests or limits set (**killed first** on node OOM).
- **Readiness vs. Liveness vs. Startup Probes:** **Startup** holds off other checks during slow initialization; **Readiness** gates Service `EndpointSlice` membership (failing removes pod IP from load balancing *without* restarting it); **Liveness** kills and restarts a wedged process — restarting the pod if it simply fails slowly creates cascading retry storms!
- **RBAC Least Privilege:** Every pod mounts its ServiceAccount token cleanly (disable `automountServiceAccountToken` when unneeded) bound via namespaced `Role`/`RoleBinding` or cluster-wide `ClusterRole`/`ClusterRoleBinding`.

| Failure State | Exact Meaning | First Two Checks | Typical Root Cause |
|---|---|---|---|
| **`Pending`** | Scheduler cannot place pod on any node | `kubectl describe pod`, `kubectl get events` | Insufficient `requests`, unmatched `taint`/affinity, unbound PVC zone |
| **`CrashLoopBackOff`** | Container starts and crashes repeatedly (`backoff` timer) | `kubectl logs <pod> --previous`, `describe pod` | Exit `1` bad config/secret, Exit `137` container cgroup OOMKill, over-aggressive liveness probe |
| **`ImagePullBackOff`** | Kubelet cannot download container image | `kubectl describe pod` Events section | Wrong tag/digest, missing `imagePullSecrets`, expired ECR/ACR token, egress firewall |
| **`Terminating` stuck** | Delete requested, grace period hung or finalizer unresolved | `kubectl get pod -o yaml \| grep finalizer` | Hung preStop hook or stuck CSI/namespace finalizer |

## 3. Worked Numerical / Trace Example

Calculate **HPA v2 horizontal scaling** + **pod IP / capacity packing** on a node pool:
Suppose a deployment starts at `currentReplicas = 4` pods (`cpu request = 500m`, `memory = 512Mi`), targeting `targetCPUUtilization = 60%` (`tolerance = 10%`), and live CPU average across pods spikes to `105%` (`525m` actual vs `500m` request):
1. Apply the official Kubernetes HPA formula:
   $$\text{desiredReplicas} = \left\lceil \text{currentReplicas} \times \frac{\text{currentMetricValue}}{\text{desiredMetricValue}} \right\rceil = \left\lceil 4 \times \frac{105}{60} \right\rceil = \lceil 7.0 \rceil = \mathbf{7}\text{ pods}$$
2. Check **Node Capacity Scheduling:** Each `4 vCPU / 16 GiB` worker allocates ~`3.8 vCPU / 14.5 GiB` usable (`allocatable`). `7` pods $\times 500\text{m CPU} = 3,500\text{m CPU}$ and `3,584 MiB` RAM — requiring either 1 nearly full node or, under `podAntiAffinity` / `topologySpreadConstraints`, **2–3 nodes across AZs** (note how `scheduler` packs strictly by **requests**, ignoring lower runtime limits!).

## 4. Minimal Configuration Pattern

Production Deployment with `Guaranteed`/`Burstable` resource bounds, non-overlapping probes, `maxUnavailable: 0` rolling updates, and zone spread:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-server
  namespace: production
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 0
      maxSurge: 1
  selector:
    matchLabels:
      app: api-server
  template:
    metadata:
      labels:
        app: api-server
    spec:
      topologySpreadConstraints:
        - maxSkew: 1
          topologyKey: topology.kubernetes.io/zone
          whenUnsatisfiable: DoNotSchedule
          labelSelector:
            matchLabels:
              app: api-server
      containers:
        - name: api
          image: registry.company.com/api@sha256:4f2c9e1a0b3d7e8a9c0f1b2d3e4a5b6c7d8e9f0a1b2c3d4e5f6a7b8c9d0e1f2a
          resources:
            requests:
              cpu: "250m"
              memory: "256Mi"
            limits:
              memory: "256Mi"   # Avoid tight CPU limits unless noisy-neighbor isolation is needed
          readinessProbe:
            httpGet: { path: /readyz, port: 8080 }
            periodSeconds: 5
          livenessProbe:
            httpGet: { path: /healthz, port: 8080 }
            initialDelaySeconds: 20
            failureThreshold: 3
```

Core debugging commands:

```bash
kubectl get events -n production --sort-by=.lastTimestamp | tail -n 20
kubectl describe pod <pod> -n production
kubectl logs <pod> -n production --previous --tail=100
kubectl rollout status deployment/api-server -n production --timeout=120s
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Cascading liveness restart storm** | Healthy overload escalates into cluster-wide `CrashLoopBackOff` | Liveness probe checks downstream DB or shares short timeout under CPU load | Keep liveness strictly local/in-memory; probe dependencies only on `readinessProbe` |
| **Graceful drain drops 502s** | Rolling updates return brief `502` bursts during shutdown | Pod terminates immediately on `SIGTERM` before `kube-proxy` removes IP from Endpoints | Add `lifecycle: { preStop: { exec: { command: ["sleep", "5"] } } }` |
| **OOMKill on noisy-neighbor node** | Critical latency service killed unexpectedly | Pod omitted limits (`BestEffort`) or `requests == limits` unset on stateful node | Assign `Guaranteed` QoS (`requests == limits`) to stateful/critical workloads |
| **NetworkPolicy unexpected full drop** | Pod loses all DNS/egress immediately after applying allow rule | First selecting `NetworkPolicy` flips default from allow-all to default-deny | Include explicit UDP/TCP port `53` CoreDNS egress rule when restricting egress |
| **`etcd` lost without quorum** | `kubectl` stalls `timeout`; existing pods stay alive briefly | Odd-member `etcd` cluster lost $\lfloor N/2 \rfloor + 1$ majority nodes | Maintain `3` or `5` `etcd` members across AZs + automated tested S3 snapshot restores |

*What breaks first in practice:* **Liveness probes checking external databases** — when the DB slows down for 10 seconds, Kubernetes simultaneously kills and restarts every healthy web pod, hammering cold connections on boot and turning a minor DB hiccup into a full outage.

## 6. Interview Angles

- **[Easy]** Compare `readinessProbe`, `livenessProbe`, and `startupProbe`, and explain what happens when each fails.
  - *Answer:* **Startup** disables readiness/liveness until slow boot completes (restarts pod if `failureThreshold * periodSeconds` expires). **Readiness** controls Service load-balancer membership (`Endpoints`) — failure pulls traffic silently without restarting. **Liveness** triggers container restart by `kubelet` to break deadlocks — never bind it to external dependencies.
- **[Medium]** Trace what happens during the 3-second race condition of a rolling pod termination, and why `preStop: sleep 5` fixes intermittent `502`s.
  - *Answer:* Deleting a pod fires two asynchronous paths simultaneously: `kubelet` sends `SIGTERM` to the container *and* `EndpointSlice` updates propagate across `kube-proxy`/Ingress controllers on all nodes. If the app shuts down its listener in `50 ms` while `iptables` / ALB target deregistation takes `1–2s`, in-flight requests land on a closed socket (`502`). Sleeping 5s inside `preStop` keeps the listener draining while endpoints propagate out cleanly.
- **[Hard]** You upgrade a critical database-backed StatefulSet, `etcd` temporarily loses quorum during an unrelated control-plane upgrade, and simultaneously an HPA wants to scale stateless API pods. Describe what still works, what stalls, and your recovery priorities.
  - *Answer:* With `etcd` quorum lost, existing healthy worker pods and `kube-proxy` iptables rules **continue serving existing data-plane traffic**, because node data planes act on cached local state. However, API server writes hang completely: HPA cannot add replicas, scheduler cannot bind new pods, endpoints don't update on new failures, and `kubectl apply` fails. Recovery prioritizes restoring `etcd` majority (`>= 2 of 3` members up with valid Raft logs, or restoring latest verified `etcdctl snapshot` on a clean member set if quorum cannot reform) before touching workload specs.
- **Cross-questions to expect:** How do `Deployment`, `StatefulSet`, and `DaemonSet` differ on Pod identity, storage binding, and rollout ordering? Why might teams omit CPU *limits* while keeping CPU *requests*?
- **Trap:** Assuming `kubectl delete pod` blocks until endpoints drain cleanly — `SIGTERM` and endpoint removal happen *concurrently* unless gated by a `preStop` delay.

## 7. Takeaways & Connections

- Remember Kubernetes acts asynchronously through **`etcd` $\to$ API Server $\to$ Controllers/Scheduler $\to$ Kubelet**; triage by finding which loop stalled (`Pending` vs `CrashLoopBackOff` vs endpoint propagation).
- Separate **readiness** (external reachability) from **liveness** (local deadlock), size **QoS classes** intentionally, and guard pod drains with `preStop` sleep hooks.
- **Deepen:** [Enterprise K8s architecture](notes/enterprise-kubernetes-architecture.md) · [K8s networking](notes/k8s-networking.md) · [Security & RBAC](notes/k8s-security-rbac.md) · [Troubleshooting runbooks](troubleshooting.md) · [Interview Q&A](interview.md)
- **Next module:** [06 — Jenkins CI/CD](../06_Jenkins/README.md)
