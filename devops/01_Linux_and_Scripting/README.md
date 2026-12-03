---
module: "DevOps"
topic: "Linux and Shell Scripting"
subtopic: "Module overview"
prerequisites: []
difficulty: "beginner"
tags: [linux, bash, scripting, processes, filesystem, systemd, debugging]
status: "unread"
---

# Linux and Shell Scripting

Linux is the substrate that every DevOps tool runs on. Containers are Linux namespaces and cgroups in disguise; Kubernetes nodes are Linux hosts; CI runners execute shell inside Linux processes. Understanding the kernel's view of the world — filesystems, processes, signals, permissions, and syscalls — means debugging outages from first principles rather than guessing error strings in the dark.

```mermaid
flowchart TD
    A["User Space Process"] -->|"syscall (read / write / fork)"| B["Linux Kernel"]
    B --> C["VFS & File Subsystem"]
    B --> D["Process Scheduler & Signals"]
    B --> E["Network Stack"]
    C --> F["/proc, /sys, /dev"]
    D --> G["cgroups + Namespaces"]
    G --> H["Container Isolation"]
```

## 1. The Problem & Intuition

The classic senior DevOps outage looks deceptive from a dashboard: a container stops abruptly without an application error log, a cron job silently exits cleanly even though downstream tables stayed empty, or `cp` throws `"No space left on device"` while monitoring swears disk usage is only `52%`.

Every one of those surprises occurs when engineers treat Linux as an opaque box. Inside the kernel, processes obey strict contracts around **PID 1 signal handling**, **memory cgroup OOM scoring**, **inode metadata tables**, and **open deleted file descriptors**. Mastering those contracts cuts median outage triage from hours to minutes.

## 2. First-Principles Mechanics

- **The kernel & `/proc` API:** Every file read, network packet, or process spawn crosses the syscall boundary (`open()`, `fork()`, `socket()`). Nearly everything is exposed as a file: `/dev` abstracts devices while `/proc/<pid>/` and `/sys/fs/cgroup/` expose live kernel counters and tunables directly.
- **Process lifecycle & PID 1:** Processes inherit file descriptors and environment variables from parents. When a parent exits without calling `wait()`, the child turns into a zombie (`Z` state) until adopted and reaped by **PID 1**. Inside containers, wrapping your binary in `/bin/sh -c "myapp"` instead of `exec myapp` leaves `sh` as PID 1, which often swallows `SIGTERM` during rolling updates until Kubernetes forcibly sends `SIGKILL` (`exit 137`).
- **Filesystem metadata vs blocks:** An ext4/xfs volume stores two distinct pools — **data blocks** (`df -h`) and fixed **inode slots** (`df -i`). Moreover, unlinking an open file (`rm app.log` while a daemon holds an FD) deletes its directory pointer immediately while holding its disk blocks allocated until the FD closes.
- **Bash safety flags:** `set -euo pipefail` converts silent script drift into explicit failure: `-e` aborts on non-zero return codes, `-u` errors on undefined variables, and `-o pipefail` fails pipelines if *any* left-hand command fails (`cmd1 | cmd2`).

| Concept | Naive Assumption | Kernel Reality | Primary Diagnostic |
|---|---|---|---|
| **Disk capacity** | Free GB (`df -h`) guarantees writes | Fixed inode count OR open deleted FDs also exhaust writes | `df -i` and `lsof +L1` |
| **Container shutdown** | `SIGTERM` stops app cleanly | Shell wrapper as PID 1 ignores signals until grace period `SIGKILL` | `exec` entrypoint or `tini` |
| **Memory limit** | JVM/app sees container memory automatically | Old runtimes read host RAM; exceeding cgroup ceiling triggers kernel OOMKill | `cat /sys/fs/cgroup/memory.*` |
| **Pipe status** | Pipeline exit code reflects errors | Without `pipefail`, only the rightmost command exit code counts | `set -euo pipefail` |

## 3. Worked Numerical / Trace Example

Trace a real **`"No space left on device"` false-positive** on a `100 GB` `/var` volume:
1. Telemetry reports `df -h /var` = `64 GB used / 100 GB (64%)`. App still fails writes with `ENOSPC`.
2. Check inode allocation with `df -i /var`:
   - `100 GB` ext4 default (`1 inode per 16 KiB` = ~`6,553,600` inodes total).
   - A buggy cron loop wrote **5,200,000 tiny 200-byte session lock files** (`1.04 GB` data blocks) plus system files = **100% IUse (`6,553,600 / 6,553,600`)**.
   - Even with `36 GB` free blocks remaining, zero new files can be allocated until tiny stale files are purged (`find /var/tmp/sess -type f -mtime +1 -delete`).
3. Alternatively, if `df -i` sits at `15%` while `df -h` reads `100%` yet `du -sh /var/*` sums only `41 GB`, a process still holds an open FD on a rotated/unlinked `59 GB` log (`lsof +L1 /var` pinpoints the exact PID holding deleted blocks; graceful reload releases the FD immediately).

## 4. Minimal Configuration Pattern

Idempotent, fail-fast Bash automation script pattern:

```bash
#!/usr/bin/env bash
set -euo pipefail  # Fail on non-zero exit, unset variables, and left-hand pipe failures

LOGFILE="/var/log/setup.log"

log() {
  echo "[$(date -Iseconds)] $*" | tee -a "$LOGFILE"
}

install_package() {
  local pkg="$1"
  if dpkg -s "$pkg" &>/dev/null; then
    log "$pkg already installed, skipping"
    return 0
  fi
  log "Installing $pkg..."
  apt-get update -qq && apt-get install -y --no-install-recommends "$pkg"
}

install_package curl
install_package jq
```

First-5-minutes Linux host triage commands:

```bash
uptime && vmstat 1 3              # Load average vs runnable/blocked (iowait) processes
df -h && df -i                    # Separate data block exhaustion from inode exhaustion
lsof +L1                          # Find deleted files still held open by active PIDs
ss -tulpen                        # Listening TCP/UDP sockets, ports, and owning processes
journalctl -u myservice -n 50 --no-pager
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Silent container `SIGKILL` (`137`)** | Connections drop mid-request during K8s rolling deploy | Shell (`sh -c`) ran as PID 1 and did not forward `SIGTERM` | Use JSON `ENTRYPOINT ["/app"]`, `exec myapp`, or `tini` as init |
| **Inode exhaustion** | `ENOSPC` errors despite tens of GB free in `df -h` | Millions of tiny cache/session files consume all inode slots | `df -i`; prune small-file directories or provision volume with higher inode ratio |
| **Phantom consumed disk space** | `df -h` says 100% full while `du -sh` totals half capacity | Service holds open file descriptor to unlinked log file | `lsof +L1`; send `SIGHUP` (logrotate `copytruncate` / reload) to close FD |
| **Cron script runs empty silently** | Nightly automation misses half its binaries without paging | Minimal non-login `PATH` in cron; errors unlogged without `set -e` | Use absolute binary paths, `set -euo pipefail`, and capture stderr |
| **High Load Average with low CPU %** | Load reads `18.0` on 4-core host while `%us+%sy < 15%` | Processes stacked in `D` (uninterruptible I/O sleep) waiting on storage/NFS | Verify `wa%` in `top`, inspect device `await` via `iostat -x 1` and `iotop -o` |

*What breaks first in practice:* Unquoted variables (`rm -rf $BUILD_DIR/*`) and missing `pipefail` inside CI scripts — turning a minor missing directory or failed `curl` into catastrophic filesystem bugs or falsely green builds.

## 6. Interview Angles

- **[Easy]** What is a zombie process, how does it form, and why does killing it directly often "not work"?
  - *Answer:* A zombie (`Z`) has already terminated execution, leaving only an entry in the kernel process table holding its exit code until its parent calls `wait()`. Sending `SIGKILL` does nothing to an already-dead process — you must either signal/fix the parent to reap it or restart the parent so PID 1 adopts and reaps the zombie.
- **[Medium]** Explain every flag in `set -euo pipefail` and describe where `-e` can trip engineers up.
  - *Answer:* `-e` exits immediately on non-zero return codes, `-u` aborts on unset variable expansion, and `-o pipefail` propagates failures out of any pipeline stage rather than only the last command. Caveat: `-e` is bypassed inside `if` conditions, `||`/`&&` lists, or command substitutions in older bash versions unless explicitly tested.
- **[Hard]** A 4-core VM shows `Load Average: 14.5`, `%usr: 8%`, `%sys: 4%`, `%wa: 62%`. Walk through your exact live diagnosis.
  - *Answer:* Load average counts both runnable (`R`) and uninterruptible sleep (`D`) tasks, so `14.5` with `12%` CPU utilization plus `62%` iowait pinpoints heavy I/O blocking rather than compute saturation. Next steps: `ps aux | awk '$8 ~ /D/'` to find blocked PIDs; `iostat -xz 1` checking device `%util`, `aqu-sz`, and `await`; `df -Th` and `dmesg -T | tail` to spot NFS hangs or dying EBS/NVMe paths.
- **Cross-questions to expect:** How do cgroup v1/v2 limits interact with `/proc/meminfo` inside containers? How do `SIGKILL` (`9`), `SIGTERM` (`15`), and `SIGHUP` (`1`) differ cleanly?
- **Trap:** Assuming `load average == CPU utilization` — on a 16-core machine a CPU-only load of `4.0` is only `25%` utilized, whereas on a 2-core VM blocked on NFS, `load = 12.0` means total stall.

## 7. Takeaways & Connections

- Always separate **kernel metadata vs data** (`df -i` vs `df -h`, `lsof +L1` for deleted FDs) and **compute vs I/O blocking** (`%usr` vs `%wa` in `load average`).
- Guard every production shell step with `exec` PID-1 hygiene and `set -euo pipefail`.
- **Deepen:** [Shell scripting notes](notes/shell-scripting.md) · [Processes and memory](notes/processes-and-memory.md) · [Advanced Linux internals](notes/advanced-linux.md) · [Interview Q&A](interview.md)
- **Next module:** [02 — Networking for DevOps](../02_Networking/README.md)
