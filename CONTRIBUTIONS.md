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

Replace the evidence paths with commit hashes once the repository exists (`git log --oneline -- <path>`).
| Rietal Kamal (23101565) | Repository set-up: import Bundle 1, `.gitattributes` (LF endings for Linux scripts) | 2026-12-10 | `.gitattributes`, first commit |
| Rietal Kamal (23101565) | 4.7 `GET /health` endpoint (200 / 503) + tests | 2026-12-10 | `app/health.py`, `tests/test_health.py` |
| Rietal Kamal (23101565) | 4.1 Dockerfile (multi-stage, slim, non-root) + `.dockerignore` | 2026-12-10 | `Dockerfile`, `.dockerignore` |
| Rietal Kamal (23101565) | 4.2 `compose.yaml` (app + db, db unpublished, internal network, health checks, restart, read-only app) + `compose.local.yaml` + `.env.example` | 2026-12-10 | `compose.yaml`, `compose.local.yaml`, `.env.example` |
| Rietal Kamal (23101565) | 4.5 Deploy script with pre-flight checks (EBS mounted, dev login off) | 2026-12-10 | `scripts/deploy.sh` |
| Rietal Kamal (23101565) | **R1 bootstrap steps (Bundle 2 area, 2.1/2.4, taken over)**: Docker, Compose and buildx install script for Amazon Linux 2023. Not yet run on EC2 | 2026-12-10 | `scripts/bootstrap_ec2.sh` |
| Rietal Kamal (23101565) | 4.6 Local verification: vertical slice, persistence after `--force-recreate`, crash auto-restart, 503 when db stopped | 2026-12-10 | `docs/deployment/local-verification.md` |
| Rietal Kamal (23101565) | 4.8 Decision record D3 with image measurement | 2026-12-10 | `docs/decisions/D3-base-image-build.md`, `experiments/docker/`, `experiments/results/image_comparison.csv` |
| Rietal Kamal (23101565) | **2.7 (Bundle 2 task, taken over)** Email + password login, logout, login throttling, account commands (`create-user`, `set-password`, `list-users`) + 20 tests | 2026-12-10 | `app/auth.py`, `app/cli.py`, `app/templates/auth/login.html`, `tests/test_auth.py` |
| Rietal Kamal (23101565) | **F0-1 storage explanation (proposed for Bundle 3 / 3.3, taken over)**: container storage vs Docker volumes vs EBS, for report §3 | 2026-12-10 | `docs/deployment/storage-explained.md` |
| Rietal Kamal (23101565) | **README first version (6.2 area, Ammar; draft to extend)**: prerequisites, local start, AWS deployment, testing, troubleshooting, teardown. Repository made GitHub-ready (executable scripts) | 2026-12-10 | `README.md` |
| Menna Allah Abd El Nasser (23101603) | 2.2 VPC, subnets, route tables, internet gateway (created and verified) | 2026-12-11 | `docs/deployment/networking.md` |
| Menna Allah Abd El Nasser (23101603) | 2.3 Security group `biolab-web-sg` | 2026-12-11 | `docs/deployment/security-groups.md` |
| Menna Allah Abd El Nasser (23101603) | 2.4 EC2 instance (IMDSv2, hop limit 2, LabInstanceProfile), bootstrap script run, stop/start public-IP procedure | 2026-12-11 | `docs/deployment/ec2-configuration.md`, `docs/deployment/public-ip-procedure.md` |
| Menna Allah Abd El Nasser (23101603) | 2.5 Network tests (SSH allowed/blocked, 5432 blocked; HTTP pending) | 2026-12-11 | `docs/deployment/network-tests.md` |
| Menna Allah Abd El Nasser (23101603) | 2.8 Decision record D1 (EC2 vs Fargate) | 2026-12-11 | `docs/decisions/D1-ec2-vs-managed-compute.md` |
| Rietal Kamal (23101565) | EC2 session runbook: trial run, EBS mount, deploy, T2/T3/T8 and stop/start with evidence commands; commands dry-run locally | 2026-12-12 | `docs/deployment/ec2-session-runbook.md` |
| Rietal Kamal (23101565) | **Fix in Bundle 1 code (`app/db.py`, Wessam):** close the DB pool at exit, so the app stops in ~1 s instead of ~30 s and crash restarts are immediate | 2026-12-12 | `app/db.py`, `docs/deployment/local-verification.md` |
