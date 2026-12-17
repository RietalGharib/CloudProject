
# Contribution log

Each member adds a row when they finish a task (brief §3: member, task, date, commit/evidence). Keep it weekly; task 6.3 owns the final table.

| Member | Task | Date | Commit / evidence |
|---|---|---|---|
| Wessam Elhaddad (23101877) | 1.1 Database schema + ER diagram | 2026-12-05 | `db/schema.sql`, `docs/database/schema.md`, `docs/database/er-diagram.svg` |
| Wessam Elhaddad (23101877) | 1.2 Final AWS architecture diagram | 2026-12-05 | `docs/architecture/architecture.svg` / `.png` |
| Wessam Elhaddad (23101877) | 1.3 Integration: contracts, Review 0 (design review), Review 1/2 checklists, check script | 2026-12-05 | `docs/integration/contracts.md`, `docs/integration/integration-review.md`, `scripts/integration_check.sh` |
| Wessam Elhaddad (23101877) | 1.4 Booking conflict check (device lock + overlap query + exclusion constraint) | 2026-12-05 | `app/bookings/service.py`, `tests/test_booking_rules.py`, `tests/test_concurrency.py` |
| Wessam Elhaddad (23101877) | 1.5 Version-specific SOP acknowledgement gate | 2026-12-05 | `app/sop_gate/`, `tests/test_sop_gate.py` |
| Wessam Elhaddad (23101877) | 1.6 Booking page UI (book, my bookings, cancel) | 2026-12-05 | `app/bookings/routes.py`, `app/templates/bookings/`, `docs/ui/booking-page.jpg`, `docs/ui/sop-gate.jpg` |
| Wessam Elhaddad (23101877) | 1.7 Technician schedule page UI (day/week, cancel with reason) | 2026-12-05 | `app/technician/`, `app/templates/technician/schedule.html`, `docs/ui/technician-schedule-day.jpg` |
| Wessam Elhaddad (23101877) | 1.8 Report: Introduction + Architecture | 2026-12-05 | `report/01-introduction.md`, `report/02-architecture.md`, `report/build/sections-1-2-introduction-architecture.docx` |
| Wessam Elhaddad (23101877) | 1.9 Research section: D4 record with measurement, template, checker/compiler | 2026-12-05 | `docs/decisions/D4-booking-conflict-enforcement.md`, `experiments/booking_race.py`, `scripts/check_decision_records.py` |
| Rietal Kamal (23101565) | Repository set-up: import Bundle 1, `.gitattributes` (LF endings for Linux scripts) | 2026-12-10 | `.gitattributes`, first commit |
| Rietal Kamal (23101565) | 4.7 `GET /health` endpoint (200 / 503) + tests | 2026-12-10 | `app/health.py`, `tests/test_health.py` |
| Rietal Kamal (23101565) | 4.1 Dockerfile (multi-stage, slim, non-root) + `.dockerignore` | 2026-12-10 | `Dockerfile`, `.dockerignore` |
| Rietal Kamal (23101565) | 4.2 `compose.yaml` (app + db, db unpublished, internal network, health checks, restart, read-only app) + `compose.local.yaml` + `.env.example` | 2026-12-10 | `compose.yaml`, `compose.local.yaml`, `.env.example` |
| Rietal Kamal (23101565) | 4.5 Deploy script with pre-flight checks (EBS mounted, dev login off) | 2026-12-10 | `scripts/deploy.sh` |
| Rietal Kamal (23101565) | **R1 bootstrap steps (Bundle 2 area, 2.1/2.4, taken over)**: Docker, Compose and Buildx installation script for Amazon Linux 2023. Script subsequently executed on EC2 by Menna on 2026-12-11 | 2026-12-10 | `scripts/bootstrap_ec2.sh`, `docs/deployment/ec2-configuration.md` |
| Rietal Kamal (23101565) | 4.6 Local verification: vertical slice, persistence after `--force-recreate`, crash auto-restart, 503 when db stopped | 2026-12-10 | `docs/deployment/local-verification.md` |
| Rietal Kamal (23101565) | 4.8 Decision record D3 with image measurement | 2026-12-10 | `docs/decisions/D3-base-image-build.md`, `experiments/docker/`, `experiments/results/image_comparison.csv` |
| Rietal Kamal (23101565) | **2.7 (Bundle 2 task, taken over)** Email + password login, logout, login throttling, account commands (`create-user`, `set-password`, `list-users`) + 20 tests | 2026-12-10 | `app/auth.py`, `app/cli.py`, `app/templates/auth/login.html`, `tests/test_auth.py` |
| Rietal Kamal (23101565) | **F0-1 storage explanation (proposed for Bundle 3 / 3.3, taken over)**: container storage vs Docker volumes vs EBS, for report §3 | 2026-12-10 | `docs/deployment/storage-explained.md` |
| Rietal Kamal (23101565) | **README first version (6.2 area, Ammar; draft to extend)**: prerequisites, local start, AWS deployment, testing, troubleshooting, teardown. Repository made GitHub-ready (executable scripts) | 2026-12-10 | `README.md` |
| Menna Allah Abd El Nasser (23101603) | 2.1 EC2 configuration selection and rationale: us-east-1, us-east-1a, Amazon Linux 2023, t3.small, x86_64 | 2026-12-11 | `docs/deployment/ec2-configuration.md` |
| Menna Allah Abd El Nasser (23101603) | 2.2 Custom VPC, public and private subnets, route tables, internet gateway, resource tagging and VPC Resource Map verification | 2026-12-11 | `docs/deployment/networking.md` |
| Menna Allah Abd El Nasser (23101603) | 2.3 Security group `biolab-web-sg`: initial HTTP and SSH source restrictions, no PostgreSQL inbound rule, outbound rule verification | 2026-12-11 | `docs/deployment/security-groups.md` |
| Menna Allah Abd El Nasser (23101603) | 2.4 EC2 launch and configuration: public subnet, IMDSv2 required, hop limit 2, LabInstanceProfile, SSM administrative access and successful execution of the team bootstrap script. Docker, Compose and Buildx verified. Application deployment pending | 2026-12-11 | `docs/deployment/ec2-configuration.md`, `scripts/bootstrap_ec2.sh` |
| Menna Allah Abd El Nasser (23101603) | 2.5 Preliminary network tests: authorized SSH allowed, unauthorized SSH blocked, external PostgreSQL TCP connection blocked before database deployment. HTTP and final database isolation tests pending | 2026-12-11 | `docs/deployment/network-tests.md` |
| Menna Allah Abd El Nasser (23101603) | 2.6 Controlled EC2 stop/start: public IPv4 reassignment, private IPv4 and instance identity persistence, 3/3 status checks, SSM reconnection, Docker tooling persistence and authorized SSH connectivity verified | 2026-12-11 | `docs/deployment/public-ip-procedure.md`, `docs/deployment/ec2-configuration.md`, `docs/deployment/network-tests.md` |
| Menna Allah Abd El Nasser (23101603) | 2.8 Decision record D1: EC2 vs managed compute (AWS Fargate), alternatives, supporting sources, measured infrastructure evidence and decision record checker validation | 2026-12-11 | `docs/decisions/D1-ec2-vs-managed-compute.md`, `scripts/check_decision_records.py` |
| Rietal Kamal (23101565) | EC2 session runbook: trial run, EBS mount, deploy, T2/T3/T8 and stop/start with evidence commands; commands dry-run locally | 2026-12-12 | `docs/deployment/ec2-session-runbook.md` |
| Rietal Kamal (23101565) | **Fix in Bundle 1 code (`app/db.py`, Wessam):** close the DB pool at exit, so the app stops in ~1 s instead of ~30 s and crash restarts are immediate | 2026-12-12 | `app/db.py`, `docs/deployment/local-verification.md` |
| Wessam Elhaddad (23101877) | 1.3 Review 1 pre-run: local rows 1.1–1.8, 1.11, 1.12 run with evidence; risks K1–K8; deployed inventory filled from Bundle 2 records; findings F0 statuses updated, F1-1 to F1-8 logged | 2026-12-12 | `docs/integration/integration-review.md`, `evidence/review1/` |
| Wessam Elhaddad (23101877) | 1.2 / 1.8 Diagram shows both Compose networks (F1-3); report §2 updated to the deployed instance (F1-6), Word version rebuilt | 2026-12-12 | `docs/architecture/architecture.svg` / `.png`, `report/02-architecture.md`, `report/build/sections-1-2-introduction-architecture.docx` |
| Wessam Elhaddad (23101877) | 1.9 / 1.3 Fixes: decision-record compiler and Word converter kept only the first line of wrapped bullets (F1-4), §4 recompiled with D1, D3, D4; `integration_check.sh` catches All-traffic rules, IPv6 SSH and checks port 80 (F1-5) | 2026-12-12 | `scripts/check_decision_records.py`, `scripts/md_to_docx.py`, `report/04-research-and-tradeoffs.md`, `scripts/integration_check.sh` |
| Menna Allah Abd El Nasser (23101603) | 2.3 Security group update: HTTP TCP 80 changed to 0.0.0.0/0, SSH TCP 22 restriction retained, no PostgreSQL inbound rule. Updated inbound rules verified in AWS Console and aligned with integration contract | 2026-12-14 | `docs/deployment/security-groups.md`, `docs/deployment/networking.md` |
| Menna Allah Abd El Nasser (23101603) | Bundle 2 documentation synchronization: updated EC2 configuration, networking, security groups, network tests and public IP procedure to reflect the revised HTTP policy while preserving historical test results | 2026-12-14 | `docs/deployment/ec2-configuration.md`, `docs/deployment/networking.md`, `docs/deployment/security-groups.md`, `docs/deployment/network-tests.md`, `docs/deployment/public-ip-procedure.md` |
| Menna Allah Abd El Nasser (23101603) | 2.7 Local authentication verification: successful Docker deployment and health checks, student and technician login, role-based access restrictions, logout, protected page redirects and login throttling. All 6 manual scenarios and 20 automated authentication tests passed in an isolated test environment (automated execution time: 4.27 seconds). Results and security limitations documented. No authentication source-code changes required | 2026-12-14 | `docs/deployment/local-verification.md`, `tests/test_auth.py`, `local-auth-automated-tests.png` (local evidence) |
| Wessam Elhaddad (23101877) | 1.3 Integration review update: F1-1 closed after Bundle 2's port 80 fix; branch `bonus/mcp-server` checked against Bundle 1 artefacts (schema, diagram, contracts) and logged as F1-9; its test suite run (87 passed) | 2026-12-14 | `docs/integration/integration-review.md` |
| Wessam Elhaddad (23101877) | 1.8 / 1.9 Report length (F1-10): §1–2 cut from 4.4 to 3.5 pages, ER diagram moved to Appendix A, D4 cut to one page; Word converter table widths and record-checker page estimate fixed; diagram and §2 show Session Manager (F1-2); Bundle 1 deliverable rebuilt | 2026-12-15 | `report/`, `docs/decisions/D4-booking-conflict-enforcement.md`, `scripts/md_to_docx.py`, `scripts/check_decision_records.py`, `docs/architecture/` |
| Ammar Mahmoud (23102389) | CI/CD pipeline, SonarCloud & automated tests: GitHub Actions workflow (`ruff` lint, LF check, PostgreSQL 16 schema+seed check, `pytest` with >=85% coverage gate, decision-record validation, secret/Compose hygiene, Docker build smoke check, SonarCloud analysis) and 14 additional API, CLI, config, routing, and hygiene tests | 2026-12-16 | `.github/workflows/ci.yml`, `sonar-project.properties`, `tests/test_api_and_hygiene.py` |
| Ammar Mahmoud (23102389) | 6.1, 6.2, 6.3, 6.4 (draft), 6.8 Testing documentation & evidence structure: T1–T8 verification test sheet template, `evidence/<test-id>/` directory layout and capture rules, 12–15 min team demo script draft (rehearsals pending EC2), AI-assistance declaration, and README testing & CI documentation update | 2026-12-16 | `docs/testing/test-sheet.md`, `docs/testing/demo-script.md`, `docs/testing/ai-assistance-declaration.md`, `evidence/README.md`, `README.md` |
| Eyad Ahmed (23102371) | 3.1 IAM instance role verification, LabInstanceProfile and IMDSv2 configuration | 2026-12-16 | `docs/storage/iam-permission-matrix.md` |
| Eyad Ahmed (23102371) | 3.2 IAM allowed and denied operations verified using EC2 role credentials | 2026-12-16 | `docs/storage/iam-permission-matrix.md` |
| Eyad Ahmed (23102371) | 3.3 Encrypted 10 GiB gp3 EBS volume, ext4 filesystem, UUID-based persistent mount and PostgreSQL data directory | 2026-12-16 | `docs/storage/aws-storage-configuration.md` |
| Eyad Ahmed (23102371) | 3.4 EBS snapshot creation, restoration, SHA-256 integrity verification and temporary recovery volume cleanup | 2026-12-16 | `docs/storage/aws-storage-configuration.md` |
| Eyad Ahmed (23102371) | 3.5 Private S3 bucket, versioning, encryption, public access blocking and previous object version retrieval | 2026-12-16 | `docs/storage/aws-storage-configuration.md` |
| Eyad Ahmed (23102371) | 3.6 Presigned URL access and expiration verification | 2026-12-16 | `app/sop_gate/storage.py`, `docs/storage/aws-storage-configuration.md` |
| Eyad Ahmed (23102371) | 3.7 SOP upload and version-specific download backend, technician authorization, PDF validation and initial SOP interface. All 16 storage unit tests and local authorization checks passed. Final AWS application integration pending | 2026-12-16 | `app/sop_gate/storage.py`, `app/sops/`, `app/templates/sops/`, `tests/test_s3_storage.py`, `app/__init__.py` |
| Eyad Ahmed (23102371) | 3.8 Decision record D2: EBS vs S3, alternatives, measured evidence, official sources and decision checker validation | 2026-12-16 | `docs/decisions/D2-ebs-vs-s3.md` |
| Eyad Ahmed (23102371) | 3.9 Preliminary T4, T5 and T6 storage and IAM verification, local SOP tests and configuration documentation. Final deployed application tests pending | 2026-12-16 | `docs/storage/`, `docs/testing/test-sheet.md` |
| Wessam Elhaddad (23101877) | 1.3 / 1.8 Integration update after Bundle 3 created the storage: inventory filled with the EBS volume, snapshot and S3 bucket; contracts updated to the real bucket name (F1-11); risks K1/K2 and findings F1-7/F1-8 updated; report §2.1 deployment status updated | 2026-12-16 | `docs/integration/integration-review.md`, `docs/integration/contracts.md`, `report/02-architecture.md` |
| Rietal Kamal (23101565) | **Integration after merging PRs #5 and #2:** merged both into `main` (conflicts in `app/__init__.py` and `CONTRIBUTIONS.md` resolved, all rows kept); test sheet T6 row repaired and T4–T6 procedures combined (Ammar's exact commands + Eyad's measured results); SOP page restyled with the app's existing styles; retired equipment hidden from SOP upload and refused by the server; Flask upload limit (11 MB) with a clear 413 page; missing final newlines added | 2026-12-16 | `docs/testing/test-sheet.md`, `app/sops/routes.py`, `app/templates/sops/index.html`, `app/config.py`, `app/templates/error.html` |
| Rietal Kamal (23101565) | **4.5 / 4.3 / T2 / T3 / T8 on EC2:** first real deployment on `biolab-ec2` through Session Manager (repo at `/opt/biolab-portal`, `.env` with secrets generated on the instance, `deploy.sh`); database confirmed on the EBS volume; T2, T3 (container recreation and EC2 stop/start), T8a/T8b passed; integration check 20/21 with the one fail a false positive, fixed in `integration_check.sh` | 2026-12-16 | `evidence/ec2-run-2026-12-16.md`, `evidence/T2/`, `evidence/T3/`, `evidence/T8/`, `evidence/integration/` |
| Ammar Mahmoud (23102389) | 6.1 Test sheet EC2 sync: recorded verified EC2 pass results and evidence paths for T2, T3, T8, and the 21/21 integration check, plus partial EC2 status for T1 and T6 | 2026-12-16 | `docs/testing/test-sheet.md` |
| Ammar Mahmoud (23102389) | 6.5, 6.6 Report drafts: Section 3 (Implementation — EC2, VPC, IAM, EBS, S3, storage-layer comparison, Docker/Compose) and Section 5 (Verification & recovery — CI/CD, 21/21 integration check, T1–T8 summary, failure drills, lab limitations), with explicit Bundle 5/T7 placeholder | 2026-12-16 | `report/03-implementation.md`, `report/05-verification-and-recovery.md` |
| Wessam Elhaddad (23101877) | 1.1 / 1.2 / 1.3 / 1.8 / 1.9 Update after the EC2 deployment and the bonus merge: `api_tokens` added to the ER diagram and schema doc; architecture diagram and report §2 show the 443 rule and the bonus services on `frontend`; contracts cover the bonus services, keys, endpoints and token sign-in, and mark the SOP pages done; Review 1 updated with the EC2 evidence (12 of 13 rows pass) and findings F1-2, F1-7, F1-8, F1-9 closed; §4 recompiled with D2; review of the bonus code for Bundle 4; full Bundle 1 review: S3 bucket name and encryption fixed in the diagram, IAM denied-action test corrected in report §2.4, Review 2 pre-run (5 of 18 pass) | 2026-12-17 | `docs/database/`, `docs/architecture/`, `docs/integration/`, `report/02-architecture.md`, `report/04-research-and-tradeoffs.md`, `evidence/review1/1.12-endpoints-2026-12-17.txt` |
| Ammar Mahmoud (23102389) | 6.7 / R7 AWS CLI automation & final report assembly: reusable `scripts/aws_ops.sh` (`status`, `snapshot`, `s3-check`, `cleanup-check`) with unit tests (`tests/test_aws_ops.py`), Report Section 6 (cost, cleanup, CLI vs Console, reflection, conclusion), updated §3.5, AWS evidence capture guide, and compiled `report/build/BioLab-Portal-Final-Report.docx` | 2026-12-17 | `scripts/aws_ops.sh`, `tests/test_aws_ops.py`, `report/06-cost-reflection-and-conclusion.md`, `report/03-implementation.md`, `docs/testing/aws-evidence-commands.md`, `report/build/BioLab-Portal-Final-Report.docx` |
| Ammar Mahmoud (23102389) | 6.1, 6.6, 6.7, 6.8 Final Bundle 6 synchronization: integrated 20 live EC2 screenshots for T1 (16) and T6 (4) from `bundle2/final-verification`, updated `docs/testing/test-sheet.md` and `report/05-verification-and-recovery.md` (T1/T2/T3/T6/T8 EC2 Pass), and rebuilt `report/build/BioLab-Portal-Final-Report.docx` with PR #11's updated diagrams and Sections 1–6 | 2026-12-17 | `evidence/T1/`, `evidence/T6/`, `docs/testing/test-sheet.md`, `report/05-verification-and-recovery.md`, `report/build/BioLab-Portal-Final-Report.docx` |
| Ammar Mahmoud (23102389) | 6.1, 6.7, 6.8, T4/T5/T7 live EC2 verification: ran `scripts/aws_ops.sh` (`status`, `s3-check`, `snapshot --dry-run`, live `snapshot` → `snap-09db52ea97018acfd`, `cleanup-check`) on EC2 (`i-056fd49074ad0a000`), committed 6 live EC2 screenshots under `evidence/T4/`, `T5/`, and `T7/`, marked T1–T8 as **8/8 EC2 Pass**, and rebuilt final `report/build/BioLab-Portal-Final-Report.docx` | 2026-12-17 | `evidence/T4/`, `evidence/T5/`, `evidence/T7/`, `docs/testing/test-sheet.md`, `report/05-verification-and-recovery.md`, `report/build/BioLab-Portal-Final-Report.docx` |

## Bundle 2 Remaining Validation

The following activities remain pending and are not recorded as completed contributions:

- Task 2.4: ~~Final EC2 application deployment and runtime integration validation.~~ Done on 2026-12-16 by Rietal Kamal with Menna's agreement (deployment, T2/T3/T8 and the 21/21 integration check; `evidence/ec2-run-2026-12-16.md`).
- Task 2.5: Final PostgreSQL isolation test against the running database. (Public HTTP connectivity and application response were shown on 2026-12-16: `/health` and `/login` returned 200 from outside AWS.)
- Task 2.7: Final student and technician authentication and role-based access verification on EC2. Local verification completed successfully (6/6 manual scenarios and 20/20 automated tests passed on 2026-12-14).
- Task 2.9: Final T1 and T6 test evidence.

The application has been deployed on EC2 with its data on the Bundle 3 EBS volume (2026-12-16).

The team GitHub repository was successfully cloned to Menna's local development computer on 2026-12-14.
## Bundle 3 Remaining Validation

- Verify that the deployed application container obtains temporary AWS credentials through LabRole.
- Upload two actual SOP PDF versions through the deployed technician interface.
- Verify PostgreSQL stores the corresponding S3 VersionIds.
- Verify direct unauthenticated S3 object access is denied.
- Verify version-specific PDF downloads through application-generated presigned URLs.
- Verify acknowledgement enforcement after publishing a new SOP revision.
- Verify PostgreSQL persistence across container recreation and EC2 stop/start with Bundles 2 and 4.
- Commit final T4, T5 and T6 evidence.
- Coordinate completion of the SOP interface with Bundle 5.

The EBS and S3 infrastructure has been configured.
Snapshot restoration was verified using a synthetic file.
Actual PostgreSQL recovery has not yet been tested.

## Evidence and Commit References

Evidence paths identify the relevant implementation and documentation files.

The local authentication screenshot is retained as local evidence and has not yet been uploaded to the repository.

Commit hashes should be added or used to replace evidence references as required by the final contribution table.

Use:

```bash
git log --oneline -- <path>
```

Do not record unverified commit hashes or mark pending runtime tests as completed.

Task 6.3 owns the final contribution table.

## Bonus work (optional, not part of the required project)

The rows above are the required project. The rows below are the optional bonus (AI agent and MCP server, up to
10 bonus marks). The bonus code only runs with the Compose profile `bonus`; the required project does not depend on it.

| Member | Task | Date | Commit / evidence |
|---|---|---|---|
| Rietal Kamal (23101565) | **Bonus (team-wide, taken on by Bundle 4): MCP server, part 1.** Per-user API tokens (hashed, CLI create/list/revoke) and JSON endpoints in the app; MCP server container with 7 typed tools (5 read, 2 write), bearer-token auth (401), per-user scoping through the app, tool-call logging, no database access; optional Compose profile `bonus`. 15 new tests (76 total); end-to-end MCP client test passed locally | 2026-12-14 | `mcp_server/`, `app/api_tokens.py`, `app/bookings/api.py`, `db/migrations/001_api_tokens.sql`, `tests/test_api_tokens.py`, `docs/bonus/mcp-design.md` |
| Rietal Kamal (23101565) | **Bonus: in-app AI agent (part 2).** Agent service (Gemini free tier) that discovers its tools from the MCP server and runs them in a loop (limits on rounds, calls and time; retries and backup models when the free tier is busy); Assistant page in the portal that gives the agent a one-request token for the signed-in user and deletes it afterwards; API times now sent in lab time (an AI read UTC times as local). 11 new tests (87 total). Real end-to-end runs: 3-call booking, SOP refusal, cross-user cancel refused, 6-call booking move from the web page | 2026-12-14 | `agent_service/`, `app/assistant.py`, `app/templates/assistant.html`, `app/static/js/assistant.js`, `tests/test_assistant.py`, `docs/bonus/mcp-design.md` |
| Rietal Kamal (23101565) | **Bonus: Codex portability test.** Connected the Codex desktop app (free ChatGPT plan) to the MCP server with a bearer token from an environment variable; Codex listed the tools and ran read, booking and cancel calls as the token's user. Fixed MCP/agent logging so every tool call is logged with a timestamp. Codex steps documented | 2026-12-15 | `docs/bonus/mcp-design.md`, `mcp_server/server.py`, `agent_service/server.py` |
| Rietal Kamal (23101565) | **Bonus: HTTPS proxy, README section and architecture diagram.** Caddy reverse proxy on port 443 with an automatic Let's Encrypt certificate (only `/mcp` forwarded; one setting, `MCP_DOMAIN`), tested locally over HTTPS with a self-signed certificate; README bonus section (tools, tokens, EC2 deployment, Claude steps, Codex snippet, troubleshooting); architecture diagram with required and bonus parts colour-coded | 2026-12-16 | `mcp_server/Caddyfile`, `compose.yaml`, `README.md`, `docs/bonus/architecture.svg` |
| Rietal Kamal (23101565) | **Bonus on EC2**: HTTPS 443 rule, DuckDNS name with boot-time updater (no Elastic IP in the Learner Lab), bonus `.env` settings, Caddy Let's Encrypt certificate, per-client tokens; Claude connector and Codex connected; 401 checks | 2026-12-17 | `evidence/bonus-ec2-2026-12-17.md`, `scripts/duckdns/` |
| Ammar Mahmoud (23102389) | Bonus CI/CD & verification checks: extended GitHub Actions CI (`bonus/*` trigger, `ruff` on `mcp_server/` and `agent_service/`, `--profile bonus` Compose validation, non-root Docker builds for `app`/`mcp`/`agent`, migration idempotency), SonarCloud bonus coverage, contract tests, and bonus demo verification checklist | 2026-12-16 | `.github/workflows/ci.yml`, `sonar-project.properties`, `tests/test_bonus_contracts.py`, `docs/testing/bonus-verification.md` |
