---
module: "System Design / Advanced Topics"
topic: "Kubernetes & Container Orchestration"
subtopic: "Containers vs VMs, control plane, Pods, Deployments, Services, Ingress, HPA sizing, rolling updates, failure handling"
prerequisites: ["03-microservices.md"]
difficulty: "intermediate"
tags: ["kubernetes", "docker", "containers", "hpa", "autoscaling", "rolling-update"]
status: "unread"
---

# Kubernetes & Container Orchestration

```mermaid
flowchart TD
    U["Client"] -->|"HTTPS"| I["Ingress (L7)"]
    I -->|"path /orders"| S["Service (ClusterIP)"]
    S --> P1["Pod v2"]
    S --> P2["Pod v2"]
    S --> P3["Pod v2"]
    H["HPA"] -->|"scales replicas"| D["Deployment"]
    D --> P1
    D --> P2
    D --> P3
    CP["Control plane: API server, scheduler, controllers, etcd"] -.->|"desired state"| D
```

## 1. The Problem & Intuition

You have designed the databases, caches, and queues. The interviewer asks: how does this get deployed, how does it scale when traffic spikes, and what happens when a machine dies at 3 AM? Running containers by hand answers none of it. Who restarts a crashed container? How do you run 100 containers across 20 servers? How do you update without downtime, route only to healthy instances, or add capacity when CPU spikes? Kubernetes is the system that holds a **desired state** ("3 copies of this service, always") and continuously reconciles reality toward it.

Containers come first because they make this possible. A container image bundles code, runtime, and libraries into one portable unit, so "works on my machine" becomes "runs the same everywhere." Operational depth (cluster internals, networking, RBAC, troubleshooting) lives in the DevOps section: [Kubernetes](../../../devops/05_Kubernetes/README.md), [Kubernetes notes](../../../devops/05_Kubernetes/notes/notes.md), [Kubernetes networking](../../../devops/05_Kubernetes/notes/k8s-networking.md), [troubleshooting](../../../devops/05_Kubernetes/troubleshooting.md), and [Docker](../../../devops/04_Docker/README.md). This lesson stays at the system-design level.

## 2. First-Principles Mechanics

### Containers vs VMs

A VM carries its own OS copy (2-4 GB RAM, minutes to boot) on a hypervisor. Containers share the host kernel and isolate with namespaces and cgroups: roughly 100 MB overhead, millisecond start, and 10-20x denser packing. The trade-off is weaker isolation than a VM, since the kernel is shared.

| | Bare metal | Virtual machine | Container |
|---|---|---|---|
| Isolation | Physical machine | Hypervisor | OS-level (process) |
| Startup | Minutes | Seconds to minutes | Milliseconds |
| Overhead | None | About 15-20% | About 1-2% |
| Density | 1 app per server | About 10-20 VMs | Hundreds of containers |
| Best for | Latency-critical or legacy workloads | Multi-tenant, strong isolation | Microservices, CI/CD |

Docker's contribution is the packaging workflow: a **Dockerfile** builds a read-only **image** (app plus dependencies), a **container** is a running instance of it, a **registry** (Docker Hub, ECR, GCR) stores images, **volumes** hold persistent data, and Docker networks connect containers. The same image runs identically everywhere, which ends "works on my machine". Docker is still the dominant image builder, but the ecosystem has been standardized by the OCI image and runtime specs: Kubernetes now talks to containerd or CRI-O rather than the Docker engine, and Podman or Rancher Desktop can replace Docker Desktop.

### Architecture

| Component | Role |
|---|---|
| API Server | Entry point for every command and the only component that talks to etcd |
| Scheduler | Chooses a node for each unscheduled pod using requests, affinity, taints |
| Controller Manager | Watches actual vs desired state and acts to close the gap |
| etcd | Raft-replicated key-value store of all cluster state ([Consensus](../../01-foundations/05-advanced-distributed-theory/02-consensus-algorithms.md)) |
| kubelet | Node agent: runs pods, reports health and heartbeats |
| kube-proxy | Programs routing so Service virtual IPs reach healthy pods |

### The core objects

- **Pod:** one or more co-located containers sharing a network namespace. Ephemeral: never depend on a pod IP.
- **Deployment:** declares N replicas and an update strategy; owns ReplicaSets.
- **Service:** stable virtual IP and DNS name load-balancing across pods matching a label selector. Types: `ClusterIP` (internal), `NodePort`, `LoadBalancer` (cloud LB).
- **ConfigMap and Secret:** configuration and credentials injected as env vars or files (Secrets are base64, not encrypted, unless etcd encryption is on); **Namespaces** give logical isolation within a cluster.
- **Ingress:** L7 HTTP router (host and path rules) in front of Services; in effect your reverse proxy or gateway ([API Gateway](../../02-building-blocks/01-networking/03-api-gateway.md), [Load Balancers](../../02-building-blocks/01-networking/01-load-balancers.md)).
- **Requests and limits:** requests drive scheduling and HPA percentages; limits cap usage (CPU is throttled, memory overage is OOM-killed).

### Scheduling

The scheduler runs two phases per pod: **filter** (drop nodes that cannot host it: insufficient allocatable CPU or memory after summing *requests*, unmatched `nodeSelector`, untolerated taints) and **score** (rank survivors, preferring spread or bin packing depending on config). Four knobs steer it. **Taints and tolerations** repel pods from nodes (GPU nodes tainted so only GPU jobs land there). **Node affinity** attracts pods to labelled nodes. **Pod anti-affinity** and **topology spread constraints** (`topologyKey: topology.kubernetes.io/zone`, `maxSkew: 1`) keep replicas of one service in different zones, which is what makes the N-1 zone sizing below actually hold. **Priority classes** let critical pods preempt lower-priority ones when the cluster is full.

### Probes

Three probes, three different jobs. **Readiness** decides whether the pod receives Service traffic; failure removes it from endpoints without restarting it. **Liveness** decides whether the container is wedged and should be restarted; point it at a cheap local check, never at a dependency, or one database blip restarts the whole fleet at once. **Startup** holds off liveness until a slow-booting app (JVM, model load) finishes initialising. On shutdown, kubelet sends SIGTERM and removes the pod from endpoints concurrently, so a short `preStop` sleep plus graceful drain avoids dropped in-flight requests.

### Disruption budgets

Voluntary disruptions (node drains for upgrades, cluster autoscaler scale-down) ignore your replica count unless you tell them otherwise. A **PodDisruptionBudget** (`minAvailable: 2` or `maxUnavailable: 1`) makes `kubectl drain` and the autoscaler evict pods only while the budget holds. It does not protect against involuntary failures such as node crashes, and a budget of `minAvailable` equal to the replica count blocks drains forever.

### Autoscaling

The **HPA** scales replicas from observed metrics using:

```text
desiredReplicas = ceil( currentReplicas * currentMetric / targetMetric )
```

HPA also applies stabilization windows (scale-down is deliberately slow) to avoid flapping. The **Cluster Autoscaler** adds or removes nodes when pods cannot be scheduled or nodes sit underused, so HPA is pod-level and the Cluster Autoscaler is node-level. **VPA** resizes requests of existing pods; horizontal scaling is preferred because it is faster and more resilient. Metrics beyond CPU (requests per second, queue depth) need custom or external metrics.

### Rolling updates

A Deployment replaces pods gradually, bounded by `maxSurge` (extra pods allowed) and `maxUnavailable`. A new pod must pass its **readiness probe** before an old one is terminated, and Services route only to ready pods. If new pods never become ready, the rollout stalls with old pods still serving; recover with `kubectl rollout undo`. Release strategy context: [Deployment Safety](../02-system-reliability/04-deployment-safety.md) and [Microservices](03-microservices.md).

### Failure handling

- **Pod crash:** the controller sees 2 of 3 replicas and creates a replacement (typically 5-30 s including image pull and readiness).
- **Node death:** kubelet heartbeats stop; after roughly 40 s the node is marked `NotReady`, and its pods are evicted and rescheduled (eviction grace periods add more delay).
- **Bad deploy:** readiness gating stalls the rollout; roll back.

## 3. Worked Numerical / Trace Example

### HPA reacting to a spike (target 70% CPU)

```text
t=0    2 pods at 15% -> desired = ceil(2 * 15/70) = ceil(0.43) = 1 -> clamped to minReplicas 2
t=10s  spike: 2 pods at 85% -> desired = ceil(2 * 85/70) = ceil(2.43) = 3
t=40s  3 pods at 78%        -> desired = ceil(3 * 78/70) = ceil(3.34) = 4
t=70s  4 pods at 66%        -> desired = ceil(4 * 66/70) = ceil(3.77) = 4 (stable)
t=15m  load gone, 4 pods at 12% -> desired = 1 -> clamped to 2; scale-down only after the stabilization window (default 5 min)
```

Pod startup (image pull plus readiness, say 30-60 s) means HPA is reactive; for sharp spikes keep headroom or pre-scale.

### Capacity sizing

Peak 12,000 req/s. One pod serves 400 req/s at the 70% CPU target. Each pod requests 500m CPU and 256 MiB; nodes expose 3.8 allocatable vCPU. Cluster spans 3 availability zones and must survive losing one.

```text
pods for peak = 12,000 / 400 = 30
survive 1 of 3 AZs lost: remaining 2 AZs must carry 30 -> total = 30 / (2/3) = 45 pods
pods per node (CPU) = floor(3.8 / 0.5) = 7
nodes = ceil(45 / 7) = 7 (6.43 rounded up), spread 2-3 per AZ
```

### Rolling update arithmetic

10 replicas, `maxSurge: 25%` (rounds up to 3), `maxUnavailable: 25%` (rounds down to 2): at most 13 pods exist and at least 8 are ready at any time, so the rollout proceeds in batches of up to 3-5 pods.

## 4. Minimal Code / Config / Execution Pattern

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
```

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: api-deployment
spec:
  replicas: 3
  selector:
    matchLabels:
      app: my-api
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxUnavailable: 1
      maxSurge: 1
  template:
    metadata:
      labels:
        app: my-api
    spec:
      containers:
      - name: api
        image: my-api:v1.0
        ports:
        - containerPort: 8000
        resources:
          requests: { cpu: "500m", memory: "256Mi" }
          limits:   { cpu: "1",    memory: "512Mi" }
        readinessProbe:
          httpGet: { path: /ready, port: 8000 }
          periodSeconds: 5
        livenessProbe:
          httpGet: { path: /healthz, port: 8000 }   # local check only
          periodSeconds: 10
          failureThreshold: 3
        startupProbe:
          httpGet: { path: /healthz, port: 8000 }
          failureThreshold: 30
          periodSeconds: 2
        lifecycle:
          preStop:
            exec: { command: ["sleep", "5"] }       # let endpoints drain
      topologySpreadConstraints:
      - maxSkew: 1
        topologyKey: topology.kubernetes.io/zone
        whenUnsatisfiable: ScheduleAnyway
        labelSelector:
          matchLabels: { app: my-api }
---
apiVersion: policy/v1
kind: PodDisruptionBudget
metadata:
  name: api-pdb
spec:
  minAvailable: 2
  selector:
    matchLabels:
      app: my-api
---
apiVersion: v1
kind: Service
metadata:
  name: api-service
spec:
  selector:
    app: my-api
  ports:
  - port: 80
    targetPort: 8000
  type: ClusterIP
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: api-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: api-deployment
  minReplicas: 2
  maxReplicas: 50
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
```

```yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-ingress
spec:
  rules:
  - host: api.example.com
    http:
      paths:
      - path: /orders
        pathType: Prefix
        backend:
          service:
            name: order-service
            port:
              number: 80
```

```bash
kubectl rollout status deployment/api-deployment
kubectl rollout undo deployment/api-deployment
```

The sizing math as code:

```python
import math

def hpa_desired(current, metric, target, lo=2, hi=50):
    return max(lo, min(hi, math.ceil(current * metric / target)))

def pods_for_peak(rps, per_pod_rps, zones=3, tolerate_lost=1):
    base = math.ceil(rps / per_pod_rps)
    return math.ceil(base * zones / (zones - tolerate_lost))

assert hpa_desired(2, 85, 70) == 3
assert pods_for_peak(12000, 400) == 45
```

## 5. Failure Modes, Tradeoffs & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| Autoscaling too late | Errors during spike before new pods are ready | Reactive HPA plus slow pod startup | Headroom, lower target, pre-scale, smaller images |
| Pods Pending | HPA wants 50, only 10 run | No node capacity | Cluster Autoscaler, correct requests |
| OOMKilled loop | Pod restarts repeatedly | Memory limit below real usage | Right-size limits, find leaks |
| CPU throttling | High latency at modest CPU use | Tight CPU limits | Raise or drop CPU limits, rely on requests |
| Traffic to unready pods | 5xx during deploy | Missing readiness probe | Readiness probes, preStop drain, graceful shutdown |
| Stalled rollout | Old and new pods mixed, new CrashLoop | Bad image or config | `rollout undo`, canary first |
| AZ loss overload | Remaining pods saturate | Sized for exact peak without zone headroom | Provision for N-1 AZ |
| Drain takes down the service | All replicas evicted during node upgrade | No PodDisruptionBudget | PDB with `minAvailable`, spread across nodes |
| Fleet-wide restart | Every pod restarts when a DB blips | Liveness probe checks a dependency | Liveness checks only the process; dependencies go in readiness |
| HPA flapping | Replica count oscillates | No stabilization, noisy metric | Stabilization windows, smoothed metrics |

**What breaks first in practice:** missing or wrong resource requests. HPA percentages are computed against requests, the scheduler packs by requests, and limits cause throttling or OOM kills; get them wrong and autoscaling, bin packing, and latency all go wrong at once. Second is the readiness probe: without it, deploys and scale-ups send traffic to pods that cannot serve yet.

## 6. Interview Angles

**[Easy] What does Kubernetes do, and what is the difference between a Pod, Deployment, and Service?**
It reconciles desired state: places containers, restarts failures, scales, and routes traffic. A Pod is the ephemeral unit; a Deployment keeps N replicas and manages rollouts; a Service gives a stable IP and DNS name that balances across ready pods.

**Cross-questions to expect:** Why not use pod IPs? How does a Service find pods? (Label selectors.)

**Trap:** Saying a Pod is a container; it can hold several.

**[Medium] How does your design scale from normal load to a 10x spike, and how do you do a zero-downtime deploy?**
Each microservice is its own Deployment with HPA (min and max replicas, CPU or RPS target) plus a Cluster Autoscaler for nodes. Deploys use rolling updates gated by readiness probes, with `maxSurge` and `maxUnavailable` bounding capacity loss, and `rollout undo` for rollback. Size with `ceil(current * metric / target)` and add zone headroom.

**Cross-questions to expect:** HPA vs VPA? What if pods start slowly? Which metric besides CPU? (RPS, queue depth.)

**Trap:** Forgetting node-level scaling, so HPA creates pods that stay Pending.

**[Hard] A node dies at 3 AM. Walk through what happens and what you would size differently.**
Heartbeats stop; after ~40 s the node goes `NotReady`; the controller evicts its pods, the scheduler places replacements on healthy nodes, and Services stop routing to dead endpoints once readiness or endpoint updates propagate. Total user-visible gap is tens of seconds to minutes. Mitigate with multiple replicas spread across nodes and zones (anti-affinity, topology spread), PodDisruptionBudgets, N-1 zone headroom, and stateful workloads on replicated storage rather than local disks.

**Cross-questions to expect:** What about StatefulSets? What if etcd loses quorum? (Control plane stops accepting changes; running pods keep running.)

**Trap:** Assuming rescheduling is instant or that unspread replicas survive a node loss.

## 7. Takeaways & Connections

- Kubernetes is a reconciliation loop over desired state; the interview answer is containers, Deployments with HPA, readiness-gated rolling updates, Services and Ingress.
- HPA formula is `ceil(current * metric / target)`; size for peak, then for N-1 zone failure.
- Requests, limits, and readiness probes are the settings that most often cause production incidents.
- "Cloud native" means containerized, orchestrated, microservice-oriented, and automated through CI/CD and infrastructure as code; the CNCF hosts the ecosystem (Kubernetes, Prometheus, Envoy, Helm, Istio). Kubernetes descends from Google's Borg.
- Depth on cluster operations lives in DevOps: [Kubernetes](../../../devops/05_Kubernetes/README.md), [Docker](../../../devops/04_Docker/README.md).
- Scheduling spread plus PDBs plus probes are what turn "3 replicas" into actual availability.
- Related: [Distributed Toolkit](02-distributed-concepts.md) (etcd leases and quorum), [Microservices](03-microservices.md), [Deployment Safety](../02-system-reliability/04-deployment-safety.md), [Service Discovery](../../02-building-blocks/01-networking/04-service-discovery.md), [Capacity Estimation](../../07-interview-templates/02-cheat-sheets/02-capacity-estimation.md).
