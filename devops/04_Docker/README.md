---
module: "DevOps"
topic: "Docker and Containers"
subtopic: "Module overview"
prerequisites: ["../03_Git_and_Version_Control/README.md"]
difficulty: "beginner"
tags: [docker, containers, dockerfile, networking, security, overlay2, buildkit, multi-stage]
status: "unread"
---

# Docker and Containers

Containers are ordinary Linux processes wrapped in kernel isolation, not lightweight virtual machines. Three Linux primitives build that illusion: **namespaces** (what a process can see), **cgroups** (how much CPU/memory it can consume), and **OverlayFS union mounts** (immutable image layers stacked beneath one thin copy-on-write layer). Understanding those mechanics immediately explains PID 1 signal failures, exit code `137` OOMKills, and Dockerfile cache busting.

```mermaid
flowchart TD
    A["Dockerfile Instructions"] -->|"docker build (BuildKit)"| B["Immutable Read-Only Image Layers"]
    B --> C["Layer 0: Distroless Base"]
    C --> D["Layer 1: Pinned Deps"]
    D --> E["Layer 2: Compiled Binary"]
    E --> F["Writable Container Layer (CoW)"]
    F --> G["Running Process (PID 1)"]
    G --> H["Namespaces: pid, net, mnt, uts, ipc"]
    G --> I["Cgroups: cpu.max & memory.max"]
```

## 1. The Problem & Intuition

Container failures look baffling when treated as VM errors: an application crashes on startup with zero log line (`exit 137`), CI image builds take 14 minutes after changing a one-line typo in `main.go`, or an image shipped to production carries `gcc`, `curl`, and root shell access waiting for a single RCE exploit. All three trace directly to misunderstanding **overlay layer caching**, **multi-stage trimming**, **PID 1 signal forwarding**, and **cgroup enforcement**.

## 2. First-Principles Mechanics

- **Namespaces create isolated views:** Each container typically isolates `pid` (its own PID 1), `net` (loopback + `veth` pair bridged to `docker0` / CNI), `mnt` (chroot-like root filesystem), `uts` (hostname), and `ipc` — optionally `user` namespace for rootless UID remapping. Because containers share the host Linux kernel, dangerous capabilities (e.g., `CAP_SYS_ADMIN`, mounting `/var/run/docker.sock`) break out to host root cleanly.
- **Cgroups enforce accounting & OOMKill:** Setting `--memory 256m` writes `268435456` into `memory.max` (`cgroup v2`). Exceeding that limit triggers the kernel's cgroup OOM killer, sending immediate `SIGKILL` (`exit code = 128 + 9 = 137`) without triggering graceful cleanup. CPU `--cpus 0.5` enforces CFS quota slices (`50 ms` out of every `100 ms` period) — throttling bursts without killing the pod.
- **Overlay2 copy-on-write layers:** Every Dockerfile `FROM`, `RUN`, and `COPY` adds a read-only diff cached by instruction hash plus upstream layer digest. Invalidating step $N$ cascades cache misses through steps $N+1 \dots k$. Likewise, deleting a 500 MB SDK in a *later* `RUN` instruction leaves those 500 MB permanently baked inside the earlier layer!
- **Shell vs. Exec `ENTRYPOINT`:** Using shell syntax (`ENTRYPOINT /server`) wraps your app under `/bin/sh -c`, trapping `SIGTERM` inside the shell instead of reaching PID 1. Always use exec array syntax (`ENTRYPOINT ["/server"]`).

| Mechanism | Container Role | Common Misconception | Real Impact |
|---|---|---|---|
| **Namespaces (`pid/net/mnt`)** | Process isolation view | "Secure VM sandbox" | Shares host kernel; never mount `docker.sock` into untrusted workloads |
| **Cgroups (`memory.max/cpu.max`)** | Hard resource caps | "App uses host swap safely" | Hitting memory limit emits immediate uncatchable `SIGKILL` (`137`) |
| **Overlay2 layers** | Cached immutable diffs | "Subsequent `RUN rm` shrinks image" | Only deletions inside the *same* `RUN` or multi-stage `COPY --from` reduce size |
| **User-defined bridge network** | Built-in container DNS | "Default `docker0` resolves service names" | Only custom bridge networks (`docker network create`) provide embedded DNS |

## 3. Worked Numerical / Trace Example

Trace **image size and CI rebuild speed** comparing a naive Python/Go Dockerfile vs a layered multi-stage Dockerfile (`source edit = 1 KB change`):
- **Naive single-stage (`FROM golang:1.22` + `COPY . .` + `RUN go mod download && go build`):**
  - Final image size: **`940 MB`** (compiler toolchain + apt caches + Go source ship to prod).
  - Every 1-line edit in `handler.go` invalidates `COPY . .`, busting `go mod download` downstream and forcing `190 MB` of dependency redownload + `110s` CI rebuild every commit.
- **Ordered multi-stage (`COPY go.mod go.sum` $\to$ `RUN go mod download` $\to$ `COPY . .` $\to$ `FROM gcr.io/distroless/static-debian12`):**
  - Final runtime image: **`18 MB`** (**98% smaller**, zero package manager or shell attack surface).
  - Code-only commits hit cached dependency layers cleanly, cutting incremental CI build time from `110s` down to **`6s`**.

## 4. Minimal Configuration Pattern

Hardened multi-stage Dockerfile with BuildKit layer hygiene, non-root `USER`, and `exec` PID-1 entrypoint:

```dockerfile
# syntax=docker/dockerfile:1
FROM golang:1.22-alpine AS builder
WORKDIR /app

# Cache dependencies cleanly before copying volatile application code
COPY go.mod go.sum ./
RUN --mount=type=cache,target=/go/pkg/mod go mod download

COPY . .
RUN CGO_ENABLED=0 GOOS=linux go build -ldflags="-s -w" -o /out/server ./cmd/server

# Final runtime contains static binary only (no shell, no package manager)
FROM gcr.io/distroless/static-debian12:nonroot
USER 65532:65532
COPY --from=builder /out/server /server
EXPOSE 8080
ENTRYPOINT ["/server"]
```

Runtime least-privilege verification flags:

```bash
DOCKER_BUILDKIT=1 docker build -t myapp:v1.2.3 .
docker run -d --name myapp \
  --memory 256m --memory-swap 256m --cpus 0.5 \
  --read-only --tmpfs /tmp:size=64m \
  --cap-drop ALL --security-opt no-new-privileges:true \
  -p 8080:8080 myapp:v1.2.3
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Exit code `137` (`OOMKilled`)** | Container dies abruptly under peak payload | Process breached cgroup `memory.max` (128 + `SIGKILL` = 137) | Inspect `docker inspect \| jq '.[0].State.OOMKilled'`; raise limit or fix allocation leak |
| **Graceful shutdown ignored** | 30-second stall before `SIGKILL` on rolling restart | Shell-form `CMD my-app` leaves `sh` as PID 1 blocking `SIGTERM` | Switch to JSON exec array `ENTRYPOINT ["/app"]` or wrap with `tini` |
| **Bloated GB image despite `rm -rf`** | Image weighs 1.4 GB with dev compilers removed in step 4 | Deleted bytes remain preserved in lower Overlay2 layer | Collapse cleanup inside same `RUN` or copy only compiled binary via multi-stage build |
| **CPU throttling jitter** | Tail latency spikes while overall node CPU looks low | Tight `--cpus` CFS quota exhausted early in each 100 ms window | Inspect `nr_throttled` in `/sys/fs/cgroup/cpu.stat`; relax CPU limits or tune worker threads |
| **Root container breakout risk** | Malicious library reads host secrets / mutates host Docker | Running as UID `0` or mounting `/var/run/docker.sock` | Enforce `USER nonroot`, `--cap-drop ALL`, read-only rootfs, rootless daemon |

*What breaks first in practice:* Leaving `COPY . .` above dependency installation (`pip install` / `npm ci`) — invalidating dependency cache on every whitespace change and quadrupling CI build minutes.

## 6. Interview Angles

- **[Easy]** Differentiate a Docker image from a running container, and explain how namespaces and cgroups cooperate.
  - *Answer:* An image is an immutable stack of read-only Overlay2 layers plus JSON runtime config. A container adds one writable copy-on-write layer atop that image and launches a process constrained by Linux **namespaces** (private PID, network stack, mount tree) and **cgroups** (enforced CPU shares/quotas and memory ceiling).
- **[Medium]** Why does `docker run` allow two containers on a user-defined bridge (`docker network create appnet`) to resolve each other by service name while default `docker0` fails?
  - *Answer:* User-defined bridge networks wire Docker's embedded DNS server (`127.0.0.11`) into container `/etc/resolv.conf` plus provide automatic network isolation per subnet. The legacy default `docker0` bridge intentionally disables dynamic service name resolution for backward compatibility and requires deprecated `--link` hacks.
- **[Hard]** A Go/Java microservice suffers intermittent `300 ms` latency spikes inside Docker even though average CPU stays below `20%` in `docker stats`. What kernel mechanism do you inspect?
  - *Answer:* Inspect **cgroup CFS CPU throttling** (`cat /sys/fs/cgroup/cpu.stat` checking `nr_throttled` and `throttled_usec`). Suppose a `--cpus 0.5` cap enforces a `50 ms` quota per `100 ms` period across an 8-thread runtime: all 8 threads run simultaneously for `6.25 ms`, exhaust the full `100 ms` quota immediately, and get frozen by the kernel for the remaining **`93.75 ms`**! Align runtime thread pools (`GOMAXPROCS`) or raise/remove overly tight CPU limits while keeping CPU requests accurate.
- **Cross-questions to expect:** How do `containerd` and `runc` relate to Docker today (`OCI image & runtime specs`)? Why is `distroless` safer than `alpine` beyond image size (`CVE surface & missing shell`)?
- **Trap:** Putting `RUN rm -rf /var/cache/apt` in a separate `RUN` layer thinking it shrinks the final image — it actually hides metadata whiteouts while keeping the original cached bytes inside the prior layer.

## 7. Takeaways & Connections

- Put least-frequently changing instructions (`FROM`, dependency manifests) at the top of Dockerfiles and compile into minimal **`distroless` multi-stage runtimes** running as non-root with `exec` PID-1 entrypoints.
- Separate **cgroup memory kills (`137`)** from **CFS CPU quota throttling (`cpu.stat`)** when tuning container resources.
- **Deepen:** [Container runtimes & security](notes/container-runtimes-and-security.md) · [Dockerfile best practices](notes/dockerfile-best-practices.md) · [Docker networking internals](notes/docker-networking-internals.md) · [Interview Q&A](interview.md)
- **Next module:** [05 — Kubernetes Orchestration](../05_Kubernetes/README.md)
