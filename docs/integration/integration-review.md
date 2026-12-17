# Integration reviews (task 1.3)

Owner: Bundle 1 lead. Purpose: make sure the six bundles' work fits together and that every brief requirement (R1–R8, T1–T8) has an owner and evidence **before** each milestone, not after.

| Review | When | Scope | Status |
|---|---|---|---|
| Review 0: design | 2026-12-05 | Proposal v2, task bundles v2, brief | **Done**: findings F0-1 to F0-12 below |
| Review 1: technical checkpoint | Before the Week 13 checkpoint | Local multi-container slice + EC2/VPC evidence | **Pre-run 2026-12-12, updated 2026-12-17 with the EC2 evidence**: 12 of 13 rows pass; 1.12 is partial (`equipment.index`, Bundle 5). Results and evidence below; walk through with the team |
| Review 2: final | Before the Week 14 submission | Everything in the brief | **Pre-run 2026-12-17**: 5 of 18 rows pass, 9 partial, 4 open (R7, C5, C8, C9). Run it again with the team before submitting |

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
| F0-1 | Two brief requirements have **no owner** in the task bundles: R4 *"explain the difference between container storage, Docker volumes and EBS"* and R4 *"data survives … an EC2 stop/start"*. | Major | Bundle 4 (Rietal) takes both: the explanation and the stop/start demo | Stop/start demo runs on EC2 once the EBS volume is mounted; explanation goes in report §3 | In progress (4.6): explanation done (`docs/deployment/storage-explained.md`); stop/start demo waits for the EBS volume (3.3) |
| F0-2 | The app runs in a container, so boto3 must reach IMDSv2 one network hop further than the host. With a metadata hop limit of 1, S3 calls fail with "Unable to locate credentials". | Blocker if hit | 2.4 | Launch with hop limit 2 (contracts §1); `integration_check.sh` verifies it | Mitigated |
| F0-3 | Pointing `PGDATA` at the EBS mount root fails: a new ext4 volume contains `lost+found` and `initdb` refuses a non-empty directory. | Blocker if hit | 3.3 / 4.3 | Use `/mnt/biolab-data/pgdata` (contracts §2); script verifies the bind mount | Mitigated |
| F0-4 | **Concurrent bookings deadlock.** Measured: with only the exclusion constraint, 8 simultaneous requests for one slot produced 161 deadlock errors in 100 rounds and a 7-second p95 wait. The 12-way test failed 4 of 5 runs. | Blocker | 1.4 | Lock the device row before checking (`FOR UPDATE`). Re-measured: 0 deadlocks, 0 double bookings, p95 23 ms. Test passes 8/8. See D4. | **Fixed** |
| F0-5 | `docker-entrypoint-initdb.d` scripts run only on an empty data directory, so editing `schema.sql` later does nothing on the live volume. | Major | All | Migration rule in `docs/database/schema.md` | Mitigated |
| F0-6 | Slim Python images and Windows have no time-zone database, so `zoneinfo("Africa/Cairo")` would crash. | Blocker if hit | 4.1 | `tzdata` pinned in `requirements.txt` | Fixed |
| F0-7 | Presigned URLs signed with lab credentials stop working when the session ends (brief §11). | Major (demo) | 6.4 | Demo script: generate the SOP link live, during the demo | Open (6.4) |
| F0-8 | The development login (no password) must never be enabled on EC2. | Blocker if hit | 4.2 / 2.7 | `ENABLE_DEV_LOGIN=0` in `.env.example`; script fails if it's on; 2.7 replaces the view | Mitigated |
| F0-9 | The proposal promises technicians can manage "availability windows". The schema has `equipment_availability`, and booking rules enforce it, but no page edits it yet. | Major | 5.7 | Include opening-hours editing in the equipment pages, or seed it and say so in the report | Open (5.7): `equipment.index` not registered yet (Review 1, row 1.12). If 5.7 doesn't land, cut FR-9 back to "seeded" in report §1 |
| F0-10 | Proposal diagram: generic "IAM Instance Role" (the Learner Lab can't create roles), no security-group rules, route tables, CIDRs or AZ, and no browser → S3 presigned flow. | Major | 1.2 | Final diagram `docs/architecture/architecture.svg` fixes all of these | Fixed |
| F0-11 | On Windows dev machines, `localhost` makes each PostgreSQL connection stall ~5 s (Docker Desktop answers on IPv6 `::1` slowly). Tests appeared to hang. | Minor | All | Use `127.0.0.1` in local URLs (tests and `run_dev.py` do) | Fixed |
| F0-12 | Brief R2 needs **one allowed and two blocked** network paths recorded with command, expected and actual results. | Major | 2.5 | Planned: allowed = browser → :80; blocked = `nc -zv <ip> 5432` from outside and SSH from a non-team IP (phone hotspot) | In progress (2.5), `docs/deployment/network-tests.md`: SSH from a non-team IP blocked (NET-02 PASS), team SSH allowed (NET-04 PASS), 5432 blocked (NET-03 preliminary pass, repeat with `db` running), browser → :80 (NET-01) waits for deployment (the port 80 rule was fixed 2026-12-14, F1-1) |

---

## Review 1 checklist: before the Week 13 technical checkpoint

The brief asks for: working local multi-container system, Dockerfile + Compose, EC2/VPC evidence, a vertical slice (request → app → data created/retrieved), and a list of remaining restrictions and risks.

| # | Check | Brief | Owner | How to verify | Result | Evidence |
|---|---|---|---|---|---|---|
| 1.1 | Repo created, `.gitignore` covers `.env`, `*.pem`, keys | R3 | S1 | `git check-ignore .env x.pem` prints both | Pass | `evidence/review1/1.1-1.11-secrets-and-env.txt` |
| 1.2 | `docker compose up -d --build` starts `app` and `db`, both healthy | R6 | 4.1 / 4.2 | `docker compose ps` | Pass: both healthy, `/health` → `{"database":"ok","status":"ok"}` | `evidence/review1/1.2-1.4-stack-and-schema.txt` |
| 1.3 | `db` has no `ports:`; app reaches it as `db:5432` | R2, R6 | 4.2 | `docker compose config` | Pass: no db port mapping, host connect to 5432 refused, `db` only on the internal `backend` network | `evidence/review1/1.2-1.4-stack-and-schema.txt` |
| 1.4 | Fresh volume loads `schema.sql` (constraints present) | 1.1 | 4.2 / 1.1 | `\d bookings` shows `no_overlapping_bookings` | Pass: exclusion constraint and both composite FKs present | `evidence/review1/1.2-1.4-stack-and-schema.txt` |
| 1.5 | Vertical slice: student acknowledges SOP, books a slot, sees it under My bookings; technician sees it on the schedule | Milestone B | 1.6 / 1.7 | Live, in a browser | Pass: stale v1 acknowledgement blocked booking, v2 acknowledged, 14:00–15:00 booked, listed for the student and on the technician's schedule | `evidence/review1/1.5-1.6-browser-run.txt`, `1.5a/b/c-*.jpg` |
| 1.6 | Overlap rejected with a clear message | 1.4 | 1.4 | Book an overlapping slot as a second student | Pass: picker marks 14:00–14:45 taken; forced 14:30–15:30 refused with "overlaps an existing booking (14:00-15:00)"; database still holds one booking | `evidence/review1/1.6-overlap-rejected.jpg`, `1.6-db-after-overlap.txt` |
| 1.7 | Booking survives `docker compose up -d --force-recreate` | T3 | 4.6 | Book, recreate, reload My bookings | Pass locally (12 Dec, named volume) and on EC2 (16 Dec, EBS bind mount): real bookings were unchanged after `--force-recreate` and after an EC2 stop/start | `evidence/review1/1.7-persistence-after-recreate.txt`, `evidence/T3/`, `evidence/ec2-run-2026-12-16.md` |
| 1.8 | `pytest` passes against a local PostgreSQL | 1.4 / 1.5 | 1.3 | `pytest` → all passed | Pass: 61 passed | `evidence/review1/1.8-pytest.txt` |
| 1.9 | VPC, subnets, route tables, IGW, SG exist with contract names | R2 | 2.2 / 2.3 | `aws ec2 describe-vpcs --filters Name=tag:Project,Values=biolab-portal` etc. | Pass. Security group checked on the instance by `integration_check.sh` (16 Dec, 21/21: no 5432 rule, SSH from one /32, port 80 open). VPC, subnets, route tables and IGW match contracts §1 in Bundle 2's records; an `aws ec2 describe-vpcs` listing is still to capture | `evidence/integration/check-20261216-1808.txt`, `docs/deployment/networking.md`, `security-groups.md` |
| 1.10 | EC2 launched with `LabInstanceProfile`, hop limit 2 | R1, R3 | 2.4 / 3.1 | `integration_check.sh` AWS section | Pass on the instance (16 Dec): instance profile `LabInstanceProfile`, hop limit 2, and the app container receives `LabRole` credentials | `evidence/integration/check-20261216-1808.txt` |
| 1.11 | `.env.example` lists every key in contracts §4, no real values | R6 | 4.2 | Diff against the contract table | Pass: all 11 keys, placeholders only | `evidence/review1/1.1-1.11-secrets-and-env.txt` |
| 1.12 | Endpoint names match contracts §5 (login, health, sops.open) | 1.3 | 2.7 / 3.7 / 4.7 | Click through the nav; booking page shows "Open SOP (PDF)" | Partial, re-run 17 Dec: 16 of 17 contract names registered; only `equipment.index` (5.7) is not built yet (F0-9). The six bonus endpoints are now in contracts §5 | `evidence/review1/1.12-endpoints-2026-12-17.txt` (first run: `1.12-endpoints.txt`) |
| 1.13 | Remaining access restrictions and risks written down | Milestone B | 1.3 | Short list in the checkpoint slides | Done | List below |

**How Review 1 was pre-run (2026-12-12).** Rows 1.1–1.8, 1.11 and 1.12 ran on a Linux machine (Docker Engine 29.9.3) with `docker compose -f compose.yaml -f compose.local.yaml`, the seeded local accounts, and Playwright (Chromium) for the browser rows. Rows 1.9 and 1.10 take Bundle 2's recorded results; capture the CLI output at the team walk-through. The run was AI-assisted for Bundle 1 (see the AI-assistance declaration). That machine's network needed an extra CA certificate while `pip` downloaded packages, so the image was built from a temporary copy of the Dockerfile with the certificate added to the throw-away builder stage only. The repository's `Dockerfile` was not changed, and the final image is unaffected.

### Remaining access restrictions and risks (row 1.13)

| # | Risk or restriction | Effect if ignored | Owner | Mitigation |
|---|---|---|---|---|
| K1 | Closed 2026-12-16: the bucket exists and the SOP upload, open and list pages are merged (PR #5). A real SOP upload through the app on EC2 (T4) is still to run | R5 and T4 fail; workflow 2 (publish SOPs) can't be shown; FR-6/FR-7 unmet | Bundle 3 | Build against contracts §5–§7 and `publish_sop_version()`; F1-8 |
| K2 | Closed 2026-12-16: the database runs on the EBS volume, and T3 passed on EC2 (container recreation and stop/start). The PostgreSQL restore from a snapshot (T5) is still to run | T3 on EBS, the stop/start demo (F0-1) and T5 snapshot/restore can't run | Bundle 3, then 4 | Follow `docs/deployment/ec2-session-runbook.md` §D |
| K3 | ~~Port 80 open only to one `/32`~~ Closed 2026-12-14 | Graders' browsers can't reach the app during the demo (R1) | Bundle 2 | F1-1 fixed: TCP 80 is open to `0.0.0.0/0`. `integration_check.sh` confirms it once the stack is deployed |
| K4 | Learner Lab can't create IAM roles or policies | No custom least-privilege role | Bundle 3 | Use `LabInstanceProfile`/`LabRole`; document its policy. Denied-action test: AWS Organizations `ListAccounts` → AccessDenied (`docs/storage/iam-permission-matrix.md`) |
| K5 | Lab sessions end after 4 h: instance stops, public IP changes, presigned URLs signed with session credentials stop working | Dead links and a wrong URL in the demo | Bundles 2, 6 | Record the new IP after each start (`public-ip-procedure.md`); generate SOP links live (F0-7) |
| K6 | Snapshot restore or CloudWatch may be blocked in the lab | T5 or R8 evidence missing | Bundles 3, 5 | Show the error; use the brief's pre-approved alternatives (`docker stats`, status checks) |
| K7 | Equipment and opening-hours pages (5.7) not built | FR-9 unmet | Bundle 5 | F0-9: build it, or describe opening hours as seeded in report §1 |
| K8 | Public IPv4 address, EBS snapshots and versioned S3 objects keep costing after the demo | Lab credit drains | Bundle 5 | Cost table and tested cleanup checklist (5.5/5.6); README teardown order |

## Review 2 checklist: before the Week 14 final submission

Run `integration_check.sh` on the deployed instance first; every line should be PASS.

### Requirements (brief §5)

| # | Requirement | Owner | Evidence expected | Result |
|---|---|---|---|---|
| R1 | AMI, type, Region/AZ + rationale; bootstrap steps; SG rules explained; endpoint reachable | 2.1 / 2.3 / 2.4 | report §3, `scripts/bootstrap*.sh`, T1 | Partial. AMI, type, Region/AZ and rationale (report §2–§3, D1); bootstrap script run (`docs/deployment/ec2-configuration.md`); SG rules explained (`security-groups.md`); app answered 200 from outside AWS on 16 Dec. Open: T1 evidence (`evidence/T1/` is empty), 2.x |
| R2 | Custom VPC, public + private subnet, route tables, IGW; private subnet has no IGW route; 1 allowed + 2 blocked paths with command/expected/actual | 2.2 / 2.5 | CLI output, T6 sheet | Partial. VPC, subnets, route tables and IGW in `docs/deployment/networking.md`; the private route table has no IGW route; allowed HTTP and blocked SSH and 5432 recorded (`network-tests.md`, `evidence/ec2-run-2026-12-16.md`). Open: T6 evidence files, the formal NET-01 run and a `describe-vpcs` listing, 2.5 |
| R3 | IAM matrix on LabRole; allowed + denied action; roles vs keys explained; no secrets in Git | 3.1 / 3.2 | matrix table, `create-user` AccessDenied output, script PASS | Partial. IAM matrix on LabRole: 21 actions allowed, Organizations `ListAccounts` denied (`docs/storage/iam-permission-matrix.md`); roles vs keys explained (report §3); no secrets in Git (CI and `integration_check.sh`). Open: the denied-action output in `evidence/T6/`, 3.1/3.2 |
| R4 | Separate EBS volume mounted by UUID; DB on it; survives recreation **and stop/start**; snapshot + restore; container storage vs volume vs EBS explained | 3.3 / 3.4 / 4.3 / (F0-1) | T3, T5, report paragraph | Partial. EBS volume mounted by UUID with the database on it; it survived container recreation and an EC2 stop/start (T3 pass); snapshot taken and restored at file level (`docs/storage/aws-storage-configuration.md`); storage explained (`docs/deployment/storage-explained.md`). Open: T5, restoring PostgreSQL from the snapshot, 3.4 |
| R5 | Private bucket, BPA on, versioning on, two versions of one object, presigned URL; why S3 vs EBS | 3.5 / 3.6 / 3.8 | `list-object-versions` output, T4 | Partial. Private bucket with Block Public Access, versioning and encryption (`integration_check.sh` 21/21); two versions and presigned URLs tested (`aws-storage-configuration.md` §3); S3 vs EBS in D2. Open: T4 through the app on EC2, with `list-object-versions` output in `evidence/T4/`, 3.6/3.7 |
| R6 | Custom Dockerfile + `.dockerignore`; Compose with 2 services; env, persistence, restart, health check; logs, recreation, clean deploy; 2 improvements + 1 measurement | 4.x | T2, T8, D3 measurement | Pass. Custom multi-stage Dockerfile and `.dockerignore`; Compose with `app` and `db` (plus the bonus profile); env, persistence, restart and health checks; logs, recreation and failure recovery (T2, T3, T8 pass); D3 measurement. The clean redeploy is tracked in C8 |
| R7 | ≥ 3 CLI operations across ≥ 2 services; 1 reusable script with comments, inputs, expected output, error handling; CLI vs Console | 5.1–5.3 | `scripts/`, T7 | Open. No AWS CLI automation script in `scripts/` yet; T7 pending, 5.1–5.3 |
| R8 | Metrics/status/logs captured; failure scenario + recovery; cost table + hidden charges; tested cleanup checklist | 5.4–5.6 / 4.6 | T8, cost table, checklist with rehearsal date | Partial. Status, logs and a failure with recovery shown (T8 pass; `integration_check.sh`); README has a teardown section. Open: cost table with hidden charges and a tested cleanup checklist, 5.4–5.6 |

### Research (brief §6)

| # | Check | Owner | Result |
|---|---|---|---|
| D | ≥ 3 decision records, each with all 7 fields, ≥ 2 alternatives, ≥ 1 source; ≥ 1 with a measurement; evidence labelled measured / estimated / opinion | 2.8 / 3.8 / 4.8, compiled by 1.9 | Pass (2026-12-17): `python scripts/check_decision_records.py` → D1–D4 all OK; D3 and D4 include measurements. D1, D2 and D3 are each a little over one page (1.2, 1.2, 1.4) |

### Deliverables (Milestone C)

| # | Deliverable | Owner | Result |
|---|---|---|---|
| C1 | Source, requirements, Dockerfile(s), `compose.yaml`, `.dockerignore`, `.env.example` | 4.x | Pass: all present; CI builds the image and validates the Compose files |
| C2 | README: prerequisites, local start, AWS deployment, testing, troubleshooting, teardown | 6.2 / 5.10 | Pass (draft): README has prerequisites, local start, AWS deployment, testing, troubleshooting and teardown, plus the bonus. Confirmed only once C8 succeeds |
| C3 | Architecture diagram matches the **deployed** resources (fill the inventory below; names, CIDRs and ports agree) | 1.2 | Pass (2026-12-17): the diagram matches the inventory (names, CIDRs, ports 80/22/443, the volume and the bucket) |
| C4 | Config evidence, scripts, representative logs, backup/restore evidence in `evidence/` | all | Partial: `evidence/T2/`, `T3/`, `T8/` and `integration/` are filled; `T1/`, `T4/`, `T5/`, `T6/` and `T7/` are empty |
| C5 | Report 5–10 pages in the recommended structure | 6.7 (+1.8, 1.9, 5.9, 6.5, 6.6) | Open: sections 1–5 measure 13.9 A4 pages (section 4 alone 5.2) and section 6 is not written yet; the brief asks for about 5–10 |
| C6 | Test sheet T1–T8 complete (goal, steps, expected, actual, pass/fail, date, evidence ref) | 6.1 / 6.8 | Partial: T2, T3 and T8 pass; T1, T4, T5, T6 and T7 pending (`docs/testing/test-sheet.md`) |
| C7 | Cost analysis, references, contribution table, AI-assistance declaration | 5.5 / 6.3 | Partial: contribution table and AI-assistance declaration (`docs/testing/ai-assistance-declaration.md`) in place; cost analysis and report section 6 missing |
| C8 | Clean redeploy from the README on a fresh instance succeeded | 6.9 / 4.5 | Open: clean redeploy not run yet, 6.9 |
| C9 | Demo script rehearsed twice, everyone speaks, presigned link generated live | 6.4 | Open: demo script written (`docs/testing/demo-script.md`); rehearsals not recorded yet |

## Deployed resource inventory (fill in after deployment, for C3)

Filled 2026-12-12 from Bundle 2's records (`docs/deployment/networking.md`, `security-groups.md`, `ec2-configuration.md`, all dated 2026-12-11); security group rechecked 2026-12-14 against Bundle 2's update. EBS and S3 rows added 2026-12-16 from Bundle 3's records (`docs/storage/aws-storage-configuration.md`). Security group and bonus DNS name updated 2026-12-17; the instance's checks are in `evidence/integration/`. Confirm with `aws ec2 describe-*` output at Review 2.

| Name tag | Type | AWS ID | Notes |
|---|---|---|---|
| biolab-vpc | VPC | vpc-06690d06b0e10789c | 10.0.0.0/16 |
| biolab-public-a | Subnet | subnet-0d0cf4918c8875572 | 10.0.1.0/24, us-east-1a, auto-assign public IPv4 on |
| biolab-private-a | Subnet | subnet-04c08a7bb5c958266 | 10.0.2.0/24, us-east-1a, no public IPv4 |
| biolab-igw | Internet gateway | igw-0db61a6dbe6918a68 | attached to biolab-vpc |
| biolab-public-rt | Route table | rtb-0dbf9eab0bc512227 | 0.0.0.0/0 → igw; associated with biolab-public-a |
| biolab-private-rt | Route table | rtb-049aa23c1120e6ae6 | local only; associated with biolab-private-a |
| (main, unnamed) | Route table | rtb-0829bcf0344255bad | VPC default, local only, no subnet associated |
| biolab-web-sg | Security group | sg-05371a44031c388e2 | 22 from team IP /32; 80 from 0.0.0.0/0 (changed from one /32 on 2026-12-14, F1-1); 443 from 0.0.0.0/0 for the bonus proxy (added 2026-12-17); no 5432 |
| biolab-ec2 | EC2 instance | i-08b83b1807e7954af | t3.small, AL2023 `ami-00be561c77abfcb70`, private 10.0.1.59, LabInstanceProfile, IMDSv2 required, hop limit 2 |
| biolab-data | EBS volume | vol-0c26563ee499be224 | gp3 10 GiB, us-east-1a, encrypted; mounted at `/mnt/biolab-data` by UUID (3.3) |
| biolab-data-20261216 | EBS snapshot | snap-02a9546e7c340b9a4 | Of `biolab-data`; restore to a new volume verified at file level (3.4) |
| biolab-sop-documents-23102371 | S3 bucket | biolab-sop-documents-23102371 | BPA on, versioning on, SSE-S3 encryption (3.5); name differs from the plan (F1-11) |
| biolab-mcp.duckdns.org | DNS name (DuckDNS, bonus) | — | Points at the instance's public IP; updated at every boot by `scripts/duckdns/` (no Elastic IP in the Learner Lab) |

## Findings log (Reviews 1 and 2)

| ID | Date | Finding | Severity | Owner | Fix | Verified (date, by) |
|---|---|---|---|---|---|---|
| F1-1 | 2026-12-12 | Security group `biolab-web-sg` allows TCP 80 from one `/32` only. Contracts §1, the diagram and report §2 say `0.0.0.0/0`, and the graders must reach the app in the demo (R1). Bundle 2 flagged it for team confirmation | Blocker (demo) | Menna (2.3) | Change the port 80 source to `0.0.0.0/0`. `integration_check.sh` now checks it | Fixed 2026-12-14, Menna: rule changed and checked in the AWS Console (`security-groups.md` §2, change history). CLI confirmation with `integration_check.sh` at deployment |
| F1-2 | 2026-12-12 | Bundle 2's docs and D1 say the instance is administered through **SSM Session Manager**; the diagram (flow 6) and report §2.3 show SSH only | Major | 1.2 / 2.4 | Team confirms what the demo uses. If SSM: add it to the diagram and report (it needs no inbound port, which strengthens R1) and keep SSH as the documented fallback | Closed 2026-12-17: the EC2 deployment was run through Session Manager (`evidence/ec2-run-2026-12-16.md`), and SSH is tested as the fallback (NET-04, NET-05). Diagram and report show both |
| F1-3 | 2026-12-12 | Diagram showed one Compose network, "backend (bridge)"; `compose.yaml` has `backend` (internal, no outbound) and `frontend` | Minor | 1.2 | Diagram (SVG + PNG) and report §2.2 updated | Fixed 2026-12-12, Bundle 1 |
| F1-4 | 2026-12-12 | Report §4 still listed D1 and D3 as pending. The compiler kept only the first line of wrapped bullets (D1's measurement was cut off) and summarised D3's choice as "D."; `md_to_docx.py` turned wrapped bullet lines into separate paragraphs | Major | 1.9 | Both scripts fixed; §4 recompiled (Markdown and Word); sections 1–2 output checked identical | Fixed 2026-12-12, Bundle 1 |
| F1-5 | 2026-12-12 | `integration_check.sh` missed an All-traffic inbound rule (it has no port number) when checking 5432 and SSH, missed SSH open over IPv6, and did not check port 80 | Minor | 1.3 | Queries fixed and tested offline against sample security groups; port 80 check added | Fixed 2026-12-12, Bundle 1 |
| F1-6 | 2026-12-12 | Report §2 called the EC2 setup "proposed" and described T6 only in the future tense | Minor | 1.8 | Updated to the deployed instance and the network tests already passed; Word version rebuilt | Fixed 2026-12-12, Bundle 1 |
| F1-7 | 2026-12-12 | Decision record D2 (EBS vs S3) is still the template | Major (not a blocker: D1, D3, D4 meet the three-record minimum) | Eyad (3.8) | Write it, then run `python scripts/check_decision_records.py --compile --docx` | Fixed 2026-12-17, Bundle 1: D2 merged with PR #5; section 4 recompiled with D1–D4 |
| F1-8 | 2026-12-12 | No S3 integration in the app: `sops.upload`, `sops.open`, `sops.index` not registered (row 1.12) | Blocker (R5, T4, FR-6/7) | Bundle 3 (3.6/3.7), 5.8 | See K1 | Fixed 2026-12-16 (PR #5 merged). Row 1.12 re-run 2026-12-17: 16 of 17 names registered |
| F1-9 | 2026-12-14 | Branch `bonus/mcp-server` (Rietal, not merged) changes Bundle 1 artefacts. It adds an `api_tokens` table to `db/schema.sql`, two Compose services (`mcp`, `agent`, profile `bonus`, `frontend` network only), four JSON endpoints (`/api/me`, `/api/equipment`, `/api/bookings/mine`, `/api/bookings/<id>/cancel`), bearer-token sign-in on `/api/` with no CSRF check for token requests, and six optional `.env` keys. Deploying it over HTTPS also needs a reverse proxy and port 443 in `biolab-web-sg` (`docs/bonus/mcp-design.md` on that branch). None of these is in the ER diagram, the architecture diagram or contracts §1, §3–§6 | Minor (bonus only; core app unchanged when the profile is off) | 1.1 / 1.2 / 1.3 after merge; 2.3 for port 443 | If it is merged: add `api_tokens` to the ER diagram and `docs/database/schema.md`, the two services to the diagram, and the endpoints, keys and port 443 to the contracts. Checked 2026-12-14: on that branch the full test suite passes (87 tests) and every existing booking test still passes | Fixed 2026-12-17, Bundle 1: the bonus is merged. ER diagram and `schema.md` show `api_tokens`; contracts §1 and §3–§6 list port 443, the bonus services, keys, endpoints and token sign-in; the architecture diagram shows the 443 rule and the bonus services on `frontend` |
| F1-10 | 2026-12-15 | Bundle 1's report parts were too long for the brief (report about 5–10 pages, each decision record one page or less): §1–2 measured 4.4 pages and D4 1.4 pages on A4. Two tool faults hid it: `md_to_docx.py` gave every table equal-width columns in LibreOffice and Google Docs, and `check_decision_records.py` allowed 650 words per page | Major (C5) | 1.8 / 1.9 | Cut the text, move the ER diagram to Appendix A, set the table grid widths, and replace the word limit with a page estimate calibrated against PDF renders | Fixed 2026-12-15, Bundle 1: §1 0.9, §2 2.6, D4 0.85 pages |
| F1-11 | 2026-12-16 | The S3 bucket was created as `biolab-sop-documents-23102371`, not the contract's `biolab-sops-<team-suffix>`. Nothing breaks: the app and `integration_check.sh` read the name from `S3_BUCKET` | Minor | 1.3 | Contracts §1 and §4 now give the real name | Fixed 2026-12-16, Bundle 1 |
