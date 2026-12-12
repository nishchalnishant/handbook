---
module: "DevOps"
topic: "Kubernetes"
subtopic: "Cheatsheet"
status: unread
---
# Kubernetes — Cheatsheet

```
Kubernetes Cheatsheet
├── kubectl Productivity
│   ├── Aliases — k, kgp, kgpa, kgn, kd, kl, ke, kaf, krm, kex, kns, kctx
│   ├── Context & Namespace — kubectl config use-context / set-context --current --namespace
│   ├── Getting Resources — get pods/nodes/svc/deploy/cm/secret/pvc -o wide/yaml/json
│   ├── JSONPath — extract single fields or iterate items with range/end
│   ├── Custom Columns — -o custom-columns='NAME:.metadata.name,...'
│   ├── describe — human-readable with Events inline (first debug step)
│   ├── Logs — kubectl logs -f / --previous / -c <container> / --all-containers
│   ├── exec — interactive shell inside running container
│   ├── apply / create / delete — declarative vs imperative; dry-run=client/server
│   ├── rollout — status / history / undo / pause / resume
│   ├── scale — kubectl scale deployment/sts --replicas=N
│   ├── labels / annotate — add/overwrite labels; use for troubleshooting (remove from svc selector)
│   ├── port-forward — local tunnel for debugging without Ingress
│   ├── top — pods/nodes with Metrics Server
│   ├── events — sorted by timestamp; first stop for Pending/CrashLoop/ImagePull
│   ├── node ops — cordon / uncordon / drain / taint
│   ├── explain — built-in API field docs (kubectl explain pod.spec.containers)
│   ├── Imperative creation — create deployment/service/cm/secret/sa/job --dry-run -o yaml
│   ├── krew plugins — ctx, ns, neat, tree, stern, images, debug-shell
│   └── Cluster health — get componentstatuses / api-resources / version
├── Interview Q&A Reference
│   ├── Architecture — API server, etcd, scheduler, controller-manager, kubelet, kube-proxy
│   ├── Ingress vs Service — L7 routing vs L4 stable VIP
│   ├── kubeconfig — clusters + users + contexts; KUBECONFIG env var
│   ├── Probes — liveness (restart) / readiness (remove from endpoints) / startup (slow start)
│   ├── StatefulSet — ordered names, stable net ID, per-pod PVC
│   ├── DaemonSet — one pod per node; skips unschedulable nodes
│   ├── Autoscaling — HPA (replicas) / VPA (requests) / CA (nodes) / KEDA (event-driven)
│   ├── RBAC — Role/ClusterRole + RoleBinding/ClusterRoleBinding; allow-only model
│   ├── Resource limits — requests for scheduling; limits for OOMKill/throttle; QoS classes
│   ├── PV/PVC — provision → claim → bind → mount; reclaim: Delete/Retain
│   ├── Secrets — base64 not encryption; enable encryption at rest; use ESO/Vault
│   ├── Taints/Tolerations — NoSchedule / PreferNoSchedule / NoExecute
│   └── Deployment strategies — Rolling / Recreate / Blue-Green / Canary
└── Troubleshooting Quick-Ref
    ├── ImagePullBackOff — image name/tag, imagePullSecrets, registry connectivity
    ├── CrashLoopBackOff — kubectl logs --previous; exit code 137=OOMKill
    ├── Pending — kubectl describe pod → events show reason
    ├── Service unreachable — kubectl get endpoints; label selector match?
    └── Node NotReady — systemctl status kubelet; kubectl describe node
```

## First Principles

- You have many containers — the **scheduler** places them; resource **requests** are the scheduler's input, not limits.
- Machines fail — **controllers** restart pods; **probes** detect failure and drain traffic before restart.
- Traffic must reach containers — **Services** (stable VIP+DNS) and **kube-proxy** (DNAT) route packets to healthy pod IPs.
- Config and secrets externalised — never bake config into images; `kubectl apply` manifests from git for reproducibility.
- Zero-downtime rollouts — `kubectl rollout undo` is your emergency lever; `--dry-run=server` validates before apply.

## Aliases (add to ~/.zshrc or ~/.bashrc)

```bash
alias k='kubectl'
alias kgp='kubectl get pods'
alias kgpa='kubectl get pods -A'
alias kgs='kubectl get svc'
alias kgn='kubectl get nodes'
alias kd='kubectl describe'
alias kdp='kubectl describe pod'
alias kl='kubectl logs'
alias kex='kubectl exec -it'
alias kaf='kubectl apply -f'
alias kdf='kubectl delete -f'
alias kctx='kubectl config use-context'
alias kns='kubectl config set-context --current --namespace'
alias kgpw='kubectl get pods -w'  # watch
alias kgpwide='kubectl get pods -o wide'
```

***

## Context and Namespace Management

```bash
# List all contexts
kubectl config get-contexts

# Switch context
kubectl config use-context <context-name>
kubectl config use-context arn:aws:eks:us-east-1:123456789:cluster/prod

# Set current namespace
kubectl config set-context --current --namespace=production

# View current context
kubectl config current-context

# View full kubeconfig
kubectl config view --minify

# Rename a context
kubectl config rename-context old-name new-name

# Delete a context
kubectl config delete-context old-name

# kubectx / kubens (krew plugin) — faster switching
kubectx prod-cluster
kubens production
```

***

## Getting Resources

```bash
# Get resources — basic
kubectl get pods
kubectl get pods -A                          # all namespaces
kubectl get pods -n production
kubectl get pods -o wide                     # show node and IP
kubectl get pods --show-labels
kubectl get pods -l app=frontend             # label selector
kubectl get pods -l 'app in (frontend,api)'
kubectl get pods --field-selector=status.phase=Running

# Get all resource types at once
kubectl get all -n production

# Get with custom columns
kubectl get pods -o custom-columns=\
  NAME:.metadata.name,\
  STATUS:.status.phase,\
  NODE:.spec.nodeName,\
  IP:.status.podIP

# Watch for changes
kubectl get pods -w
kubectl get events -w -n production

# Sort by field
kubectl get pods --sort-by=.metadata.creationTimestamp
kubectl get events --sort-by=.lastTimestamp
kubectl top pods --sort-by=memory

# Get raw JSON
kubectl get pod my-pod -o json
kubectl get pod my-pod -o yaml

# Get specific field
kubectl get pod my-pod -o jsonpath='{.status.podIP}'
kubectl get pod my-pod -o jsonpath='{.spec.containers[0].image}'
kubectl get pod my-pod -o jsonpath='{.status.containerStatuses[0].restartCount}'
```

***

## JSONPath Queries

```bash
# List all pod names
kubectl get pods -o jsonpath='{.items[*].metadata.name}'

# Pod + node pairs
kubectl get pods -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.spec.nodeName}{"\n"}{end}'

# Images in a deployment
kubectl get deploy my-app -o jsonpath='{.spec.template.spec.containers[*].image}'

# All pods with their QoS class
kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\t"}{.status.qosClass}{"\n"}{end}'

# All pods without resource requests (grep empty objects)
kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\t"}{.spec.containers[*].resources.requests}{"\n"}{end}' | grep -v cpu

# Nodes with their allocatable CPU/memory
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{.status.allocatable.cpu}{"\t"}{.status.allocatable.memory}{"\n"}{end}'

# Services with external IPs
kubectl get svc -A -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\t"}{.status.loadBalancer.ingress[0].ip}{"\n"}{end}' | grep -v "^$"

# Secrets older than a certain name (sorted by creation)
kubectl get secrets -A --sort-by=.metadata.creationTimestamp -o jsonpath='{range .items[*]}{.metadata.namespace}/{.metadata.name}{"\t"}{.metadata.creationTimestamp}{"\n"}{end}'
```

***

## Describe

```bash
kubectl describe pod <pod>
kubectl describe pod <pod> -n production
kubectl describe node <node>
kubectl describe deployment <deploy>
kubectl describe svc <svc>
kubectl describe pvc <pvc>
kubectl describe hpa <hpa>
kubectl describe ingress <ingress>

# Focus on events from describe
kubectl describe pod <pod> | grep -A 20 Events
kubectl describe node <node> | grep -A 10 Conditions
kubectl describe node <node> | grep -A 10 "Allocated resources"
```

***

## Logs

```bash
# Basic logs
kubectl logs <pod>
kubectl logs <pod> -n production
kubectl logs <pod> -c <container>     # multi-container pod

# Previous container instance (after crash)
kubectl logs <pod> --previous
kubectl logs <pod> -c <container> --previous

# Stream (follow)
kubectl logs -f <pod>
kubectl logs -f <pod> --tail=100

# Logs from all pods matching a label (requires stern or manual loop)
kubectl logs -l app=frontend --all-containers=true

# Stern (krew plugin) — multi-pod tail with colors
stern -n production app=frontend
stern --since 5m -n production ".*"    # all pods last 5 min

# Timestamps
kubectl logs <pod> --timestamps=true
```

***

## Exec and Debug

```bash
# Shell into a running container
kubectl exec -it <pod> -- /bin/sh
kubectl exec -it <pod> -c <container> -- bash

# Run a one-off command
kubectl exec <pod> -- env
kubectl exec <pod> -- cat /etc/resolv.conf
kubectl exec <pod> -- curl -s http://backend-svc:8080/health

# Ephemeral debug container (K8s 1.23+)
kubectl debug -it <pod> --image=busybox:latest --target=<container>
kubectl debug -it <pod> --image=nicolaka/netshoot --share-processes

# Debug a node (root shell on node)
kubectl debug node/<node-name> -it --image=busybox

# Run a temporary debug pod
kubectl run -it --rm debug --image=busybox --restart=Never -- sh
kubectl run -it --rm debug --image=nicolaka/netshoot --restart=Never -- sh

# Copy files into/out of a pod
kubectl cp <pod>:/path/to/file ./local-file
kubectl cp ./local-file <pod>:/path/to/dest
```

***

## Apply, Create, Delete

```bash
# Declarative (preferred)
kubectl apply -f manifest.yaml
kubectl apply -f ./manifests/          # directory
kubectl apply -k ./kustomization/      # kustomize
kubectl apply -f https://raw.githubusercontent.com/...

# Server-side apply (recommended for GitOps — avoids field ownership conflicts)
kubectl apply --server-side -f manifest.yaml
kubectl apply --server-side --force-conflicts -f manifest.yaml

# Diff before apply
kubectl diff -f manifest.yaml

# Dry run (client-side)
kubectl apply -f manifest.yaml --dry-run=client
# Dry run (server-side — validates against admission controllers)
kubectl apply -f manifest.yaml --dry-run=server

# Delete
kubectl delete -f manifest.yaml
kubectl delete pod <pod>
kubectl delete pod <pod> --grace-period=0 --force    # Emergency only
kubectl delete pods -l app=old-version
kubectl delete pod --all -n staging

# Create resources imperatively
kubectl create deployment nginx --image=nginx:1.25 --replicas=3
kubectl create service clusterip nginx --tcp=80:80
kubectl create configmap app-config --from-literal=ENV=prod --from-file=config.properties
kubectl create secret generic db-creds --from-literal=password=hunter2
kubectl create secret docker-registry registry-cred \
  --docker-server=myregistry.io \
  --docker-username=admin \
  --docker-password=secret
kubectl create namespace production
kubectl create serviceaccount ci-bot
kubectl create job myjob --image=busybox -- /bin/sh -c "echo hello"
kubectl create cronjob mycron --image=busybox --schedule="*/5 * * * *" -- date
```

***

## Rollout and Scaling

```bash
# Deployment rollout
kubectl rollout status deployment/<name>
kubectl rollout history deployment/<name>
kubectl rollout history deployment/<name> --revision=3
kubectl rollout undo deployment/<name>
kubectl rollout undo deployment/<name> --to-revision=2
kubectl rollout pause deployment/<name>
kubectl rollout resume deployment/<name>
kubectl rollout restart deployment/<name>  # Triggers rolling restart

# Scale
kubectl scale deployment <name> --replicas=5
kubectl scale statefulset <name> --replicas=3

# Autoscale (imperative HPA)
kubectl autoscale deployment <name> --min=2 --max=10 --cpu-percent=60

# Update image
kubectl set image deployment/<name> <container>=<image>:<tag>
kubectl set image deployment/frontend web=nginx:1.26 --record  # --record deprecated

# Resource update
kubectl set resources deployment/<name> --limits=cpu=500m,memory=512Mi --requests=cpu=250m,memory=256Mi
```

***

## Labels, Annotations, and Patches

```bash
# Label
kubectl label pod <pod> env=production
kubectl label node <node> disktype=ssd
kubectl label namespace staging env=staging

# Remove label
kubectl label pod <pod> env-

# Annotate
kubectl annotate pod <pod> description="debugging run"
kubectl annotate deployment <name> kubernetes.io/change-cause="v2 release"

# Patch (JSON merge patch)
kubectl patch deployment <name> -p '{"spec":{"replicas":5}}'

# Patch (strategic merge patch)
kubectl patch deployment <name> --patch '
spec:
  template:
    spec:
      containers:
      - name: app
        resources:
          limits:
            memory: 1Gi
'

# Patch (JSON patch — precise)
kubectl patch pod <pod> --type=json -p='[{"op":"replace","path":"/spec/containers/0/image","value":"nginx:1.26"}]'
```

***

## Port-forward and Proxy

```bash
# Port-forward to a pod
kubectl port-forward pod/<pod> 8080:80
kubectl port-forward pod/<pod> 8080:80 -n production

# Port-forward to a service
kubectl port-forward svc/<svc> 8080:80

# Port-forward to a deployment (picks a healthy pod)
kubectl port-forward deploy/<name> 8080:80

# Listen on all interfaces (expose to LAN)
kubectl port-forward svc/<svc> 8080:80 --address=0.0.0.0

# kubectl proxy — exposes API server locally
kubectl proxy --port=8001
# Then: curl http://localhost:8001/api/v1/namespaces/production/pods
```

***

## Top / Resource Usage

```bash
# Node resource usage
kubectl top nodes
kubectl top nodes --sort-by=cpu

# Pod resource usage
kubectl top pods -n production
kubectl top pods -A
kubectl top pods -A --sort-by=memory
kubectl top pods <pod> --containers    # per-container breakdown

# Check resource requests/limits
kubectl describe node <node> | grep -A 10 "Allocated resources"
kubectl get pods -A -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{range .spec.containers[*]}{.resources}{"\n"}{end}{end}'
```

***

## Events

```bash
# Events in a namespace (sorted by time)
kubectl get events -n production --sort-by=.lastTimestamp

# Events for a specific object
kubectl get events --field-selector involvedObject.name=<pod-name>
kubectl get events --field-selector involvedObject.kind=Node

# Warning events only
kubectl get events -A --field-selector type=Warning

# Watch events in real time
kubectl get events -n production -w
```

***

## Node Operations

```bash
# Cordon (prevent new pods from scheduling)
kubectl cordon <node>
kubectl uncordon <node>

# Drain (evict all pods, then cordon)
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --grace-period=60
kubectl drain <node> --ignore-daemonsets --delete-emptydir-data --force  # Evicts pods with no controller

# Show node labels
kubectl get nodes --show-labels
kubectl get nodes -L disktype,zone,instanceType

# Get node conditions
kubectl get nodes -o jsonpath='{range .items[*]}{.metadata.name}{"\t"}{range .status.conditions[*]}{.type}={.status}{" "}{end}{"\n"}{end}'
```

***

## Explain (API Reference)

```bash
kubectl explain pod
kubectl explain pod.spec
kubectl explain pod.spec.containers
kubectl explain pod.spec.containers.livenessProbe
kubectl explain deployment.spec.strategy
kubectl explain hpa.spec.metrics
```

***

## Imperative Resource Creation Flags

```bash
# pod
kubectl run nginx --image=nginx:1.25 --port=80 --env="ENV=prod" --labels="app=nginx"

# Expose a pod as a service
kubectl expose pod nginx --port=80 --target-port=80 --type=ClusterIP

# Expose a deployment
kubectl expose deployment frontend --port=80 --target-port=8080 --type=LoadBalancer

# Generate YAML without creating (useful for scaffolding)
kubectl run nginx --image=nginx --dry-run=client -o yaml > pod.yaml
kubectl create deployment nginx --image=nginx --dry-run=client -o yaml > deploy.yaml
kubectl expose deployment nginx --port=80 --dry-run=client -o yaml > svc.yaml

# ConfigMap flags
kubectl create configmap myconfig \
  --from-literal=key1=value1 \
  --from-literal=key2=value2 \
  --from-file=config.ini \
  --from-env-file=.env

# Secret flags
kubectl create secret generic mysecret \
  --from-literal=username=admin \
  --from-literal=password='S3cr3t!' \
  --from-file=tls.crt \
  --from-file=tls.key
```

***

## Useful kubectl Plugins (krew)

```bash
# Install krew
(
  set -x; cd "$(mktemp -d)" &&
  OS="$(uname | tr '[:upper:]' '[:lower:]')" &&
  ARCH="$(uname -m | sed -e 's/x86_64/amd64/' -e 's/arm.*$/arm/' -e 's/aarch64$/arm64/')" &&
  curl -fsSLO "https://github.com/kubernetes-sigs/krew/releases/latest/download/krew-${OS}_${ARCH}.tar.gz" &&
  tar zxvf "./krew-${OS}_${ARCH}.tar.gz" &&
  KREW=./krew-${OS}_${ARCH} && "$KREW" install krew
)

# Essential plugins
kubectl krew install ctx          # kubectx — context switching
kubectl krew install ns           # kubens — namespace switching
kubectl krew install stern        # multi-pod log tailing
kubectl krew install neat         # clean YAML output (removes managed fields)
kubectl krew install tree         # show owner references tree
kubectl krew install resource-capacity  # node capacity overview
kubectl krew install who-can      # check RBAC permissions for a verb+resource
kubectl krew install outdated     # find pods with outdated images
kubectl krew install images       # list all images in cluster

# k9s — terminal UI (install separately)
brew install k9s   # or: https://k9scli.io/

# Usage examples
kubectl neat get pod <pod> -o yaml    # strip clutter
kubectl tree deployment <name>        # see ReplicaSet → Pod ownership
kubectl who-can get secrets -n production
kubectl resource-capacity --sort cpu.limit
```

***

## Cluster Health Quick Checks

```bash
# Control plane health
kubectl get componentstatuses  # Deprecated but still works on some distributions
kubectl get nodes
kubectl get pods -n kube-system

# Check API server
kubectl cluster-info

# Check etcd (self-managed clusters)
ETCDCTL_API=3 etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  endpoint status --write-out=table

# Pods not Running
kubectl get pods -A | grep -v Running | grep -v Completed

# Recent warning events
kubectl get events -A --field-selector type=Warning --sort-by=.lastTimestamp | tail -30

# Resource usage overview
kubectl top nodes
kubectl top pods -A --sort-by=memory | head -20

# PVCs not bound
kubectl get pvc -A | grep -v Bound
```

## System Design Perspective

- **kubectl as a learning tool vs production tool:** `kubectl create` (imperative) generates YAML via `--dry-run=client -o yaml` — invaluable for learning object structure. In production, all resources should live in git and be applied via `kubectl apply` or GitOps (ArgoCD/Flux). Imperative commands leave no audit trail and cannot be replicated.
- **Labels as the coupling mechanism:** Services, Deployments, NetworkPolicies, and HPAs all select pods via labels. A label mismatch silently decouples the selector from the pods — the selector simply returns zero endpoints. This is the most common "service unreachable" root cause. Labels are the contract between Kubernetes objects; treat them with the same discipline as API schemas.
- **`kubectl top` requires Metrics Server — a dependency chain:** If Metrics Server is not installed, `kubectl top` returns errors AND HPA cannot function (no metrics source). In managed clusters (EKS/AKS/GKE), Metrics Server is pre-installed. In self-managed clusters, it must be explicitly deployed. KEDA uses Prometheus as its metrics source, bypassing this dependency.
- **`kubectl rollout undo` is not a silver bullet:** It rolls back to the previous revision stored in ReplicaSet history (controlled by `revisionHistoryLimit`, default 10). If the bad deployment caused data corruption in a database, rolling back the deployment doesn't fix the data. For stateful systems, deployment rollback must be paired with data rollback procedures.
- **kubeconfig context switching at scale:** In a fleet with 100+ clusters, manually switching contexts is error-prone (wrong cluster, wrong namespace). Tools like `kubectx`/`kubens` (via krew) help, but the real solution is GitOps: you declare intent in git, the CD system applies it to the correct cluster context. Human `kubectl` access to production should be read-only except during incidents.
