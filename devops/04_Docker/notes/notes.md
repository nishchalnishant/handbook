---
module: "DevOps"
topic: "Docker"
subtopic: "Notes"
status: unread
---
# Docker — Deep Theory Notes

```
Docker — Deep Theory Notes
├── Container vs VM
│   ├── Shared host kernel (namespaces + cgroups) vs hypervisor-level isolation
│   ├── Start time: ms vs seconds; disk: MBs vs GBs
│   └── When to use VM: different kernel required, full hardware isolation, legacy OS
├── Docker Architecture
│   ├── docker CLI → REST API → dockerd (Docker daemon)
│   ├── dockerd → gRPC → containerd (image pull, container lifecycle)
│   ├── containerd → containerd-shim → runc (OCI runtime)
│   └── runc: creates namespaces, cgroups, pivot_root, exec process
├── Linux Namespaces (Isolation)
│   ├── pid — isolated process tree (container PID 1 ≠ host PID 1)
│   ├── net — isolated network stack (veth, routing table, iptables)
│   ├── mnt — isolated mount points (pivot_root from runc)
│   ├── uts — isolated hostname / domain name
│   ├── ipc — isolated System V IPC, POSIX message queues
│   └── user — UID/GID remapping for rootless containers
├── cgroups (Resource Control)
│   ├── cgroups v1: per-subsystem hierarchy (memory, cpu, blkio, pids)
│   ├── cgroups v2: unified hierarchy; required for rootless Docker
│   ├── --memory, --cpu-shares, --cpus, --pids-limit
│   └── OOM killer: kernel terminates container process on memory limit breach (exit 137)
├── Union Filesystems (overlay2 / devicemapper)
│   ├── overlay2: lowerdir (image layers, read-only) + upperdir (container writable) + workdir
│   ├── Copy-on-write: file read from lowerdir; first write copies to upperdir
│   ├── devicemapper (legacy): block-level CoW; used on RHEL without overlay2
│   └── inode exhaustion risk on overlay2 (each file = inode on host)
├── OCI Specification
│   ├── OCI Image Spec: layer format (tar gzip), image manifest, image index
│   ├── OCI Runtime Spec: config.json — namespaces, mounts, capabilities, seccomp
│   └── Enables any OCI-compliant runtime (runc, gVisor, Kata) to run any OCI image
├── Container Runtimes
│   ├── runc — reference OCI low-level runtime (C, uses libcontainer)
│   ├── crun — C alternative to runc, lower memory, faster startup
│   ├── gVisor (runsc) — user-space kernel for syscall interception
│   ├── Kata Containers — lightweight VM per container (QEMU/Firecracker)
│   └── containerd-shim — per-container process keeping container alive across containerd restarts
├── Image Layering & Build Cache
│   ├── Each Dockerfile instruction = immutable layer (SHA256 hash of content)
│   ├── Cache hit: instruction + inputs unchanged → reuse layer
│   ├── Cache miss: re-execute from this instruction onwards (cascading)
│   └── Layer sharing: multiple images share identical layers (deduplication on disk)
├── Multi-Stage Builds
│   ├── Multiple FROM statements; each stage is independent
│   ├── COPY --from=stagename: selective artifact extraction
│   ├── Only final stage becomes the pushed image
│   └── Result: build toolchain stays out of production image
├── Docker Networking Deep Dive
│   ├── bridge: veth pair + docker0 Linux bridge + iptables MASQUERADE
│   ├── User-defined bridge: embedded DNS 127.0.0.11, scoped isolation
│   ├── overlay: VXLAN UDP 4789, 50-byte overhead, MTU must be 1450
│   ├── host: shared host net namespace, no NAT, Linux-only
│   ├── macvlan: real MAC per container, promiscuous mode required
│   └── none: loopback only, air-gapped
├── Volumes and Bind Mounts
│   ├── Named volume: Docker-managed (/var/lib/docker/volumes/), survives container delete
│   ├── Anonymous volume: created at runtime, harder to manage lifecycle
│   ├── Bind mount: host path mapped into container (code hot-reload, config injection)
│   └── tmpfs mount: in-memory, cleared on container stop (secrets, tmp scratch)
├── Docker Security
│   ├── seccomp: syscall allowlist (Docker default blocks ~44 syscalls)
│   ├── AppArmor / SELinux: mandatory access control profiles
│   ├── Linux capabilities: --cap-drop ALL + --cap-add only needed
│   ├── USER directive: run as UID 1000, not root
│   ├── --read-only + --tmpfs /tmp: immutable filesystem
│   └── Rootless Docker: daemon runs as non-root, user namespace UID remapping
├── Container Lifecycle
│   ├── created → running → paused / stopped → deleted
│   ├── PID 1 problem: CMD must handle SIGTERM; use tini or dumb-init
│   ├── Zombie processes: PID 1 must reap children (init responsibility)
│   └── HEALTHCHECK: probe determines container health for orchestrator
└── BuildKit Internals
    ├── LLB (Low-Level Build) graph: DAG of build operations
    ├── Parallel execution of independent stages
    ├── --mount=type=cache: persist package manager cache across builds
    ├── --mount=type=secret: zero-trace secret injection
    ├── --mount=type=ssh: forward SSH agent for private repo access
    └── Remote cache backends: registry, GitHub Actions, S3
```

## First Principles

- **Why do containers share the host kernel instead of having their own?** A VM hypervisor allocates a full guest OS kernel — that's what gives it true isolation but also why it's heavyweight. Containers use Linux namespaces to create the *illusion* of an isolated kernel without actually running one. The container process runs directly on the host kernel with its view of resources restricted by namespaces and cgroups. This is why containers start in milliseconds and are measured in MBs.
- **Why does overlay2 use copy-on-write instead of copying the full image?** Image layers are shared across all containers running from the same image. If Docker copied the full image into each container's writable space, 10 nginx containers would use 10× the disk. With CoW, all 10 containers share the same read-only lower layers; only the files each container actually writes get copied to that container's exclusive upper layer.
- **Why is the OCI spec important?** Before OCI, each runtime (Docker, rkt, LXC) had incompatible image and runtime formats. Kubernetes couldn't standardize on one. OCI defines portable specifications: any OCI-compliant image runs on any OCI-compliant runtime. This is what allows swapping runc for gVisor or Kata Containers in Kubernetes without changing the image or Kubernetes configuration.
- **Why is the PID 1 problem specific to containers?** In a normal Linux system, PID 1 is the init system (systemd, SysV init) which is designed to reap zombie processes and forward signals to children. In a container, whatever process CMD/ENTRYPOINT starts becomes PID 1. Most application binaries don't handle SIGTERM properly and don't reap zombie children. `tini` (included in Docker as `docker run --init`) is a minimal init designed specifically for this: it forwards signals and reaps zombies without the overhead of systemd.
- **Why does cgroups v2 matter for rootless Docker?** cgroups v1 requires root to create control groups in the hierarchy. cgroups v2 introduced delegation — non-root processes can manage their own subtree of the cgroup hierarchy. Rootless Docker needs to set memory and CPU limits for containers it runs as a non-root user; only cgroups v2 with delegation enables this. This is why rootless mode requires a modern kernel (5.2+) and cgroups v2 enabled.
- **Why did Docker solve the "works on my machine" problem?** Before Docker, applications depended on OS-level libraries and environment variables that differed between machines. A container packages the app with all its dependencies, making the execution environment identical on any host that runs Docker — developer laptop, CI server, or production VM.
- **Why is Docker written in Go?** Go produces statically linked binaries with no runtime dependencies, enabling Docker to ship a single binary. Its goroutine concurrency model suits the daemon's need to manage many containers and network connections simultaneously.
- **Why no RAM pre-allocation?** Containers share the host kernel and use cgroups for memory limits. A container only consumes the RAM its process actually uses, unlike VMs which reserve a fixed block of RAM at boot. This makes containers far more density-efficient on a host.
- **Why does EXPOSE not publish ports?** `EXPOSE` is documentation metadata inside the image — it tells operators which ports the app listens on. Actual port binding requires `-p host:container` at `docker run`, which creates iptables DNAT rules. Separation of declaration from binding allows the same image to be deployed with different port mappings.
- **Why use `docker exec` instead of `docker attach`?** `docker attach` connects to PID 1's stdin/stdout — if you exit, you send SIGTERM and can stop the container. `docker exec` spawns a new process in the container's namespaces, so exiting the exec session leaves the container and PID 1 running unaffected.

## Table of Contents

1. [Container vs Virtual Machine](#1-container-vs-virtual-machine)
2. [Docker Architecture](#2-docker-architecture)
3. [Linux Namespaces — Isolation Internals](#3-linux-namespaces--isolation-internals)
4. [cgroups — Resource Control](#4-cgroups--resource-control)
5. [Union Filesystems — overlay2 and devicemapper](#5-union-filesystems--overlay2-and-devicemapper)
6. [OCI Specification](#6-oci-specification)
7. [Container Runtimes — runc, containerd, CRI-O](#7-container-runtimes--runc-containerd-cri-o)
8. [Image Layering and Build Cache](#8-image-layering-and-build-cache)
9. [Multi-Stage Builds](#9-multi-stage-builds)
10. [Docker Networking Deep Dive](#10-docker-networking-deep-dive)
11. [Volumes and Bind Mounts](#11-volumes-and-bind-mounts)
12. [Docker Security](#12-docker-security)
13. [Container Lifecycle](#13-container-lifecycle)
14. [BuildKit Internals](#14-buildkit-internals)

***

## 1. Container vs Virtual Machine

| Dimension | Container | Virtual Machine |
|-----------|-----------|-----------------|
| Kernel | Shares host kernel | Has own kernel |
| Isolation | Namespace + cgroup | Full hypervisor isolation |
| Start time | Milliseconds | Seconds to minutes |
| Disk footprint | MBs | GBs |
| Memory overhead | Near zero | Fixed guest OS overhead |
| Security boundary | Weaker (shared kernel) | Stronger (separate kernel) |
| Portability | Image (tens of MB) | Disk image (GBs) |

Containers are **isolated processes** running in user space on the host kernel. The isolation comes from Linux primitives — namespaces for isolation, cgroups for resource limits. There is no hypervisor call path, so syscalls go directly to the host kernel (this is also the attack surface).

> [!IMPORTANT]
> Because containers share the host kernel, a kernel vulnerability can potentially allow container escape. VMs with separate kernels provide a stronger security boundary. In multi-tenant environments (SaaS, shared Kubernetes clusters), use VM-based runtimes like Kata Containers or gVisor.

***

## 2. Docker Architecture

Docker uses a **client-server architecture**:

```
┌──────────────────────────────────────────────────────┐
│  docker CLI (client)                                 │
│  REST API calls → unix:///var/run/docker.sock        │
└───────────────────────┬──────────────────────────────┘
                        │ REST API
┌───────────────────────▼──────────────────────────────┐
│  dockerd (Docker daemon)                             │
│  - Image management (pull, build, push)              │
│  - Container lifecycle (create, start, stop)         │
│  - Network management (bridge, overlay, macvlan)     │
│  - Volume management                                 │
└───────────────────────┬──────────────────────────────┘
                        │ gRPC (containerd API)
┌───────────────────────▼──────────────────────────────┐
│  containerd (high-level runtime)                     │
│  - Image pulling and storage                         │
│  - Container execution lifecycle                     │
│  - Snapshotter (overlay2)                            │
└───────────────────────┬──────────────────────────────┘
                        │ OCI runtime spec
┌───────────────────────▼──────────────────────────────┐
│  containerd-shim + runc (low-level runtime)          │
│  - Creates namespaces and cgroups                    │
│  - Execs the container process                       │
│  - shim keeps container running if containerd dies   │
└───────────────────────┬──────────────────────────────┘
                        │ syscalls
             Linux kernel (namespaces + cgroups)
```

**Key design points:**
- The shim (`containerd-shim-runc-v2`) is the parent process of PID 1 inside the container. It allows `containerd` to be restarted without killing containers.
- `dockerd` communicates with `containerd` over a local gRPC socket, not the Docker API.
- Kubernetes bypasses `dockerd` entirely — it talks directly to `containerd` (or `CRI-O`) via the CRI (Container Runtime Interface).

***

## 3. Linux Namespaces — Isolation Internals

A namespace wraps a global system resource in an abstraction so that processes within a namespace see their own isolated instance of the resource.

| Namespace | Kernel flag | Isolates |
|-----------|-------------|----------|
| `pid` | `CLONE_NEWPID` | Process ID tree — PID 1 inside container is not host PID 1 |
| `net` | `CLONE_NEWNET` | Network stack: interfaces, routing table, iptables, sockets |
| `mnt` | `CLONE_NEWNS` | Filesystem mount points |
| `uts` | `CLONE_NEWUTS` | Hostname and NIS domain name |
| `ipc` | `CLONE_NEWIPC` | System V IPC objects, POSIX message queues |
| `user` | `CLONE_NEWUSER` | UID/GID mapping (rootless containers) |
| `cgroup` | `CLONE_NEWCGROUP` | cgroup root (hides host cgroup hierarchy) |
| `time` | `CLONE_NEWTIME` | Boot and monotonic clock offsets (Linux 5.6+) |

**How runc creates namespaces:**

```c
// Simplified — runc calls clone(2) with namespace flags
clone(CLONE_NEWPID | CLONE_NEWNET | CLONE_NEWNS | CLONE_NEWUTS | CLONE_NEWIPC, ...)
```

**Inspecting container namespaces from the host:**

```bash
# Find the container's PID on the host
docker inspect --format '{{.State.Pid}}' mycontainer

# List namespaces
ls -la /proc/<PID>/ns/

# Enter the container's network namespace
nsenter --target <PID> --net -- ip addr
```

> [!TIP]
> `nsenter` is the production debugging tool for inspecting container network and mount namespaces from the host without using `docker exec`. It works even when the container image has no shell.

***

## 4. cgroups — Resource Control

cgroups (control groups) limit, account for, and isolate resource usage. namespaces provide **isolation**; cgroups provide **enforcement**.

### cgroup v1 vs v2

| Feature | cgroup v1 | cgroup v2 |
|---------|-----------|-----------|
| Hierarchy | Separate trees per subsystem | Unified single hierarchy |
| Thread granularity | Per-process | Per-thread (threaded mode) |
| Memory PSI | No | Yes (pressure stall info) |
| Rootless support | Limited | Full |
| Kernel | All modern | 4.5+ (unified); mandatory 5.2+ |

cgroup v2 is the default on most modern Linux distributions. Docker supports both.

### Key subsystems

| Subsystem | What it controls |
|-----------|-----------------|
| `memory` | RAM, swap, OOM killer threshold |
| `cpu` / `cpuacct` | CPU shares, CFS quota and period |
| `cpuset` | Pin to specific CPU cores and NUMA nodes |
| `blkio` / `io` | Block I/O weight and throttle (read/write BPS, IOPS) |
| `pids` | Maximum number of PIDs (prevents fork bombs) |
| `net_cls` | Tag network packets for traffic shaping |
| `devices` | Allowlist/denylist device access |
| `hugetlb` | Huge page limits |

### Docker resource flags → cgroup mappings

```bash
docker run \
  -m 512m                          # memory.limit_in_bytes = 536870912
  --memory-swap 1g                 # memory.memsw.limit_in_bytes
  --memory-reservation 256m        # memory.soft_limit_in_bytes
  --cpus="1.5"                     # cpu.cfs_quota_us=150000, period=100000
  --cpu-shares=512                 # cpu.shares (relative weight, default 1024)
  --cpuset-cpus="0,1"              # cpuset.cpus
  --pids-limit=100                 # pids.max
  --blkio-weight=500               # blkio.weight
  nginx
```

**Verify from host:**
```bash
# cgroup v2 paths
cat /sys/fs/cgroup/system.slice/docker-<ID>.scope/memory.max
cat /sys/fs/cgroup/system.slice/docker-<ID>.scope/cpu.max

# docker stats reads these in real time
docker stats --no-stream mycontainer
```

**OOM behavior:**

When a container exceeds its memory limit, the kernel OOM killer sends `SIGKILL` to the container's PID 1. Docker records this as `OOMKilled: true` in the container state. You can observe it:

```bash
docker inspect mycontainer | jq '.[0].State.OOMKilled'
```

***

## 5. Union Filesystems — overlay2 and devicemapper

### overlay2 (default)

overlay2 is Docker's default storage driver on Linux with kernel 4.0+. It is backed by the kernel OverlayFS filesystem.

```
Container view (merged):
┌─────────────────────────────────┐
│  /var/lib/docker/overlay2/      │
│  <layer-id>/merged/             │  ← unified view shown to container
└────────────┬──────────┬─────────┘
             │          │
    ┌────────▼───┐  ┌───▼────────┐
    │ upperdir   │  │ lowerdir   │
    │ (writable) │  │ (read-only)│
    │ container  │  │ image      │
    │ layer      │  │ layers     │
    └────────────┘  └────────────┘
             workdir (OverlayFS internal)
```

**Key behaviors:**

- **Copy-on-Write (CoW):** When a container modifies a file from a lower (image) layer, OverlayFS copies the entire file to `upperdir` first, then modifies it. The lower layer is never touched.
- **Layer sharing:** Multiple containers from the same image share the same lower dirs. No duplication on disk.
- **Deletion:** A whiteout file (`.wh.<filename>`) in the upper layer masks the file in lower layers.

**Inspect overlay paths:**
```bash
docker inspect mycontainer | jq '.[0].GraphDriver.Data'
# Returns LowerDir, UpperDir, MergedDir, WorkDir
```

**overlay2 limitations:**
- Rename operations across directories are not atomic (kernel 4.18+ improves this).
- Does not support NFS or certain network filesystems as lower directories.
- Inodes can be exhausted with many layers on older kernels.

### devicemapper (legacy)

Uses Linux Device Mapper's thin-provisioning target. Each image/container gets a thin provisioned block device. Copy-on-Write is at block level (not file level), so it can be more efficient for large file modifications. However, it requires more complex setup (loop or direct-lvm mode) and is deprecated in favor of overlay2.

```bash
# Check which storage driver is in use
docker info | grep "Storage Driver"
docker system info --format '{{.Driver}}'
```

### btrfs and zfs

Alternative storage drivers providing native filesystem-level snapshotting. Preferred in environments already running btrfs/zfs on the host.

***

## 6. OCI Specification

The **Open Container Initiative (OCI)** defines two standards:

### OCI Image Spec

An OCI image consists of:

| Component | Description |
|-----------|-------------|
| **Image Index** | Multi-platform manifest list (pointers to platform-specific manifests) |
| **Image Manifest** | JSON document listing config blob and layer blobs |
| **Config blob** | JSON: container config (Cmd, Env, ExposedPorts, etc.) + layer diff IDs |
| **Layer blobs** | gzip-compressed tar archives (one per Dockerfile instruction that changes filesystem) |

```json
// Simplified image manifest
{
  "schemaVersion": 2,
  "mediaType": "application/vnd.oci.image.manifest.v1+json",
  "config": {
    "mediaType": "application/vnd.oci.image.config.v1+json",
    "digest": "sha256:abc123...",
    "size": 7023
  },
  "layers": [
    { "mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
      "digest": "sha256:def456...", "size": 27098913 },
    { "mediaType": "application/vnd.oci.image.layer.v1.tar+gzip",
      "digest": "sha256:ghi789...", "size": 23208828 }
  ]
}
```

Layers are **content-addressed** by their SHA256 digest. If two images share a layer with the same digest, the registry and local store keep only one copy.

### OCI Runtime Spec

Defines `config.json` — the bundle that a low-level runtime (`runc`) consumes to create a container. It specifies:

- **`root`** — path to container root filesystem
- **`process`** — entrypoint, args, env, uid/gid, capabilities, rlimits
- **`mounts`** — filesystems to mount (proc, dev, sys, tmpfs, bind mounts)
- **`linux`** — namespaces, cgroups, seccomp, apparmor, selinux
- **`hooks`** — prestart, createRuntime, poststart, poststop lifecycle hooks

```bash
# Inspect the OCI config for a running container
docker inspect mycontainer | jq '.[0].HostConfig'

# Generate config.json manually (for learning)
runc spec  # creates a template config.json
```

***

## 7. Container Runtimes — runc, containerd, CRI-O

### The Runtime Stack

```
Kubernetes kubelet
    │
    │  CRI (gRPC)
    ▼
containerd / CRI-O  ← high-level runtime
    │
    │  OCI runtime spec (config.json + rootfs)
    ▼
containerd-shim-runc-v2
    │
    │  fork/exec
    ▼
runc  ← low-level runtime (creates namespaces, cgroups, execs PID 1)
    │
    ▼
container process (PID 1 in container namespace)
```

### runc

- Reference implementation of OCI Runtime Spec, written in Go
- Creates Linux namespaces via `clone(2)` / `unshare(2)`
- Configures cgroups, mounts, capabilities, seccomp, AppArmor
- Execs the container's init process (`execve(2)`)
- After exec, runc exits — the container process is orphaned to the shim

```bash
# runc can be used directly (useful for debugging)
runc run mycontainer   # from a bundle directory with config.json + rootfs/
runc list
runc state mycontainer
```

### containerd-shim

- Lives for the lifetime of the container
- Parent of container PID 1 — collects exit status
- Forwards API calls (exec, kill, resize PTY) to the container
- Allows `containerd` to be restarted without killing containers
- Implements `containerd-shim-runc-v2` gRPC API

### containerd

- High-level runtime, Docker's core dependency
- Manages: image pull/push/store, snapshotter (overlay2), container execution via shims
- Implements CRI for Kubernetes (via `cri` plugin)
- Written in Go, CNCF project
- Config: `/etc/containerd/config.toml`

```bash
# ctr is containerd's native CLI
ctr images ls
ctr containers ls
ctr tasks ls

# crictl works against CRI (useful in Kubernetes nodes)
crictl ps
crictl images
crictl inspect <container-id>
```

### CRI-O

- Lightweight CRI implementation specifically for Kubernetes
- No Docker dependency, no containerd — uses `conmon` (container monitor) instead of containerd-shim
- Uses runc (or any OCI-compliant runtime) for execution
- Preferred in OpenShift / bare-metal Kubernetes setups

### Secure Sandboxed Runtimes

| Runtime | Mechanism | Use case |
|---------|-----------|----------|
| `runc` | Namespaces + cgroups | Trusted workloads |
| `gVisor` (runsc) | User-space kernel (Go), intercepts syscalls | Multi-tenant SaaS, untrusted code |
| `Kata Containers` | Lightweight VM (QEMU/KVM) per container | Strong isolation, near-VM security |
| `nydus` / `eStargz` | Lazy image loading via FUSE/OverlayFS | Large images, fast cold start |

**Deploy gVisor in Kubernetes:**
```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
***
# In Pod spec:
spec:
  runtimeClassName: gvisor
```

***

## 8. Image Layering and Build Cache

### How layers are formed

Each Dockerfile instruction that modifies the filesystem creates a new layer (a gzipped tar archive of the filesystem diff). Read-only metadata instructions (`ENV`, `LABEL`, `EXPOSE`, `USER`, `WORKDIR`, `ARG`, `CMD`, `ENTRYPOINT`) create a new **config** entry but not a new filesystem layer.

```
FROM ubuntu:22.04          → Layer 0 (base): ~29 MB
RUN apt-get update \       → Layer 1: package lists delta
    && apt-get install nginx
COPY nginx.conf /etc/...   → Layer 2: one config file
EXPOSE 80                  → metadata only (no layer)
CMD ["nginx", "-g", ...]   → metadata only (no layer)
```

### Build cache mechanics

Docker computes a **cache key** for each instruction:

1. Parent layer digest (all previous layers must match)
2. For `RUN`: the instruction string itself
3. For `COPY`/`ADD`: the checksum of the files being copied

If all inputs match a cached layer, Docker reuses that layer without executing the instruction.

**Cache invalidation cascades**: invalidating one layer invalidates all subsequent layers. This is why layer ordering is a critical optimization:

```dockerfile
# BAD — source code changes invalidate pip install
FROM python:3.12-slim
COPY . /app
RUN pip install -r /app/requirements.txt

# GOOD — pip install is cached unless requirements.txt changes
FROM python:3.12-slim
COPY requirements.txt /app/
RUN pip install -r /app/requirements.txt
COPY . /app
```

### BuildKit cache differences

BuildKit does not use the classic Docker build cache algorithm. It uses:

- **Content-addressable cache** backed by the BuildKit snapshotter
- **Cache mounts** (`--mount=type=cache`) that persist across builds, independent of layer cache
- **Registry-based cache** (`--cache-from` / `--cache-to`) for sharing cache between CI runners

```bash
# Export build cache to registry
docker buildx build \
  --cache-to type=registry,ref=myrepo/myapp:buildcache,mode=max \
  --cache-from type=registry,ref=myrepo/myapp:buildcache \
  -t myrepo/myapp:latest .
```

`mode=max` exports all intermediate layer caches, not just the final image layers.

***

## 9. Multi-Stage Builds

Multi-stage builds use multiple `FROM` instructions in a single Dockerfile. Only the final stage is included in the output image.

```dockerfile
# ── Stage 1: Build ─────────────────────────────────────────
FROM golang:1.22-alpine AS builder
WORKDIR /src
# Cache module downloads separately from source
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/root/go/pkg/mod \
    go mod download
COPY . .
RUN --mount=type=cache,target=/root/.cache/go-build \
    CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /bin/app ./cmd/app

# ── Stage 2: Runtime ────────────────────────────────────────
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=builder /bin/app /app
USER nonroot:nonroot
ENTRYPOINT ["/app"]
```

**Result:** The Go toolchain (400+ MB) never enters the final image. The output is the binary + distroless base (~3 MB).

**Advanced patterns:**

```dockerfile
# Named stages for targeted builds
FROM node:20-alpine AS deps
RUN --mount=type=cache,target=/root/.npm \
    npm ci --only=production

FROM node:20-alpine AS dev-deps
RUN --mount=type=cache,target=/root/.npm \
    npm ci

FROM node:20-alpine AS test
COPY --from=dev-deps /app/node_modules ./node_modules
RUN npm test

FROM node:20-alpine AS production
COPY --from=deps /app/node_modules ./node_modules
COPY src/ ./src/
USER node
CMD ["node", "src/index.js"]
```

```bash
# Build only up to test stage in CI
docker build --target test -t myapp:test .

# Build final production image
docker build -t myapp:prod .
```

***

## 10. Docker Networking Deep Dive

### Bridge (default)

```
Host network stack
  │
  ├── eth0 (host physical interface) — external traffic
  │
  └── docker0 (virtual bridge, 172.17.0.1/16)
        │
        ├── veth0abc (host end of pair) ─── eth0 → Container A (172.17.0.2)
        └── veth1def (host end of pair) ─── eth0 → Container B (172.17.0.3)
```

- Docker creates `docker0` bridge at daemon startup
- Each container gets a `veth` (virtual ethernet) pair
- One end of the veth pair is placed in the container's `net` namespace as `eth0`
- The other end is attached to `docker0` on the host
- Docker manages iptables MASQUERADE rules for outbound NAT
- Port publishing (`-p 8080:80`) adds a DNAT rule: host:8080 → container:80

```bash
# Inspect iptables rules Docker creates
iptables -t nat -L DOCKER -n -v

# See bridge interfaces
ip link show type bridge
brctl show docker0

# Show veth pairs
ip link show type veth
```

**Default `docker0` bridge limitation:** container name DNS resolution does not work. Use custom bridges.

**Custom bridge (recommended):**
```bash
docker network create \
  --driver bridge \
  --subnet 192.168.10.0/24 \
  --gateway 192.168.10.1 \
  --opt "com.docker.network.bridge.name=mybridge" \
  mynet

docker run --network mynet --name web nginx
docker run --network mynet --name app myapp
# app can reach nginx by hostname: http://web:80
```

Custom bridges have an embedded DNS server (127.0.0.11) that resolves container names and network aliases.

### Host

```
Container shares host's net namespace — no isolation, no NAT.
Container sees host's eth0, all ports are host ports.
```

```bash
docker run --network host nginx
# nginx binds to host port 80 directly — no port mapping needed/possible
```

**Use case:** High-throughput applications where NAT overhead is significant. Not available on Docker Desktop (macOS/Windows) — the Linux VM intercepts.

### None

```bash
docker run --network none alpine
# Only loopback (lo) — no external connectivity
```

**Use case:** Batch processing jobs that must not make network calls, security-sensitive workloads.

### Overlay (Swarm / multi-host)

Overlay networks use VXLAN encapsulation (UDP port 4789) to tunnel packets between Docker daemon hosts.

```
Host A                         Host B
Container A (10.0.0.2)        Container B (10.0.0.3)
    │                                  │
    └── VXLAN packet ──────────────────┘
        (outer: Host A eth0 → Host B eth0)
        (inner: 10.0.0.2 → 10.0.0.3)
```

```bash
# Requires swarm mode or --attachable flag
docker swarm init
docker network create --driver overlay --attachable my-overlay
docker service create --network my-overlay --name web nginx
```

### Macvlan

Assigns a real MAC address to each container, making it appear as a physical NIC on the LAN. The container gets an IP from the physical network's subnet via DHCP or static assignment.

```bash
docker network create -d macvlan \
  --subnet=192.168.1.0/24 \
  --gateway=192.168.1.1 \
  --ip-range=192.168.1.128/25 \
  -o parent=eth0 \
  mymacvlan

docker run --network mymacvlan --ip 192.168.1.130 --name db postgres
```

**Use case:** Legacy apps expecting to be directly on the physical network; IoT gateways.

**Limitation:** The host cannot communicate with macvlan containers by default (different MAC addresses on same parent). Create a macvlan interface on the host to solve this.

### ipvlan

Similar to macvlan but containers share the host's MAC address. Two modes:
- `L2`: Same broadcast domain as parent, unique IPs
- `L3`: No ARP, routing based — better for large deployments

### DNS and Service Discovery

Docker's embedded DNS server listens on `127.0.0.11:53` inside containers on custom networks. It resolves:

- Container names → container IP
- Network aliases (`--network-alias`) → container IP
- Service names (Swarm) → VIP

```bash
# Set DNS search domain
docker run --dns-search example.com --dns 8.8.8.8 myapp

# Verify DNS from inside container
docker exec mycontainer cat /etc/resolv.conf
```

***

## 11. Volumes and Bind Mounts

### Types

| Type | Description | Managed by | Persists after `docker rm` |
|------|-------------|------------|---------------------------|
| **Named volume** | Docker creates at `/var/lib/docker/volumes/<name>/` | Docker | Yes |
| **Anonymous volume** | Auto-generated name | Docker | No (removed with container if `--rm`) |
| **Bind mount** | Maps specific host path | User/OS | Yes (host filesystem) |
| **tmpfs mount** | In-memory, never written to disk | Docker | No (memory only) |

### Named volumes (recommended for production)

```bash
docker volume create pgdata
docker run -d \
  -v pgdata:/var/lib/postgresql/data \
  --name postgres \
  postgres:16

# Inspect
docker volume inspect pgdata
# Shows: /var/lib/docker/volumes/pgdata/_data

# Backup
docker run --rm \
  -v pgdata:/source:ro \
  -v $(pwd):/backup \
  alpine tar czf /backup/pgdata-backup.tar.gz -C /source .

# Restore
docker run --rm \
  -v pgdata:/target \
  -v $(pwd):/backup:ro \
  alpine tar xzf /backup/pgdata-backup.tar.gz -C /target
```

### Bind mounts

```bash
# Development: mount source code for live reload
docker run -d \
  -v $(pwd)/src:/app/src:ro \
  -v $(pwd)/config:/app/config \
  --name dev \
  myapp:dev
```

> [!CAUTION]
> Bind mounts expose the host filesystem. If the container runs as root and writes to a bind mount, it writes as root on the host. Always set appropriate `:ro` (read-only) flags where possible.

### Volume drivers

Volume drivers allow volumes to be backed by external storage systems:

```bash
docker volume create \
  --driver local \
  --opt type=nfs \
  --opt o=addr=192.168.1.100,rw \
  --opt device=:/nfs/share \
  nfs-volume

# Using convoy, rex-ray, etc.
docker volume create --driver rexray/ebs --name myebs --opt size=20
```

### Volume permissions (common pain point)

When a volume is mounted into a container, the directory's UID/GID on the host determines who can write to it inside the container:

```dockerfile
# Fix: set ownership in Dockerfile before VOLUME declaration
RUN mkdir -p /data && chown -R 1000:1000 /data
VOLUME /data
USER 1000
```

Or at runtime:
```bash
# Init container pattern to set permissions
docker run --rm -v myvolume:/data alpine chown -R 1000:1000 /data
```

***

## 12. Docker Security

### Linux Capabilities

Docker drops most capabilities by default when running containers. The default allowed set is minimal — a container running as root inside still has far fewer privileges than host root.

```bash
# View default capabilities
docker run --rm alpine cat /proc/1/status | grep Cap

# Drop all, add only what's needed
docker run --cap-drop ALL --cap-add NET_BIND_SERVICE nginx

# Full capability list
man 7 capabilities
```

Key capabilities:
| Capability | Grants |
|------------|--------|
| `NET_BIND_SERVICE` | Bind to ports < 1024 |
| `NET_ADMIN` | Network interface configuration |
| `SYS_PTRACE` | Debug processes (strace, gdb) |
| `SYS_ADMIN` | Wide range of admin ops (often abused) |
| `CHOWN` | Change file ownership |
| `DAC_OVERRIDE` | Bypass file permission checks |

### seccomp

Seccomp (secure computing mode) filters syscalls. Docker's default profile blocks ~44 syscalls, including `ptrace`, `kexec_load`, `mount`, and others that are dangerous in container contexts.

```bash
# Verify seccomp is active
docker run --rm alpine grep Seccomp /proc/1/status

# Custom seccomp profile
docker run --security-opt seccomp=my-profile.json myapp

# Disable seccomp (dangerous — only for debugging)
docker run --security-opt seccomp=unconfined myapp
```

### AppArmor

On Ubuntu/Debian, Docker applies the `docker-default` AppArmor profile to all containers. It restricts access to sensitive kernel features and filesystem paths.

```bash
# Check AppArmor profile on running container
docker inspect mycontainer | jq '.[0].HostConfig.SecurityOpt'

# Apply custom profile
apparmor_parser -r -W my-custom-profile
docker run --security-opt apparmor=my-custom-profile myapp
```

### User Namespaces (rootless)

User namespace remapping allows container root (UID 0) to map to an unprivileged UID on the host. Even if a container escape occurs, the attacker has no host privileges.

```bash
# Enable user namespace remapping in daemon
# /etc/docker/daemon.json
{
  "userns-remap": "default"
}

# "default" uses the "dockremap" system user
# Container UID 0 → host UID 100000
# Container UID 1000 → host UID 101000
```

**Rootless Docker:** Runs the entire Docker daemon as a non-root user. All container processes run as subprocesses of the unprivileged user. Requires `newuidmap`/`newgidmap` and `/etc/subuid` entries.

```bash
# Install rootless Docker
dockerd-rootless-setuptool.sh install

# Run
export DOCKER_HOST=unix://$XDG_RUNTIME_DIR/docker.sock
docker run --rm hello-world
```

### no-new-privileges

Prevents container processes from gaining new privileges via `setuid` binaries or file capabilities:

```bash
docker run --security-opt no-new-privileges nginx
```

### Read-only root filesystem

```bash
docker run --read-only --tmpfs /tmp:rw,size=64m nginx
```

Combined with `--user 1000` and `--cap-drop ALL`, this is the most hardened configuration for stateless workloads.

### Image signing — Cosign / Notary v2

```bash
# Sign image with keyless signing (OIDC-based, in CI/CD)
cosign sign --yes myrepo/myapp:sha256-<digest>

# Sign with explicit key
cosign generate-key-pair
cosign sign --key cosign.key myrepo/myapp:latest

# Verify
cosign verify --key cosign.pub myrepo/myapp:latest

# Generate SBOM
syft myrepo/myapp:latest -o spdx-json > sbom.spdx.json
# or
trivy image --format cyclonedx --output sbom.json myrepo/myapp:latest

# Attest SBOM to image
cosign attest --predicate sbom.spdx.json --type spdx myrepo/myapp:latest
```

**Admission enforcement (Kyverno):**
```yaml
apiVersion: kyverno.io/v1
kind: ClusterPolicy
metadata:
  name: verify-image-signature
spec:
  validationFailureAction: Enforce
  rules:
  - name: check-image-signature
    match:
      resources:
        kinds: [Pod]
    verifyImages:
    - imageReferences: ["myrepo/myapp:*"]
      attestors:
      - entries:
        - keys:
            publicKeys: |-
              -----BEGIN PUBLIC KEY-----
              ...
              -----END PUBLIC KEY-----
```

***

## 13. Container Lifecycle

```
              docker create
                    │
                    ▼
               [Created]
                    │
              docker start
                    │
                    ▼
               [Running] ──── docker pause ──→ [Paused]
                    │                               │
                    │         docker unpause ────────┘
                    │
             ┌──────┴──────┐
        SIGTERM (stop)    SIGKILL (kill)
             │                    │
             ▼                    │
          [Stopping]              │
             │                   │
             └─────────┬─────────┘
                       │
                  [Exited/Dead]
                       │
                  docker rm
                       │
                    [Gone]
```

**Restart policies:**

| Policy | Behavior |
|--------|----------|
| `no` | Never restart (default) |
| `on-failure[:N]` | Restart if exit code non-zero, up to N times |
| `always` | Always restart, including on daemon start |
| `unless-stopped` | Always restart, except if explicitly stopped |

```bash
docker run --restart unless-stopped --name web nginx
docker update --restart on-failure:3 mycontainer
```

**Signal handling best practices:**
- Container PID 1 must handle SIGTERM for graceful shutdown
- Use `exec` form of CMD/ENTRYPOINT to avoid shell wrapper that doesn't forward signals
- Add `tini` or `dumb-init` as PID 1 for proper zombie reaping

```dockerfile
# tini as PID 1 — handles signals and zombie reaping
FROM ubuntu:22.04
RUN apt-get install -y tini
ENTRYPOINT ["tini", "--"]
CMD ["myapp"]
```

***

## 14. BuildKit Internals

BuildKit is Docker's next-generation build backend (default since Docker 23.0).

### Architecture

```
docker build (client)
    │
    │ Frontends (Dockerfile parser, HCL, etc.)
    │
    ▼
BuildKit daemon (buildkitd)
    │
    ├── LLB (Low-Level Build) graph solver
    │     - Parallel execution of independent steps
    │     - Content-addressed cache
    │
    ├── Snapshotter (overlay2)
    │
    ├── Cache manager
    │     - Local cache
    │     - Registry cache
    │     - GitHub Actions cache
    │
    └── Workers (runc, containerd)
```

LLB (Low-Level Build) is a DAG of operations. The solver executes the DAG with maximum parallelism — independent build stages execute concurrently.

### Key features

**Parallel stage execution:**
```dockerfile
FROM node:20 AS frontend-builder
RUN npm install && npm run build

FROM python:3.12 AS backend-builder     # runs in parallel with frontend-builder
RUN pip install -r requirements.txt

FROM nginx:alpine AS final
COPY --from=frontend-builder /app/dist /usr/share/nginx/html
COPY --from=backend-builder /app/api /api
```

**Cache mounts (persistent package caches):**
```dockerfile
# apt cache persists between builds — no re-download
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    apt-get update && apt-get install -y curl

# pip cache
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# Go module cache
RUN --mount=type=cache,target=/root/go/pkg/mod \
    --mount=type=cache,target=/root/.cache/go-build \
    go build -o /bin/app .

# npm cache
RUN --mount=type=cache,target=/root/.npm \
    npm ci
```

**Secret mounts (zero-trace secrets):**
```dockerfile
RUN --mount=type=secret,id=npmrc,target=/root/.npmrc \
    npm install --ignore-scripts
```
```bash
docker build --secret id=npmrc,src=$HOME/.npmrc .
# Secret never appears in any image layer
```

**SSH mounts (private Git repos):**
```dockerfile
RUN --mount=type=ssh \
    git clone git@github.com:myorg/private-repo.git
```
```bash
docker build --ssh default .
```

### buildx (multi-platform builds)

```bash
# Create a builder with multi-platform support
docker buildx create --name multiarch --driver docker-container --use
docker buildx inspect --bootstrap

# Build for multiple platforms and push
docker buildx build \
  --platform linux/amd64,linux/arm64,linux/arm/v7 \
  --push \
  -t myrepo/myapp:latest .

# Build and load locally (single platform only)
docker buildx build --load --platform linux/amd64 -t myapp:local .
```

**Platform emulation** uses QEMU registered via `binfmt_misc`:
```bash
docker run --privileged --rm tonistiigi/binfmt --install all
```
