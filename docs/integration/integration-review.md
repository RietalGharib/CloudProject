# Integration reviews (task 1.3)

Owner: Bundle 1 lead. Purpose: make sure the six bundles' work fits together and that every brief requirement (R1–R8, T1–T8) has an owner and evidence **before** each milestone, not after.

| Review | When | Scope | Status |
|---|---|---|---|
| Review 0: design | 2026-12-05 | Proposal v2, task bundles v2, brief | **Done**: findings F0-1 to F0-12 below |
| Review 1: technical checkpoint | Before the Week 13 checkpoint | Local multi-container slice + EC2/VPC evidence | Checklist ready, run it in Week 13 |
| Review 2: final | Before the Week 14 submission | Everything in the brief | Checklist ready, run it in Week 14 |

## How to run a review (30–45 minutes, whole team)

1. On the EC2 instance, from the repo root: `bash scripts/integration_check.sh | tee evidence/integration/check-<date>.txt`. Commit the output file.
2. Walk the checklist for that review. For each row, the owner shows the evidence (file, command output or a live demo). "I did it" is not evidence.
3. Log every problem in the findings table: ID, what's wrong, severity, owner, fix, date verified.
4. Re-run the script after fixes. The review is closed when the script shows no FAIL and every *blocker* finding is verified.

Severity: **Blocker** = a brief requirement fails or the demo breaks. **Major** = works but evidence or explanation is missing. **Minor** = polish.

---

## Review 0: design review (2026-12-05)

Inputs: brief (CSE363 Final Project Brief), proposal v2, task bundles v2, and the Bundle 1 implementation (schema, booking rules, SOP gate, pages, tests).

| ID | Finding | Severity | Owner | Resolution | Status |
|---|---|---|---|---|---|
| F0-1 | Two brief requirements have **no owner** in the task bundles: R4 *"explain the difference between container storage, Docker volumes and EBS"* and R4 *"data survives … an EC2 stop/start"*. | Major | Bundle 4 (Rietal) takes both: the explanation and the stop/start demo | Stop/start demo runs on EC2 once the EBS volume is mounted; explanation goes in report §3 | In progress (4.6) |
| F0-2 | The app runs in a container, so boto3 must reach IMDSv2 one network hop further than the host. With a metadata hop limit of 1, S3 calls fail with "Unable to locate credentials". | Blocker if hit | 2.4 | Launch with hop limit 2 (contracts §1); `integration_check.sh` verifies it | Mitigated |
| F0-3 | Pointing `PGDATA` at the EBS mount root fails: a new ext4 volume contains `lost+found` and `initdb` refuses a non-empty directory. | Blocker if hit | 3.3 / 4.3 | Use `/mnt/biolab-data/pgdata` (contracts §2); script verifies the bind mount | Mitigated |
| F0-4 | **Concurrent bookings deadlock.** Measured: with only the exclusion constraint, 8 simultaneous requests for one slot produced 161 deadlock errors in 100 rounds and a 7-second p95 wait. The 12-way test failed 4 of 5 runs. | Blocker | 1.4 | Lock the device row before checking (`FOR UPDATE`). Re-measured: 0 deadlocks, 0 double bookings, p95 23 ms. Test passes 8/8. See D4. | **Fixed** |
| F0-5 | `docker-entrypoint-initdb.d` scripts run only on an empty data directory, so editing `schema.sql` later does nothing on the live volume. | Major | All | Migration rule in `docs/database/schema.md` | Mitigated |
| F0-6 | Slim Python images and Windows have no time-zone database, so `zoneinfo("Africa/Cairo")` would crash. | Blocker if hit | 4.1 | `tzdata` pinned in `requirements.txt` | Fixed |
| F0-7 | Presigned URLs signed with lab credentials stop working when the session ends (brief §11). | Major (demo) | 6.4 | Demo script: generate the SOP link live, during the demo | Open (6.4) |
| F0-8 | The development login (no password) must never be enabled on EC2. | Blocker if hit | 4.2 / 2.7 | `ENABLE_DEV_LOGIN=0` in `.env.example`; script fails if it's on; 2.7 replaces the view | Mitigated |
| F0-9 | The proposal promises technicians can manage "availability windows". The schema has `equipment_availability`, and booking rules enforce it, but no page edits it yet. | Major | 5.7 | Include opening-hours editing in the equipment pages, or seed it and say so in the report | Open (5.7) |
| F0-10 | Proposal diagram: generic "IAM Instance Role" (the Learner Lab can't create roles), no security-group rules, route tables, CIDRs or AZ, and no browser → S3 presigned flow. | Major | 1.2 | Final diagram `docs/architecture/architecture.svg` fixes all of these | Fixed |
| F0-11 | On Windows dev machines, `localhost` makes each PostgreSQL connection stall ~5 s (Docker Desktop answers on IPv6 `::1` slowly). Tests appeared to hang. | Minor | All | Use `127.0.0.1` in local URLs (tests and `run_dev.py` do) | Fixed |
| F0-12 | Brief R2 needs **one allowed and two blocked** network paths recorded with command, expected and actual results. | Major | 2.5 | Planned: allowed = browser → :80; blocked = `nc -zv <ip> 5432` from outside and SSH from a non-team IP (phone hotspot) | Open (2.5) |

---

## Review 1 checklist: before the Week 13 technical checkpoint

The brief asks for: working local multi-container system, Dockerfile + Compose, EC2/VPC evidence, a vertical slice (request → app → data created/retrieved), and a list of remaining restrictions and risks.

| # | Check | Brief | Owner | How to verify | Result | Evidence |
|---|---|---|---|---|---|---|
| 1.1 | Repo created, `.gitignore` covers `.env`, `*.pem`, keys | R3 | S1 | `git check-ignore .env x.pem` prints both | | |
| 1.2 | `docker compose up -d --build` starts `app` and `db`, both healthy | R6 | 4.1 / 4.2 | `docker compose ps` | | |
| 1.3 | `db` has no `ports:`; app reaches it as `db:5432` | R2, R6 | 4.2 | `docker compose config` | | |
| 1.4 | Fresh volume loads `schema.sql` (constraints present) | 1.1 | 4.2 / 1.1 | `\d bookings` shows `no_overlapping_bookings` | | |
| 1.5 | Vertical slice: student acknowledges SOP, books a slot, sees it under My bookings; technician sees it on the schedule | Milestone B | 1.6 / 1.7 | Live, in a browser | | |
| 1.6 | Overlap rejected with a clear message | 1.4 | 1.4 | Book an overlapping slot as a second student | | |
| 1.7 | Booking survives `docker compose up -d --force-recreate` | T3 | 4.6 | Book, recreate, reload My bookings | | |
| 1.8 | `pytest` passes against a local PostgreSQL | 1.4 / 1.5 | 1.3 | `pytest` → all passed | | |
| 1.9 | VPC, subnets, route tables, IGW, SG exist with contract names | R2 | 2.2 / 2.3 | `aws ec2 describe-vpcs --filters Name=tag:Project,Values=biolab-portal` etc. | | |
| 1.10 | EC2 launched with `LabInstanceProfile`, hop limit 2 | R1, R3 | 2.4 / 3.1 | `integration_check.sh` AWS section | | |
| 1.11 | `.env.example` lists every key in contracts §4, no real values | R6 | 4.2 | Diff against the contract table | | |
| 1.12 | Endpoint names match contracts §5 (login, health, sops.open) | 1.3 | 2.7 / 3.7 / 4.7 | Click through the nav; booking page shows "Open SOP (PDF)" | | |
| 1.13 | Remaining access restrictions and risks written down | Milestone B | 1.3 | Short list in the checkpoint slides | | |

## Review 2 checklist: before the Week 14 final submission

Run `integration_check.sh` on the deployed instance first; every line should be PASS.

### Requirements (brief §5)

| # | Requirement | Owner | Evidence expected | Result |
|---|---|---|---|---|
| R1 | AMI, type, Region/AZ + rationale; bootstrap steps; SG rules explained; endpoint reachable | 2.1 / 2.3 / 2.4 | report §3, `scripts/bootstrap*.sh`, T1 | |
| R2 | Custom VPC, public + private subnet, route tables, IGW; private subnet has no IGW route; 1 allowed + 2 blocked paths with command/expected/actual | 2.2 / 2.5 | CLI output, T6 sheet | |
| R3 | IAM matrix on LabRole; allowed + denied action; roles vs keys explained; no secrets in Git | 3.1 / 3.2 | matrix table, `create-user` AccessDenied output, script PASS | |
| R4 | Separate EBS volume mounted by UUID; DB on it; survives recreation **and stop/start**; snapshot + restore; container storage vs volume vs EBS explained | 3.3 / 3.4 / 4.3 / (F0-1) | T3, T5, report paragraph | |
| R5 | Private bucket, BPA on, versioning on, two versions of one object, presigned URL; why S3 vs EBS | 3.5 / 3.6 / 3.8 | `list-object-versions` output, T4 | |
| R6 | Custom Dockerfile + `.dockerignore`; Compose with 2 services; env, persistence, restart, health check; logs, recreation, clean deploy; 2 improvements + 1 measurement | 4.x | T2, T8, D3 measurement | |
| R7 | ≥ 3 CLI operations across ≥ 2 services; 1 reusable script with comments, inputs, expected output, error handling; CLI vs Console | 5.1–5.3 | `scripts/`, T7 | |
| R8 | Metrics/status/logs captured; failure scenario + recovery; cost table + hidden charges; tested cleanup checklist | 5.4–5.6 / 4.6 | T8, cost table, checklist with rehearsal date | |

### Research (brief §6)

| # | Check | Owner | Result |
|---|---|---|---|
| D | ≥ 3 decision records, each with all 7 fields, ≥ 2 alternatives, ≥ 1 source; ≥ 1 with a measurement; evidence labelled measured / estimated / opinion | 2.8 / 3.8 / 4.8, compiled by 1.9 | `python scripts/check_decision_records.py` → all OK |

### Deliverables (Milestone C)

| # | Deliverable | Owner | Result |
|---|---|---|---|
| C1 | Source, requirements, Dockerfile(s), `compose.yaml`, `.dockerignore`, `.env.example` | 4.x | |
| C2 | README: prerequisites, local start, AWS deployment, testing, troubleshooting, teardown | 6.2 / 5.10 | |
| C3 | Architecture diagram matches the **deployed** resources (fill the inventory below; names, CIDRs and ports agree) | 1.2 | |
| C4 | Config evidence, scripts, representative logs, backup/restore evidence in `evidence/` | all | |
| C5 | Report 5–10 pages in the recommended structure | 6.7 (+1.8, 1.9, 5.9, 6.5, 6.6) | |
| C6 | Test sheet T1–T8 complete (goal, steps, expected, actual, pass/fail, date, evidence ref) | 6.1 / 6.8 | |
| C7 | Cost analysis, references, contribution table, AI-assistance declaration | 5.5 / 6.3 | |
| C8 | Clean redeploy from the README on a fresh instance succeeded | 6.9 / 4.5 | |
| C9 | Demo script rehearsed twice, everyone speaks, presigned link generated live | 6.4 | |

## Deployed resource inventory (fill in after deployment, for C3)

| Name tag | Type | AWS ID | Notes |
|---|---|---|---|
| biolab-vpc | VPC | vpc- | 10.0.0.0/16 |
| biolab-public-a | Subnet | subnet- | 10.0.1.0/24, us-east-1a |
| biolab-private-a | Subnet | subnet- | 10.0.2.0/24, us-east-1a |
| biolab-igw | Internet gateway | igw- | |
| biolab-public-rt | Route table | rtb- | 0.0.0.0/0 → igw |
| biolab-private-rt | Route table | rtb- | local only |
| biolab-web-sg | Security group | sg- | 80 open, 22 team IP |
| biolab-ec2 | EC2 instance | i- | t3.small, AL2023 |
| biolab-data | EBS volume | vol- | gp3 10 GiB |
| biolab-data-YYYYMMDD | EBS snapshot | snap- | |
| biolab-sops-… | S3 bucket | (name) | BPA on, versioning on |

## Findings log (Reviews 1 and 2)

| ID | Date | Finding | Severity | Owner | Fix | Verified (date, by) |
|---|---|---|---|---|---|---|
| F1-1 | | | | | | |
