---
module: "DevOps"
topic: "DevOps Flashcards"
subtopic: "Active-recall Q&A cards across all 19 DevOps, SRE, Cloud & MLOps modules"
prerequisites: []
difficulty: "intermediate"
tags: ["flashcards", "active-recall", "interview-prep", "devops", "sre", "mlops"]
status: "unread"
---

# DevOps Flashcards: Active Recall

90 active-recall Q&A flashcards spanning all 19 handbook modules (`01_Linux_and_Scripting` through `19_Kong`) with collapsible answers and verified relative lesson links.

---

## Domain 1: Linux, Networking & Git (`01`–`03`)

<details>
<summary><b>Q1: Why can <code>ENOSPC</code> ("No space left on device") occur when <code>df -h</code> shows 35% free blocks?</b></summary>
<br>
<b>Answer:</b> Either (1) <b>inode exhaustion</b> (<code>df -i</code> at 100% due to millions of tiny files consuming fixed metadata slots) or (2) <b>deleted open file descriptors</b> (<code>lsof +L1</code> shows an active daemon still holding an FD to an unlinked log file whose disk blocks cannot reclaim until reload/close).
<br>🔗 <i>Related Module:</i> [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)
</details>

<details>
<summary><b>Q2: What goes wrong when a container launches with shell-form <code>CMD my-server</code> instead of exec form?</b></summary>
<br>
<b>Answer:</b> <code>/bin/sh -c</code> takes PID 1 and often swallows <code>SIGTERM</code> during Kubernetes termination, delaying graceful drain until kubelet sends uncatchable <code>SIGKILL</code> (exit code <code>137</code>). Use JSON exec form <code>ENTRYPOINT ["/my-server"]</code>, <code>exec</code> in wrapper scripts, or <code>tini</code>.
<br>🔗 <i>Related Module:</i> [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)
</details>

<details>
<summary><b>Q3: What is the difference between a zombie (<code>Z</code>) process and uninterruptible sleep (<code>D</code>) in Linux?</b></summary>
<br>
<b>Answer:</b> A <b>zombie</b> has already exited, holding only a PID slot until its parent calls <code>wait()</code> (cannot be killed by <code>SIGKILL</code>). A <b><code>D</code>-state process</b> is blocked mid-kernel syscall waiting on slow disk/NFS I/O, inflating system <b>Load Average</b> despite low CPU%.
<br>🔗 <i>Related Module:</i> [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)
</details>

<details>
<summary><b>Q4: Explain every single flag inside <code>set -euo pipefail</code>.</b></summary>
<br>
<b>Answer:</b> <code>-e</code> exits immediately on non-zero command failure; <code>-u</code> errors when expanding unset variables; <code>-o pipefail</code> returns failure if <i>any</i> stage in a pipeline fails rather than only checking the rightmost command.
<br>🔗 <i>Related Module:</i> [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)
</details>

<details>
<summary><b>Q5: Why does <code>vmstat</code> or <code>top</code> sometimes show Load Average = 16 alongside only 10% CPU usage?</b></summary>
<br>
<b>Answer:</b> Linux Load Average counts both runnable CPU tasks <i>and</i> uninterruptible I/O sleep (<code>D</code>) tasks. High load + high <code>%wa</code> + low <code>%us</code> pinpoints saturated storage or hanging NFS mounts rather than CPU compute limits; confirm via <code>iostat -xz 1</code>.
<br>🔗 <i>Related Module:</i> [01 — Linux and Shell Scripting](01_Linux_and_Scripting/README.md)
</details>

<details>
<summary><b>Q6: Contrast <code>Connection Refused (ECONNREFUSED)</code> vs <code>Connection Timed Out (ETIMEDOUT)</code> at packet level.</b></summary>
<br>
<b>Answer:</b> <b>Refused</b> means SYN reached the host IP and the kernel replied with TCP <code>RST</code> because no socket is listening on that port (check port / crashed app). <b>Timed out</b> means silent packet drop (Security Group, stateless NACL, <code>NetworkPolicy</code>, or missing route).
<br>🔗 <i>Related Module:</i> [02 — Networking](02_Networking/README.md)
</details>

<details>
<summary><b>Q7: Why does Kubernetes default <code>ndots:5</code> trigger external DNS latency & CoreDNS overload?</b></summary>
<br>
<b>Answer:</b> Any domain with fewer than 5 dots (like <code>api.stripe.com</code>) searches all cluster suffixes first (<code>.ns.svc.cluster.local</code>, <code>.svc.cluster.local</code>, <code>.cluster.local</code>) for both A and AAAA records—multiplying external lookups 6–8x unless trailing-dot FQDNs, <code>ndots:2</code>, or NodeLocal DNSCache are used.
<br>🔗 <i>Related Module:</i> [02 — Networking](02_Networking/README.md)
</details>

<details>
<summary><b>Q8: Compare AWS Security Groups vs Network ACLs on return traffic handling.</b></summary>
<br>
<b>Answer:</b> <b>Security Groups</b> operate statefully on ENIs—allowing inbound port <code>443</code> automatically permits response packets out. <b>NACLs</b> are stateless subnet boundaries requiring explicit allow rules for both inbound destination ports and outbound ephemeral ports (<code>1024–65535</code>).
<br>🔗 <i>Related Module:</i> [02 — Networking](02_Networking/README.md)
</details>

<details>
<summary><b>Q9: Why do long-lived pooled HTTP/SQL connections suddenly hit <code>connection reset by peer</code> behind AWS NLB?</b></summary>
<br>
<b>Answer:</b> Cloud L4 gateways expire silent idle flow mappings (NLB fixed <code>350s</code> idle timeout) without sending FIN/RST until a later packet arrives on the dead tuple. Fix via OS TCP keepalives or setting client pool idle TTL cleanly below <code>300s</code>.
<br>🔗 <i>Related Module:</i> [02 — Networking](02_Networking/README.md)
</details>

<details>
<summary><b>Q10: How many usable IP addresses exist in an AWS or Azure <code>/24</code> vs <code>/22</code> subnet?</b></summary>
<br>
<b>Answer:</b> Both AWS and Azure reserve <b>5</b> IPs per subnet: a <code>/24</code> yields <code>256 - 5 = 251</code> usable IPs, whereas a <code>/22</code> yields <code>1024 - 5 = 1,019</code> usable IPs (critical when planning VPC-native CNI pod IPs plus upgrade node surge).
<br>🔗 <i>Related Module:</i> [02 — Networking](02_Networking/README.md)
</details>

<details>
<summary><b>Q11: Why is <code>git revert &lt;sha&gt;</code> strictly preferred over <code>git reset</code> on <code>main</code>?</b></summary>
<br>
<b>Answer:</b> <code>git reset</code> rewrites shared branch ancestry backward, breaking teammates' local repos and protected branches. <code>git revert</code> appends a new inverse commit preserving immutable public audit history.
<br>🔗 <i>Related Module:</i> [03 — Git and Version Control](03_Git_and_Version_Control/README.md)
</details>

<details>
<summary><b>Q12: Why does deleting an accidentally committed API key in a new commit fail to secure the repository?</b></summary>
<br>
<b>Answer:</b> Git content-addresses immutable <b>blobs</b> inside historical commits/trees; deleting the file only alters the latest tree snapshot while leaving the credential accessible in history. You must <b>rotate the credential upstream first</b> and rewrite history via <code>git filter-repo</code>.
<br>🔗 <i>Related Module:</i> [03 — Git and Version Control](03_Git_and_Version_Control/README.md)
</details>

<details>
<summary><b>Q13: Why prefer <code>git push --force-with-lease</code> over <code>--force</code> after rebasing a PR branch?</b></summary>
<br>
<b>Answer:</b> <code>--force-with-lease</code> refuses the overwrite if anyone else pushed new commits to the remote branch since your last fetch, preventing silent clobbering of colleagues' work.
<br>🔗 <i>Related Module:</i> [03 — Git and Version Control](03_Git_and_Version_Control/README.md)
</details>

<details>
<summary><b>Q14: How many test runs does <code>git bisect</code> need across 4,096 commits to isolate a regression?</b></summary>
<br>
<b>Answer:</b> Binary search inspects the midpoint commit recursively in $\log_2(4096) = \mathbf{12}$ checks maximum instead of 4,096 linear steps.
<br>🔗 <i>Related Module:</i> [03 — Git and Version Control](03_Git_and_Version_Control/README.md)
</details>

---

## Domain 2: Containers, Kubernetes, Helm & Kong (`04`–`05`, `18`–`19`)

<details>
<summary><b>Q15: Distinguish Linux Namespaces from Cgroups in container runtime execution.</b></summary>
<br>
<b>Answer:</b> <b>Namespaces</b> control visibility isolation (<code>pid</code>, <code>net</code>, <code>mnt</code>, <code>uts</code>, <code>ipc</code>, <code>user</code>), giving each container its own network stack and PID 1 view. <b>Cgroups</b> limit and account hardware resource budgets (CPU CFS quota, memory ceiling causing exit <code>137</code> on OOM).
<br>🔗 <i>Related Module:</i> [04 — Docker](04_Docker/README.md)
</details>

<details>
<summary><b>Q16: Why does placing <code>COPY . .</code> before <code>RUN pip install</code> wreck CI caching?</b></summary>
<br>
<b>Answer:</b> Docker invalidates build cache downstream of the first changed layer. Editing a single source byte invalidates <code>COPY . .</code>, breaking cache reuse for heavy dependency downloads below it—always copy lockfiles and install dependencies <i>before</i> copying source files.
<br>
🔗 <i>Related Module:</i> [04 — Docker](04_Docker/README.md)
</details>

<details>
<summary><b>Q17: Why doesn't a subsequent <code>RUN rm -rf /build-cache</code> shrink the image built in an earlier <code>RUN</code>?</b></summary>
<br>
<b>Answer:</b> Overlay2 image layers are append-only immutable diffs; deleting files in layer N+1 writes a whiteout marker hiding them at mount time while keeping the original bytes inside layer N. Either clean up within the <i>same</i> <code>RUN</code> or copy artifacts into a fresh <b>multi-stage runtime</b> (<code>distroless</code>).
<br>
🔗 <i>Related Module:</i> [04 — Docker](04_Docker/README.md)
</details>

<details>
<summary><b>Q18: Why can multi-threaded apps stall with high latency inside Docker when average CPU stays at 20%?</b></summary>
<br>
<b>Answer:</b> <b>Cgroup CFS CPU throttling</b>: if 8 threads exhaust a strict <code>50ms</code> per-100ms quota within <code>6ms</code>, the kernel freezes the container for the remaining <code>94ms</code>—check <code>nr_throttled</code> in <code>cpu.stat</code> and align threads or relax CPU limits.
<br>
🔗 <i>Related Module:</i> [04 — Docker](04_Docker/README.md)
</details>

<details>
<summary><b>Q19: Why do two containers resolve each other by service name on a custom Docker bridge network but fail on default <code>docker0</code>?</b></summary>
<br>
<b>Answer:</b> User-defined bridge networks wire Docker's embedded DNS resolver (<code>127.0.0.11</code>) automatically across containers; the legacy default <code>docker0</code> bridge disables container-name DNS for backward compatibility.
<br>
🔗 <i>Related Module:</i> [04 — Docker](04_Docker/README.md)
</details>

<details>
<summary><b>Q20: Compare Kubernetes <code>readinessProbe</code>, <code>livenessProbe</code>, and <code>startupProbe</code> cleanly.</b></summary>
<br>
<b>Answer:</b> <b>Startup</b> suppresses other probes until slow initialization finishes; <b>Readiness</b> removes failing pods from Service <code>EndpointSlice</code> load balancing without restarting them; <b>Liveness</b> restarts wedged containers (keep it strictly local—never tie liveness to external DB calls!).
<br>
🔗 <i>Related Module:</i> [05 — Kubernetes](05_Kubernetes/README.md)
</details>

<details>
<summary><b>Q21: Why do Kubernetes rolling deployments still drop brief 502s unless a <code>preStop: sleep</code> hook is added?</b></summary>
<br>
<b>Answer:</b> Deleting a pod fires <code>SIGTERM</code> to the container <i>concurrently</i> with propagating <code>EndpointSlice</code> updates across <code>kube-proxy</code>/Ingress controllers. Sleeping ~5s in <code>preStop</code> keeps listening sockets draining cleanly while old pod IPs flush out of cluster iptables/LB target groups.
<br>
🔗 <i>Related Module:</i> [05 — Kubernetes](05_Kubernetes/README.md)
</details>

<details>
<summary><b>Q22: How are Kubernetes QoS classes determined, and which pods get evicted first on node memory pressure?</b></summary>
<br>
<b>Answer:</b> <b>BestEffort</b> (zero requests/limits set) dies <b>first</b>; <b>Burstable</b> (requests &lt; limits or partial) dies second; <b>Guaranteed</b> (equal non-zero <code>requests == limits</code> on every CPU and RAM field across all containers) dies <b>last</b>.
<br>
🔗 <i>Related Module:</i> [05 — Kubernetes](05_Kubernetes/README.md)
</details>

<details>
<summary><b>Q23: With 4 pods running at 105% CPU utilization against a 60% HPA target, how many replicas does HPA schedule?</b></summary>
<br>
<b>Answer:</b> Using $\lceil \text{current} \times (\text{actual} / \text{target}) \rceil = \lceil 4 \times (105 / 60) \rceil = \lceil 7.0 \rceil = \mathbf{7}$ pods (assuming <code>requests</code> match and change exceeds the 10% tolerance band).
<br>
🔗 <i>Related Module:</i> [05 — Kubernetes](05_Kubernetes/README.md)
</details>

<details>
<summary><b>Q24: What happens in Kubernetes if <code>etcd</code> loses Raft quorum (e.g., 2 of 3 control-plane etcd members crash)?</b></summary>
<br>
<b>Answer:</b> Existing healthy worker pods and <code>kube-proxy</code> rules <b>keep serving data-plane traffic</b> from cached state, while the API server stops accepting writes—freezing HPA scaling, pod rescheduling, Endpoint updates, and <code>kubectl apply</code> until quorum restores or an <code>etcdctl snapshot</code> is recovered.
<br>
🔗 <i>Related Module:</i> [05 — Kubernetes](05_Kubernetes/README.md)
</details>

<details>
<summary><b>Q25: Why does Helm intentionally skip upgrading CRDs inside a chart's <code>crds/</code> directory on <code>helm upgrade</code>?</b></summary>
<br>
<b>Answer:</b> Automatically deleting or mutating a CustomResourceDefinition during a routine chart upgrade could cascade instant deletion of all live Custom Resources cluster-wide. Apply CRD updates intentionally out-of-band or via Server-Side Apply prior to app upgrades.
<br>
🔗 <i>Related Module:</i> [18 — Helm Package Manager](18_Helm/README.md)
</details>

<details>
<summary><b>Q26: How do you recover cleanly when a crashed CI job leaves a Helm release locked in <code>pending-upgrade</code>?</b></summary>
<br>
<b>Answer:</b> Inspect revisions via <code>helm history &lt;release&gt;</code> and run <code>helm rollback &lt;release&gt; &lt;last-good-rev&gt;</code> (clearing the blocked state safely rather than blindly deleting release Secrets out-of-band).
<br>
🔗 <i>Related Module:</i> [18 — Helm Package Manager](18_Helm/README.md)
</details>

<details>
<summary><b>Q27: Why do Helm templates using <code>lookup()</code> behave differently under ArgoCD than CLI <code>helm upgrade</code>?</b></summary>
<br>
<b>Answer:</b> ArgoCD runs offline <code>helm template</code> inside its repo-server without live API access to cluster state, causing <code>lookup()</code> calls to return empty dictionaries cleanly. Avoid cluster queries or random secret generators inside GitOps-synced charts.
<br>
🔗 <i>Related Module:</i> [18 — Helm Package Manager](18_Helm/README.md)
</details>

<details>
<summary><b>Q28: What prevents re-running a Helm pre-upgrade database migration hook from failing on the second deployment?</b></summary>
<br>
<b>Answer:</b> Adding <code>"helm.sh/hook-delete-policy": before-hook-creation,hook-succeeded</code> cleanly removes the prior immutable Kubernetes <code>Job</code> object before creating the new migration Job.
<br>
🔗 <i>Related Module:</i> [18 — Helm Package Manager](18_Helm/README.md)
</details>

<details>
<summary><b>Q29: Why does leaving <code>policy: local</code> on Kong's rate-limiting plugin silently multiply quotas across replicas?</b></summary>
<br>
<b>Answer:</b> Each Kong proxy pod enforces the quota independently inside local memory rather than syncing atomically—5 pods allow $5\times$ traffic through before hitting <code>429</code>. Use <code>policy: redis</code> with <code>fault_tolerant: true</code> and low timeouts in production.
<br>
🔗 <i>Related Module:</i> [19 — Kong API Gateway](19_Kong/README.md)
</details>

<details>
<summary><b>Q30: If both JWT Auth and Rate-Limiting plugins attach to a Kong Route, which runs first regardless of YAML order?</b></summary>
<br>
<b>Answer:</b> <b>JWT Auth</b> executes first because Kong sorts plugin phases strictly by internal integer <b>priority</b> (Authentication ~1450 &gt; Traffic/Rate-Limiting ~910 &gt; Transform &gt; Prometheus Logging ~13), blocking invalid tokens with <code>401</code> before decrementing rate limits.
<br>
🔗 <i>Related Module:</i> [19 — Kong API Gateway](19_Kong/README.md)
</details>

<details>
<summary><b>Q31: What makes Kong Hybrid mode or DB-less KIC superior to Traditional Postgres mode at scale?</b></summary>
<br>
<b>Answer:</b> Data Plane proxy pods hold the full declarative routing/plugin config snapshot directly in RAM with zero runtime database dependency—surviving Control Plane restarts cleanly while supporting declarative GitOps PR workflows.
<br>
🔗 <i>Related Module:</i> [19 — Kong API Gateway](19_Kong/README.md)
</details>

<details>
<summary><b>Q32: What single Kong misconfiguration instantly exposes routing control and consumer keys externally?</b></summary>
<br>
<b>Answer:</b> Exposing Kong's unauthenticated <b>Admin API (<code>:8001</code>)</b> beyond internal loopback/control networks—always bind it privately behind mTLS/RBAC or disable writes via DB-less / Hybrid KIC.
<br>
🔗 <i>Related Module:</i> [19 — Kong API Gateway](19_Kong/README.md)
</details>

---

## Domain 3: CI/CD & GitOps (`06`–`09`)

<details>
<summary><b>Q33: Why must a production Jenkins Controller set <code>numExecutors: 0</code>?</b></summary>
<br>
<b>Answer:</b> Running builds directly inside the controller lets repository scripts read controller secrets inside <code>JENKINS_HOME</code> and exhaust controller JVM memory—offload every step to isolated ephemeral Kubernetes or VM build agents.
<br>
🔗 <i>Related Module:</i> [06 — Jenkins CI/CD](06_Jenkins/README.md)
</details>

<details>
<summary><b>Q34: When does Jenkins throw <code>java.io.NotSerializableException</code> inside a Declarative Groovy pipeline?</b></summary>
<br>
<b>Answer:</b> Because Jenkins CPS serializes pipeline execution state between steps, capturing non-serializable Java objects (like iterators or HTTP clients) across steps crashes unless isolated inside a synchronous <code>@NonCPS</code> helper method.
<br>
🔗 <i>Related Module:</i> [06 — Jenkins CI/CD](06_Jenkins/README.md)
</details>

<details>
<summary><b>Q35: How do JCasC and versioned Shared Libraries cure "snowflake" Jenkins maintenance?</b></summary>
<br>
<b>Answer:</b> <b>JCasC</b> stores controller config declaratively inside git-tracked <code>jenkins.yaml</code> (rebuilding identical controllers fast), while pinned tags on <b>Shared Libraries</b> (<code>@v2.4.1</code>, never mutable <code>@main</code>) standardize build/scan steps across all services without breaking pipelines unannounced.
<br>
🔗 <i>Related Module:</i> [06 — Jenkins CI/CD](06_Jenkins/README.md)
</details>

<details>
<summary><b>Q36: Using Little's Law, how many concurrent CI agent pods are needed for 180 builds/hour averaging 6 minutes each?</b></summary>
<br>
<b>Answer:</b> $\lambda = 180/\text{hr}$, $W = 0.1\,\text{hr} \implies L = \lambda \cdot W = \mathbf{18}$ concurrent agent pods average (size autoscaling burst around ~26 pods for peak headroom).
<br>
🔗 <i>Related Module:</i> [06 — Jenkins CI/CD](06_Jenkins/README.md)
</details>

<details>
<summary><b>Q37: Explain the security trap with <code>pull_request_target</code> in GitHub Actions.</b></summary>
<br>
<b>Answer:</b> Unlike plain <code>pull_request</code> (which sandboxes fork PRs read-only with no secrets), <code>pull_request_target</code> runs inside the privileged base repo context—so checking out and running the fork PR's code exposes production secrets and write tokens cleanly to attackers.
<br>
🔗 <i>Related Module:</i> [07 — GitHub Actions](07_GitHub_Actions/README.md)
</details>

<details>
<summary><b>Q38: Why pin third-party GitHub Actions to 40-character commit SHAs instead of <code>@v4</code> tags?</b></summary>
<br>
<b>Answer:</b> Git tags are mutable pointers; if an upstream maintainer account or CI token gets hijacked and repoints <code>@v4</code> to malicious code, every caller runs it silently. Full commit SHAs are immutable and auditable via Dependabot.
<br>
🔗 <i>Related Module:</i> [07 — GitHub Actions](07_GitHub_Actions/README.md)
</details>

<details>
<summary><b>Q39: Trace how GitHub Actions OIDC replaces static <code>AWS_ACCESS_KEY_ID</code> secrets completely.</b></summary>
<br>
<b>Answer:</b> With <code>id-token: write</code>, GitHub issues a short-lived signed JWT claiming exact <code>repo</code>, <code>ref</code>, and <code>environment</code>; AWS IAM validates the signature via GitHub's JWKS and returns 15-minute scoped STS tokens via <code>AssumeRoleWithWebIdentity</code> only if claims match.
<br>
🔗 <i>Related Module:</i> [07 — GitHub Actions](07_GitHub_Actions/README.md)
</details>

<details>
<summary><b>Q40: How does direct <code>${{ github.event.pull_request.title }}</code> inside a <code>run:</code> step create RCE?</b></summary>
<br>
<b>Answer:</b> GitHub substitutes expression templates before passing text to bash, so attacker-supplied PR titles containing shell quotes/subshells execute arbitrary shell commands—always pass event fields through quoted <code>env:</code> variables instead.
<br>
🔗 <i>Related Module:</i> [07 — GitHub Actions](07_GitHub_Actions/README.md)
</details>

<details>
<summary><b>Q41: Why do persistent self-hosted CI runners pose a cross-job supply-chain hazard on multi-repo orgs?</b></summary>
<br>
<b>Answer:</b> Leftover caches, env vars, or host malware dropped by Job A persist on disk and can capture secrets or alter binaries during subsequent Job B—use ephemeral container/VM runners via Actions Runner Controller (ARC) where one pod handles strictly one job.
<br>
🔗 <i>Related Module:</i> [07 — GitHub Actions](07_GitHub_Actions/README.md)
</details>

<details>
<summary><b>Q42: How does GitLab's <code>workflow: rules:</code> stop duplicate branch + merge-request pipelines?</b></summary>
<br>
<b>Answer:</b> Top-level <code>workflow: rules:</code> evaluates mutually exclusive creation conditions (e.g., MR pipeline when <code>$CI_PIPELINE_SOURCE == "merge_request_event"</code>, branch pipeline only on <code>main</code> pushes), blocking GitLab from spawning two identical pipelines on every commit push.
<br>
🔗 <i>Related Module:</i> [08 — GitLab CI/CD](08_GitLab_CI/README.md)
</details>

<details>
<summary><b>Q43: What speedup mechanism does <code>needs:</code> unlock in GitLab CI compared to classic stage barriers?</b></summary>
<br>
<b>Answer:</b> <code>needs:</code> wires a job-level DAG so fast service jobs begin downstream testing or staging deploy the instant <i>their</i> direct build finishes without stalling behind unrelated slow builds in the same stage—frequently cutting monorepo wall time 30–60%.
<br>
🔗 <i>Related Module:</i> [08 — GitLab CI/CD](08_GitLab_CI/README.md)
</details>

<details>
<summary><b>Q44: Why do shared Kubernetes GitLab Runners prefer Kaniko or rootless BuildKit over privileged <code>docker:dind</code>?</b></summary>
<br>
<b>Answer:</b> Running <code>--privileged</code> Docker-in-Docker grants jobs root kernel privileges capable of host breakout on shared cluster worker nodes; Kaniko and rootless BuildKit construct OCI layers unprivileged cleanly inside user space.
<br>
🔗 <i>Related Module:</i> [08 — GitLab CI/CD](08_GitLab_CI/README.md)
</details>

<details>
<summary><b>Q45: Why might a GitLab deploy job pass on <code>main</code> yet have empty secret env vars on a developer's MR?</b></summary>
<br>
<b>Answer:</b> Variables flagged as <b>Protected</b> inside GitLab CI settings are injected exclusively into pipelines running on protected branches or tags—intentionally withholding prod credentials from unprotected developer MRs.
<br>
🔗 <i>Related Module:</i> [08 — GitLab CI/CD](08_GitLab_CI/README.md)
</details>

<details>
<summary><b>Q46: What does <code>artifacts: paths:</code> paired with <code>needs:</code> require to pass outputs cleanly in GitLab DAGs?</b></summary>
<br>
<b>Answer:</b> By default, a job with explicit <code>needs:</code> downloads artifacts strictly from the listed upstream jobs (not prior stage jobs automatically), so upstream producers must declare <code>artifacts:</code> and downstream consumers must list those exact jobs in <code>needs:</code>.
<br>
🔗 <i>Related Module:</i> [08 — GitLab CI/CD](08_GitLab_CI/README.md)
</details>

<details>
<summary><b>Q47: Contrast <code>Synced</code> vs <code>Healthy</code> status in ArgoCD—when is an app one without the other?</b></summary>
<br>
<b>Answer:</b> <b>Synced</b> verifies live Kubernetes object YAML matches Git; <b>Healthy</b> evaluates runtime pod readiness. An app can be <b>Synced yet Degraded</b> if ArgoCD faithfully applied manifests containing a bad env variable or OOM memory limit causing pods to CrashLoop.
<br>
🔗 <i>Related Module:</i> [09 — ArgoCD and GitOps](09_ArgoCD_and_GitOps/README.md)
</details>

<details>
<summary><b>Q48: How do you stop ArgoCD <code>selfHeal: true</code> from clobbering HPA autoscaled pod replicas?</b></summary>
<br>
<b>Answer:</b> Omit <code>spec.replicas</code> cleanly from Git manifests managed by HPA, and configure <code>ignoreDifferences</code> on <code>/spec/replicas</code> with <code>syncOptions: ["RespectIgnoreDifferences=true"]</code> so ArgoCD ignores HPA runtime scaling cleanly.
<br>
🔗 <i>Related Module:</i> [09 — ArgoCD and GitOps](09_ArgoCD_and_GitOps/README.md)
</details>

<details>
<summary><b>Q49: Why does GitOps pull-based CD shrink CI breach blast radius compared to push-based <code>kubectl apply</code>?</b></summary>
<br>
<b>Answer:</b> External CI runners never hold cluster-admin kubeconfigs; instead, in-cluster ArgoCD agents pull signed manifests from Git over outbound read-only auth, so compromising CI cannot laterally push arbitrary pods across production clusters.
<br>
🔗 <i>Related Module:</i> [09 — ArgoCD and GitOps](09_ArgoCD_and_GitOps/README.md)
</details>

<details>
<summary><b>Q50: Why is keeping <code>prune: true</code> unconditionally on stateful namespaces hazardous during repo restructures?</b></summary>
<br>
<b>Answer:</b> Renaming or reorganizing a directory temporarily omits old manifests from Argo's path, causing <code>prune: true</code> to delete live PVCs/databases immediately unless annotated with <code>argocd.argoproj.io/sync-options: Prune=false</code>.
<br>
🔗 <i>Related Module:</i> [09 — ArgoCD and GitOps](09_ArgoCD_and_GitOps/README.md)
</details>

<details>
<summary><b>Q51: How does Expand-Contract database migration coordinate cleanly with Argo Rollouts canary traffic splits?</b></summary>
<br>
<b>Answer:</b> Phase 1 adds backward-compatible nullable schema extensions via <code>PreSync</code> before Canary starts (letting old v1 and canary v2 pods run concurrently against live Prometheus error checks); only after full promotion completes does a separate Phase 2 deploy drop legacy columns.
<br>
🔗 <i>Related Module:</i> [09 — ArgoCD and GitOps](09_ArgoCD_and_GitOps/README.md)
</details>

---

## Domain 4: IaC & Cloud Engineering (`10`–`13`)

<details>
<summary><b>Q52: Why does indexing Terraform resources with <code>count</code> cause accidental destruction when a list item is removed?</b></summary>
<br>
<b>Answer:</b> <code>count</code> binds state to numeric array positions (<code>[0], [1], [2]</code>). Deleting element <code>[0]</code> shifts every subsequent resource down one index, forcing replacement of unchanged elements—always map dynamic collections by stable string keys using <code>for_each</code>.
<br>
🔗 <i>Related Module:</i> [10 — Terraform and IaC](10_Terraform/README.md)
</details>

<details>
<summary><b>Q53: Why does marking a Terraform variable or output <code>sensitive = true</code> still fail security audits if S3 state is open?</b></summary>
<br>
<b>Answer:</b> <code>sensitive = true</code> only masks CLI terminal output—Terraform still writes plaintext secrets, DB passwords, and private keys directly into <code>terraform.tfstate</code> JSON. Always enable SSE-KMS encryption and strict least-privilege IAM on state buckets.
<br>
🔗 <i>Related Module:</i> [10 — Terraform and IaC](10_Terraform/README.md)
</details>

<details>
<summary><b>Q54: How should you refactor a production database into a child module cleanly without destroying it?</b></summary>
<br>
<b>Answer:</b> Declare a peer-reviewed <code>moved { from = aws_db_instance.main to = module.db.aws_db_instance.main }</code> block directly in HCL (supported v1.1+), letting <code>terraform plan</code> verify a safe state re-key (`0 destroy`) before applying.
<br>
🔗 <i>Related Module:</i> [10 — Terraform and IaC](10_Terraform/README.md)
</details>

<details>
<summary><b>Q55: Why is a monolithic root <code>terraform.tfstate</code> file an operational bottleneck past small teams?</b></summary>
<br>
<b>Answer:</b> Every minor DNS/tag tweak acquires one global lock blocking all teams simultaneously, slows API refreshes across 1,000+ resources to 15+ minutes, and raises blast radius—partition state cleanly by layer, ownership, and lifecycle cadence.
<br>
🔗 <i>Related Module:</i> [10 — Terraform and IaC](10_Terraform/README.md)
</details>

<details>
<summary><b>Q56: Contrast deprecated <code>terraform taint</code> vs <code>terraform apply -replace=&lt;addr&gt;</code>.</b></summary>
<br>
<b>Answer:</b> <code>taint</code> mutated shared state prematurely before you ever inspected blast radius, risking teammates applying unwanted recreations; <code>-replace=</code> injects forced recreation deterministically inside an explicit reviewed <code>plan -out</code> run.
<br>
🔗 <i>Related Module:</i> [10 — Terraform and IaC](10_Terraform/README.md)
</details>

<details>
<summary><b>Q57: How do Ansible Handlers avoid unnecessary Nginx restarts, and when do you call <code>meta: flush_handlers</code>?</b></summary>
<br>
<b>Answer:</b> Handlers execute strictly once at play completion only if a task reports <code>changed</code> and notifies them. Insert <code>meta: flush_handlers</code> mid-play whenever downstream tasks inside the same play depend immediately on that reloaded service config.
<br>
🔗 <i>Related Module:</i> [11 — Ansible Configuration Management](11_Ansible/README.md)
</details>

<details>
<summary><b>Q58: How do you safely roll an Ansible Nginx config change across 40 hosts without risking a 100% outage?</b></summary>
<br>
<b>Answer:</b> Add <code>validate: "/usr/sbin/nginx -t -c %s"</code> on the <code>template</code> task (rejecting syntax typos pre-write), roll out in waves using <code>serial: [1, "25%"]</code> with <code>max_fail_percentage: 0</code>, and run a local HTTP health probe per wave.
<br>
🔗 <i>Related Module:</i> [11 — Ansible Configuration Management](11_Ansible/README.md)
</details>

<details>
<summary><b>Q59: Which two flags prevent an Ansible playbook running DB migrations across 20 app servers concurrently?</b></summary>
<br>
<b>Answer:</b> Annotate shared migration/DNS tasks with <code>run_once: true</code> (runs on first batch host only) or <code>throttle: 1</code> (serializes access strictly one host at a time).
<br>
🔗 <i>Related Module:</i> [11 — Ansible Configuration Management](11_Ansible/README.md)
</details>

<details>
<summary><b>Q60: What two <code>ansible.cfg</code> settings drastically speed up slow 200-host SSH runs?</b></summary>
<br>
<b>Answer:</b> Raising <code>forks = 50</code> (from default 5) and enabling SSH <code>pipelining = True</code> (eliminating extra file-transfer SSH roundtrips per module task), paired with fact caching.
<br>
🔗 <i>Related Module:</i> [11 — Ansible Configuration Management](11_Ansible/README.md)
</details>

<details>
<summary><b>Q61: Why do AKS upgrades fail on <code>/24</code> classic Azure CNI subnets even when current pod count fits?</b></summary>
<br>
<b>Answer:</b> Classic Azure CNI pre-allocates <code>1 + max-pods</code> VNet IPs per node; node upgrades spin up temporary surge VMs before draining old nodes, exhausting remaining subnet IPs (<code>SubnetIsFull</code>). Fix by sizing larger CIDRs or deploying <b>Azure CNI Overlay</b>.
<br>
🔗 <i>Related Module:</i> [12 — Microsoft Azure](12_Azure/README.md)
</details>

<details>
<summary><b>Q62: Why does an Azure Private Endpoint still fail or return <code>403</code> inside a peered spoke VNet?</b></summary>
<br>
<b>Answer:</b> Without linking the corresponding <b>Private DNS Zone</b> (<code>privatelink.vaultcore.azure.net</code>) to the consuming VNet, pods still resolve the PaaS service's public IP—getting rejected by Private-Only firewall settings.
<br>
🔗 <i>Related Module:</i> [12 — Microsoft Azure](12_Azure/README.md)
</details>

<details>
<summary><b>Q63: What eliminates recurring <code>AADSTS7000215: Invalid client secret</code> outages in Azure DevOps & AKS?</b></summary>
<br>
<b>Answer:</b> Migrating Service Connections and pod identities onto <b>Workload Identity Federation (OIDC)</b>, exchanging short-lived projected tokens with Entra ID dynamically rather than maintaining expiring client secrets.
<br>
🔗 <i>Related Module:</i> [12 — Microsoft Azure](12_Azure/README.md)
</details>

<details>
<summary><b>Q64: List three Azure-specific root causes for intermittent AGIC <code>502 Bad Gateway</code> errors with healthy AKS pods.</b></summary>
<br>
<b>Answer:</b> (1) Health probe timeout/keepalive mismatch dropping backend pool members; (2) NSG blocking Azure infrastructure probe IPs (<code>168.63.129.16</code>); (3) SNAT port exhaustion on default public load balancers instead of attaching an <b>Azure NAT Gateway</b>.
<br>
🔗 <i>Related Module:</i> [12 — Microsoft Azure](12_Azure/README.md)
</details>

<details>
<summary><b>Q65: Contrast Azure <code>Kubenet</code>, <code>Azure CNI</code>, and <code>Azure CNI Overlay</code> cleanly.</b></summary>
<br>
<b>Answer:</b> <code>Kubenet</code> NATs pods behind UDRs (capped ~400 nodes); classic <code>Azure CNI</code> assigns real VNet IPs per pod (fast, consumes heavy subnet CIDRs); <b>Azure CNI Overlay</b> keeps direct performance with zero VNet pod-IP exhaustion via overlay routing.
<br>
🔗 <i>Related Module:</i> [12 — Microsoft Azure](12_Azure/README.md)
</details>

<details>
<summary><b>Q66: Why do security standards require <code>IMDSv2 + hop-limit=1</code> on every AWS EC2/EKS worker node?</b></summary>
<br>
<b>Answer:</b> IMDSv1 answers any unauthenticated <code>GET</code> to <code>169.254.169.254</code>, letting a single application SSRF vulnerability steal EC2 node IAM credentials; IMDSv2 enforces a session token header plus <code>hop-limit=1</code> blocks container bridge hops completely.
<br>
🔗 <i>Related Module:</i> [13 — AWS for DevOps](13_AWS/README.md)
</details>

<details>
<summary><b>Q67: How does <b>AWS EKS Pod Identity</b> improve operationally on multi-cluster <b>IRSA</b>?</b></summary>
<br>
<b>Answer:</b> IRSA requires maintaining per-cluster OIDC issuer IDs inside every IAM Role's trust policy; <b>EKS Pod Identity</b> uses one reusable trust principal (<code>pods.eks.amazonaws.com</code>) mapped cleanly via AWS API associations across any number of clusters.
<br>
🔗 <i>Related Module:</i> [13 — AWS for DevOps](13_AWS/README.md)
</details>

<details>
<summary><b>Q68: How much does reading 50 TB/month from S3 cost via NAT Gateway vs a Gateway VPC Endpoint in <code>us-east-1</code>?</b></summary>
<br>
<b>Answer:</b> Routing 50 TB through a NAT Gateway burns $50{,}000 \times \$0.045 = \text{USD } 2{,}250/\text{mo}$ in data processing fees alone, whereas an <b>S3 Gateway VPC Endpoint</b> is completely free (`USD 0/hr`, `USD 0/GB`).
<br>
🔗 <i>Related Module:</i> [13 — AWS for DevOps](13_AWS/README.md)
</details>

<details>
<summary><b>Q69: Why can VPC A reach B and B reach C via VPC Peering, yet A time out trying to reach C?</b></summary>
<br>
<b>Answer:</b> AWS VPC Peering is strictly <b>non-transitive</b>; hub-and-spoke multi-VPC traffic routing requires either direct full-mesh peering or attaching every VPC cleanly to an <b>AWS Transit Gateway (TGW)</b>.
<br>
🔗 <i>Related Module:</i> [13 — AWS for DevOps](13_AWS/README.md)
</details>

<details>
<summary><b>Q70: In AWS IAM evaluation, which wins if a role grants <code>AdministratorAccess</code> while an SCP or Policy denies <code>s3:DeleteBucket</code>?</b></summary>
<br>
<b>Answer:</b> <b>Explicit Deny always wins</b> across IAM identity policies, resource policies, Permission Boundaries, and Organizations SCPs—every overlapping boundary must explicitly allow and zero may explicitly deny.
<br>
🔗 <i>Related Module:</i> [13 — AWS for DevOps](13_AWS/README.md)
</details>

---

## Domain 5: DevSecOps, Observability, Platforms & MLOps (`14`–`17`)

<details>
<summary><b>Q71: Why must Cosign + SLSA signatures always bind to immutable <code>@sha256</code> image digests instead of mutable tags?</b></summary>
<br>
<b>Answer:</b> Signing a mutable tag (<code>app:v1.2</code>) leaves a Time-of-Check-to-Time-of-Use gap where an attacker can overwrite the tag with unverified malicious layers; pinning and verifying <code>@sha256:...</code> via Kyverno guarantees exact byte-for-byte provenance.
<br>
🔗 <i>Related Module:</i> [14 — DevSecOps](14_DevSecOps/README.md)
</details>

<details>
<summary><b>Q72: Contrast SAST, SCA/SBOM, DAST, and Runtime eBPF (Falco) across the DevSecOps pipeline.</b></summary>
<br>
<b>Answer:</b> <b>SAST</b> inspects static source ASTs (Semgrep); <b>SCA/SBOM</b> inventories vulnerable direct &amp; transitive libraries (Trivy/Syft); <b>DAST</b> tests running staging endpoints dynamically (ZAP); <b>Falco</b> detects unexpected kernel syscalls live in prod.
<br>
🔗 <i>Related Module:</i> [14 — DevSecOps](14_DevSecOps/README.md)
</details>

<details>
<summary><b>Q73: Why do HashiCorp Vault Dynamic Secrets drastically reduce DB breach impact vs synced static Kubernetes Secrets?</b></summary>
<br>
<b>Answer:</b> Vault mints a unique per-pod database user/password with an auto-revoking 1-hour TTL backed by audit trails rather than distributing one long-lived shared secret across 50 containers indefinitely.
<br>
🔗 <i>Related Module:</i> [14 — DevSecOps](14_DevSecOps/README.md)
</details>

<details>
<summary><b>Q74: How do you prevent Trivy CVE blocking from paralyzing developer merges with unfixable noise?</b></summary>
<br>
<b>Answer:</b> Strip shells/package tools via <code>distroless</code> multi-stage bases, pass <code>--ignore-unfixed --severity CRITICAL,HIGH</code>, and manage explicit time-bounded exceptions in version-reviewed <code>.trivyignore</code>/VEX files.
<br>
🔗 <i>Related Module:</i> [14 — DevSecOps](14_DevSecOps/README.md)
</details>

<details>
<summary><b>Q75: What role do SLSA Level 2+ attestations play beyond basic CVE scanning?</b></summary>
<br>
<b>Answer:</b> CVE scanners only detect <i>known</i> library bugs; SLSA provenance cryptographically proves the image was compiled deterministically from a specific Git commit by your trusted CI builder—blocking compromised dev laptops or tampered registry pushes.
<br>
🔗 <i>Related Module:</i> [14 — DevSecOps](14_DevSecOps/README.md)
</details>

<details>
<summary><b>Q76: How much total unavailability per 30-day month does a 99.9% vs 99.99% SLO permit?</b></summary>
<br>
<b>Answer:</b> <b>99.9%</b> allows $0.001 \times 43{,}200 = \mathbf{43.2\text{ min/month}}$; <b>99.99%</b> allows just <b>4.32 minutes/month</b> (while five-nines <code>99.999%</code> permits ~26 seconds/month).
<br>
🔗 <i>Related Module:</i> [15 — Observability and SRE](15_Observability_and_SRE/README.md)
</details>

<details>
<summary><b>Q77: Why does multi-window burn-rate alerting check BOTH a long window (<code>1h</code>) AND a short window (<code>5m</code>)?</b></summary>
<br>
<b>Answer:</b> Pairing <code>1h</code> &amp; <code>5m</code> prevents transient 60-second restarts from paging while also <b>auto-resolving the alert within 5 minutes</b> once a rollback restores error rate to zero rather than staying stuck firing for the whole 1h tail.
<br>
🔗 <i>Related Module:</i> [15 — Observability and SRE](15_Observability_and_SRE/README.md)
</details>

<details>
<summary><b>Q78: Why can putting <code>user_id</code> or unnormalized URLs inside Prometheus metric labels crash the monitoring cluster?</b></summary>
<br>
<b>Answer:</b> Each distinct label combination spawns a new TSDB time series in RAM and disk indexes; unbounded user/UUID labels explode active series into millions overnight (<b>cardinality explosion</b>), OOMKilling Prometheus cleanly.
<br>
🔗 <i>Related Module:</i> [15 — Observability and SRE](15_Observability_and_SRE/README.md)
</details>

<details>
<summary><b>Q79: Why can <code>rate(errors[5m]) / rate(total[5m])</code> stay silently un-alerted during a total site blackout?</b></summary>
<br>
<b>Answer:</b> At <code>0 RPS</code> (e.g., DNS failure drops traffic before reaching app pods), $0 / 0 = \text{NaN}$, so any threshold comparison returns false! Pair error-ratio rules with external synthetic <b>Blackbox probes</b> and <code>up == 0</code> alerts.
<br>
🔗 <i>Related Module:</i> [15 — Observability and SRE](15_Observability_and_SRE/README.md)
</details>

<details>
<summary><b>Q80: Contrast RED vs USE observability frameworks, and explain why averaging pod <code>Summary</code> p99 is wrong.</b></summary>
<br>
<b>Answer:</b> <b>RED</b> (Rate, Errors, Duration) watches request services; <b>USE</b> (Utilization, Saturation, Errors) watches kernel/host hardware. Client-calculated quantiles cannot be averaged mathematically across instances—always export <b>Histograms</b> and aggregate via PromQL <code>histogram_quantile()</code>.
<br>
🔗 <i>Related Module:</i> [15 — Observability and SRE](15_Observability_and_SRE/README.md)
</details>

<details>
<summary><b>Q81: Why do Backstage "Golden Paths" achieve far higher platform adoption than rigid compliance mandates?</b></summary>
<br>
<b>Answer:</b> A Golden Path integrates repo creation, CI security gates, Kubernetes manifests, OpenCost tags, and observability dashboards into a 5-minute template—making the paved compliant road <b>10x easier</b> than DIY boilerplate while leaving clean escape hatches.
<br>
🔗 <i>Related Module:</i> [16 — Platform Engineering and FinOps](16_Platform_Engineering_and_FinOps/README.md)
</details>

<details>
<summary><b>Q82: Explain why teams must ALWAYS rightsize workloads before purchasing 3-year Reserved Instances / Savings Plans.</b></summary>
<br>
<b>Answer:</b> Long-term commitments lock in hourly billing capacity; purchasing 3-yr commitments before fixing 2x over-allocated Kubernetes requests permanently locks you into paying for oversized idle compute cleanly for years. Commit Savings Plans solely to the verified <b>post-rightsized baseload trough</b>.
<br>
🔗 <i>Related Module:</i> [16 — Platform Engineering and FinOps](16_Platform_Engineering_and_FinOps/README.md)
</details>

<details>
<summary><b>Q83: How does OpenCost/Kubecost allocate shared Kubernetes cluster spend fairly across product teams?</b></summary>
<br>
<b>Answer:</b> It enforces mandatory team/service labels via Kyverno admission policy, apportions CPU/RAM node, PV, and egress costs per namespace from <code>max(request, usage)</code>, and allocates remaining cluster slack proportionally so idle bloat stays visible.
<br>
🔗 <i>Related Module:</i> [16 — Platform Engineering and FinOps](16_Platform_Engineering_and_FinOps/README.md)
</details>

<details>
<summary><b>Q84: How does Crossplane complement Terraform rather than duplicating it everywhere?</b></summary>
<br>
<b>Answer:</b> Terraform excels at bootstrapping foundational cloud topology (<code>VPC</code>, accounts, EKS clusters), whereas Crossplane reconciles per-application cloud resources (<code>RDS</code>, <code>S3</code>, <code>SQS</code>) inside Kubernetes via declarative XR claims managed uniformly through ArgoCD GitOps and K8s RBAC.
<br>
🔗 <i>Related Module:</i> [16 — Platform Engineering and FinOps](16_Platform_Engineering_and_FinOps/README.md)
</details>

<details>
<summary><b>Q85: Contrast <i>Showback</i>, <i>Chargeback</i>, and <i>Unit Economics</i> in FinOps.</b></summary>
<br>
<b>Answer:</b> <b>Showback</b> surfaces cost dashboards per squad without billing transfers; <b>Chargeback</b> debits team budgets; <b>Unit Economics</b> (cost per 1,000 orders) proves whether cloud spend grows healthily with customer scale or leaks inefficiently.
<br>
🔗 <i>Related Module:</i> [16 — Platform Engineering and FinOps](16_Platform_Engineering_and_FinOps/README.md)
</details>

<details>
<summary><b>Q86: Define training-serving skew vs label leakage, and name what prevents each.</b></summary>
<br>
<b>Answer:</b> <b>Training-serving skew</b> is divergence between offline training vs live inference feature math (cured by a unified <b>Feature Store</b> computation path). <b>Label leakage</b> feeds future target facts backward into historical training rows (cured by temporal <b>point-in-time <code>ASOF</code> joins</b>).
<br>
🔗 <i>Related Module:</i> [17 — MLOps (03 Data & Features)](17_MLOps/03_data-and-feature-management.md)
</details>

<details>
<summary><b>Q87: Distinguish Data Drift from Concept Drift and give standard PSI alert thresholds.</b></summary>
<br>
<b>Answer:</b> <b>Data drift</b> shifts input distribution $P(X)$ ("questions changed"); <b>Concept drift</b> alters true $P(Y \mid X)$ ("answer key changed"). PSI checks input shift: <code>&lt;0.10</code> stable, <code>0.10–0.25</code> monitor, <code>&gt;0.25</code> significant shift requiring investigation or CT retrain.
<br>
🔗 <i>Related Module:</i> [17 — MLOps (07 Monitoring & Drift)](17_MLOps/07_monitoring-and-drift.md)
</details>

<details>
<summary><b>Q88: Why do ML platforms isolate training onto Spot GPU pools while keeping online serving stable (On-Demand/MIG)?</b></summary>
<br>
<b>Answer:</b> Periodic S3/GCS checkpointing makes batch training fault-tolerant to 60–90% discounted Spot interruptions, whereas live HTTP inference cannot tolerate abrupt pod preemption and slow multi-GB weight cold starts (using <b>NVIDIA MIG</b> for isolated multi-tenant fractional GPUs).
<br>
🔗 <i>Related Module:</i> [17 — MLOps (08 Platform, GPU & Cost)](17_MLOps/08_platform-gpu-and-cost.md)
</details>

<details>
<summary><b>Q89: How do vLLM <code>PagedAttention</code> and Continuous Batching slash self-hosted LLM inference cost?</b></summary>
<br>
<b>Answer:</b> <b>PagedAttention</b> borrows OS virtual-memory paging to eliminate contiguous KV-cache padding waste (fitting ~3–4x more concurrent requests in VRAM), while <b>Continuous Batching</b> swaps completed/new requests at every token step instead of blocking on longest outputs.
<br>
🔗 <i>Related Module:</i> [17 — MLOps (09 LLMOps & GenAI)](17_MLOps/09_llmops-and-genai.md)
</details>

<details>
<summary><b>Q90: A RAG system hallucinates despite retrieving relevant source documents. Which RAGAS metric exposes this cleanly?</b></summary>
<br>
<b>Answer:</b> High <code>context_precision</code> / <code>context_recall</code> paired with low <b><code>faithfulness</code></b> proves retrieval succeeded while the generator extrapolated beyond retrieved chunks—indicating prompt-grounding or temperature tuning is needed rather than changing chunking or embeddings.
<br>
🔗 <i>Related Module:</i> [17 — MLOps (09 LLMOps & GenAI)](17_MLOps/09_llmops-and-genai.md)
</details>
