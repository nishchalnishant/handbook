---
module: "DevOps"
topic: "Ansible Configuration Management"
subtopic: "Module overview"
prerequisites: ["../10_Terraform/README.md"]
difficulty: "intermediate"
tags: [ansible, playbooks, roles, inventory, idempotency, automation, vault, awx]
status: "unread"
---

# Ansible Configuration Management

Terraform provisions cloud infrastructure; Ansible converges software state inside hosts and network appliances over SSH/WinRM without requiring persistent agents. Its core engineering property is **idempotency**: running a playbook once or ten times reaches the exact same system state (`changed` only when drift exists), notifying service reloads *only* when configuration bytes genuinely change.

```mermaid
flowchart TD
    A["Control Node / AWX"] -->|"SSH + Dynamic Inventory"| B["Web Fleet (serial: 25%)"]
    A -->|"SSH + throttle: 1"| C["Database Nodes"]
    B --> D["tasks/main.yml (Idempotent Modules)"]
    D -->|"template checksum diff"| E{"Config Changed?"}
    E -->|"Yes -> notify"| F["Handler: systemctl reload nginx"]
    E -->|"No -> ok"| G["Zero Service Restart"]
```

## 1. The Problem & Intuition

Manual VM administration turns fleets into brittle "snowflakes": node 3 runs Python 3.10 while node 7 got patched by hand to 3.11 and carries a forgotten sysctl edit. Worse, naive automation scripts (`bash deploy.sh`) break idempotency — re-running an `echo "line" >> /etc/hosts` script appends duplicate config lines or blindly restarts every production web server even when zero files changed! Ansible fixes both with declarative idempotent modules (`template`, `package`, `lineinfile`) paired with change-driven `handlers`.

## 2. First-Principles Mechanics

- **Immutable Infra (Packer/AMIs) vs. Mutable Config Management:** Modern cloud-native teams pair Packer + Terraform for stateless immutable compute pools, reserving Ansible for baseline OS hardening (CIS benchmarks), golden-image baking (`Packer + Ansible provisioner`), stateful on-prem Linux/DB servers, or bastion/network device orchestration.
- **Static vs. Dynamic Inventory & Precedence:** Static INI files fail the moment Auto Scaling groups recycle IPs. Production inventories query AWS EC2 (`aws_ec2`), Azure VMSS, or GCP tags dynamically at runtime, layered with explicit `group_vars/` and `host_vars/`.
- **Idempotent Modules vs. Escape Hatches (`shell`/`command`):** Native modules (`ansible.builtin.package`, `service`, `template`) inspect target state before mutating. Dropping down to `shell:` destroys idempotency *unless* explicitly bounded with `creates:`, `removes:`, or `changed_when: false`.
- **Handlers & Serial Rolling Control:** `notify: Restart app` triggers handlers strictly once at play completion **only** if one or more tasks reported `changed`. Rolling fleets add `serial: "25%"` and `max_fail_percentage: 10` so a broken package never knocks out 100% of web capacity simultaneously.

| Feature | Fragile Ad-Hoc Usage | Production Ansible Pattern | Operational Gain |
|---|---|---|---|
| **Commands** | Raw `shell: systemctl restart app` | Native `template` + `notify:` **Handler** | Zero unnecessary restarts when config matches |
| **Rollout Blast** | Unbounded parallel across all hosts | **`serial: "25%"`** + `max_fail_percentage: 10` + `health check` | Preserves 75%+ capacity; halts automatically on batch failure |
| **Shared Mutations** | 50 nodes execute DB migration concurrently | **`throttle: 1` / `run_once: true`** + `delegate_to` | Stops migration lock storms cleanly |
| **Secrets** | Plaintext `group_vars` or shared Vault password on disk | `ansible-vault` keyed at runtime via **Vault OIDC** | No plaintext secret files on disk or in Git |

## 3. Worked Numerical / Trace Example

Trace **parallel rollout execution (`forks` vs `serial`) & failure isolation** on a **40-host** web tier:
- Naive config: default `forks = 5`, no `serial:` specified.
  1. Task 1 (`apt install`) runs in batches of 5 across 40 hosts; **every host updates**, and all 40 execute Task 2 (`template nginx.conf`). If Nginx config contains a typo, **all 40 hosts simultaneously write the bad config and reload (`100% site outage`)!**
- Production config: `forks = 20`, `serial: [1, "25%"]` (canary 1 host, then chunks of 10 hosts), `max_fail_percentage: 0`:
  1. **Batch 1 (`1 host` = canary):** Runs all tasks + `validate: "nginx -t -c %s"` pre-write check + local HTTP health probe. If anything fails, `max_fail_percentage: 0` aborts the entire playbook immediately — **39 of 40 hosts untouched (`97.5%` capacity preserved)**!
  2. **Batches 2–5 (`10 hosts` at a time with `forks=20`):** Each wave finishes cleanly in 1 parallel RTT rather than waiting across `forks=5` stalls, maintaining `>= 75%` fleet availability throughout the deploy.

## 4. Minimal Configuration Pattern

Idempotent role task + atomic config validation + conditional handler + safe rolling playbook controls:

```yaml
# playbook/site.yml
- name: Rolling deploy web application
  hosts: tag_role_web
  become: true
  serial: [1, "25%"]
  max_fail_percentage: 0
  roles:
    - webapp

# roles/webapp/tasks/main.yml
- name: Ensure non-login service account exists
  ansible.builtin.user:
    name: webapp
    system: true
    shell: /sbin/nologin

- name: Render nginx config with syntax validation before swapping
  ansible.builtin.template:
    src: nginx.conf.j2
    dest: /etc/nginx/conf.d/app.conf
    mode: "0640"
    validate: "/usr/sbin/nginx -t -c %s"
  notify: Reload nginx

- name: Ensure nginx stays enabled and running
  ansible.builtin.service:
    name: nginx
    state: started
    enabled: true

# roles/webapp/handlers/main.yml
- name: Reload nginx
  ansible.builtin.service:
    name: nginx
    state: reloaded
```

Execution & dry-run verification:

```bash
ansible-playbook -i inventory/aws_ec2.yml playbook/site.yml --check --diff --limit "tag_env_staging"
ansible-playbook -i inventory/aws_ec2.yml playbook/site.yml --vault-password-file ./scripts/fetch_vault_key.sh
```

## 5. Failure Modes, Edge Cases & Reality

| Failure Mode | Symptom | Root Cause | Fix |
|---|---|---|---|
| **Task runs every time (`changed` spam)** | Playbook restarts services on consecutive no-op runs | Used `command:`/`shell:` without `creates:` or `changed_when:` check | Replace with native idempotent modules or declare `changed_when: false` for read probes |
| **Handler never executes after failure** | Config file changed on disk, failed later task aborted play before handler | Handlers wait until **end of play** unless `meta: flush_handlers` is called | Call `- ansible.builtin.meta: flush_handlers` between rolling waves or add `--force-handlers` |
| **Slow 30-min playbook across 100 hosts** | Tasks appear stalled sequentially | Default `forks = 5` plus SSH ControlPersist disabled + `gather_facts` overhead | Raise `forks = 50`, enable `pipelining = True` in `ansible.cfg`, cache facts (`redis`/`jsonfile`) |
| **Shared state race across 20 nodes** | Multiple app hosts execute `db-migrate` or DNS update simultaneously | Task runs across entire `hosts:` inventory concurrently | Annotate shared migration steps with `run_once: true` or `throttle: 1` |

*What breaks first in practice:* **SSH `gather_facts` + `forks = 5` bottleneck plus missing `meta: flush_handlers`** — slow runs prompt engineers to skip staging dry-runs (`--check --diff`) cleanly or leave half-converged services when a downstream task fails before play end.

## 6. Interview Angles

- **[Easy]** Explain idempotency in Ansible and give one example of breaking it accidentally.
  - *Answer:* Idempotency guarantees re-running the same playbook yields the exact same final state (`ok` on second pass, zero redundant restarts). Using `shell: echo "export FOO=1" >> /etc/profile` breaks idempotency by appending lines every run — use `ansible.builtin.lineinfile` or `template` instead.
- **[Medium]** Why do Ansible Handlers wait until the end of the play, and when must you run `meta: flush_handlers`?
  - *Answer:* Batching handlers cleanly guarantees that even if three config tasks trigger `notify: Reload nginx`, Nginx reloads **once** at play completion. However, if a subsequent task inside the same play *requires* that reloaded Nginx config immediately (or if you want early waves verified in a multi-phase rollout), insert `meta: flush_handlers` right before validation.
- **[Hard]** You manage 300 stateful hosts in Ansible. Runs take 40 minutes, secrets sit inside encrypted `ansible-vault` files shared across 4 teams, and bad template pushes previously took down entire regions. Redesign the control architecture cleanly.
  - *Answer:* (1) **Performance:** Enable `pipelining = True` in `ansible.cfg` (cuts SSH connections per task from 3 to 1), set `forks = 50`, enable fact caching, and switch stateless tiers cleanly to baked golden AMIs (**Packer + Ansible**) rather than runtime `apt install`. (2) **Blast radius:** Enforce `--check --diff` on PR CI (Molecule / Check mode), use `validate:` hooks inside `template`, and roll via `serial: [1, "10%", "25%"]` with `max_fail_percentage: 0` + URI health assertion per batch. (3) **Secrets isolation:** Encrypt per-team keys cleanly via **SOPS/KMS** or inject CI-fetched `ANSIBLE_VAULT_PASSWORD_FILE` dynamically from **HashiCorp Vault via OIDC** so no team shares a static plaintext passphrase.
- **Cross-questions to expect:** How do `import_tasks` (static parse-time) and `include_tasks` (dynamic runtime) differ? Where do Terraform and Ansible cleanly divide responsibility?
- **Trap:** Assuming `--check` mode runs cleanly when downstream `shell:` tasks register variables (`register: result`) consumed by later conditionals — skipped `command:` tasks leave registered dicts empty unless tagged with `check_mode: false` on safe read commands.

## 7. Takeaways & Connections

- Prefer **native idempotent modules** + `template` `validate:` hooks + change-only **handlers**, never raw `shell:` scripts without `creates:`/`changed_when:`.
- Bound multi-host blast radius cleanly via `serial: [1, "25%"]`, `max_fail_percentage: 0`, `run_once: true` on shared steps, and `pipelining = True`.
- **Deepen:** [Roles, collections & Molecule](notes/ansible-roles-and-collections.md) · [Interview Q&A](interview.md)
- **Next module:** [12 — Microsoft Azure for DevOps](../12_Azure/README.md)
