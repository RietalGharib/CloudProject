# 5. Verification and recovery

We validated BioLab Portal at three levels: automated tests in GitHub Actions CI, a scripted 21-check full-stack audit on `biolab-ec2`, and structured manual cloud verification covering test cases T1–T8 (`docs/testing/test-sheet.md`). All raw logs and screenshots are stored by test ID under `evidence/`.

## 5.1 Automated tests and CI/CD

Every push and pull request runs `.github/workflows/ci.yml` across five jobs:
1. **Static analysis and line endings:** `ruff` checks Python syntax, undefined names, and unused imports across `app/`, `tests/`, `scripts/`, `mcp_server/`, and `agent_service/`, and verifies LF line endings on all shell scripts.
2. **Database schema, seed, and migration checks:** loads `db/schema.sql`, `db/seed_dev.sql`, and `db/migrations/*.sql` (including idempotency) against a real `postgres:16-alpine` service container with `ON_ERROR_STOP=1`.
3. **Pytest suite with ≥85% coverage gate:** runs 129 automated tests (booking rules, 12-way concurrency race, SOP acknowledgement gate, authentication/CSRF/throttling, health endpoint, S3 storage unit tests, JSON API/CLI/config hygiene, AWS CLI script unit tests, and bonus MCP/agent contracts) achieving ~93–97% coverage on `app/`.
4. **Secret and Compose hygiene + decision-record validation:** verifies no `.env`, `.pem`, `.key`, or AWS key patterns are tracked, checks `compose.yaml` (core and `--profile bonus`) keeps `db` unpublished, and runs `scripts/check_decision_records.py` against D1–D4.
5. **Container builds and SonarCloud:** builds `app`, `mcp`, and `agent` Docker images, confirms all three run as non-root users, and forwards `coverage.xml` to SonarCloud when `SONAR_TOKEN` is configured.

On the deployed EC2 instance (`i-08b83b1807e7954af`), `bash scripts/integration_check.sh` passed **21/21 checks (0 failed, 0 skipped)** on 2026-12-16 at 18:08 UTC (`evidence/integration/check-20261216-1808.txt`). An initial run caught a false-positive credential-pattern match inside `.github/workflows/ci.yml`; we fixed the exclusion in `scripts/integration_check.sh` and re-ran cleanly.

## 5.2 Verification test summary (T1–T8)

| Test ID | Scope | Status (2026-12-17) | Key verified result | Evidence |
|---|---|---|---|---|
| **T1** | Public reachability & login | **EC2 Pass** | EC2 running status, VPC/route tables, SG rules, external HTTP `/login` (200), `/health` (200), student/technician login, logout, unauthenticated redirect, and cross-role 403 blocks captured live on `biolab-ec2` (16 screenshots). | `evidence/T1/T1-01..T1-16`, `evidence/ec2-run-2026-12-16.md` |
| **T2** | Multi-container & health | **EC2 Pass** | `app` and `db` both `running (healthy)`, `db` unpublished, DB on EBS `/dev/nvme1n1`, `app` uid `10001`, `/health` 200. | `evidence/T2/` |
| **T3** | Persistence (recreate + stop/start) | **EC2 Pass** | Real student bookings (#6 confirmed, #7 cancelled) survived `--force-recreate` with new container IDs; marker row, EBS UUID mount, and containers survived full EC2 stop/start. | `evidence/T3/` |
| **T4** | S3 privacy, versioning & presigned URL | Preliminary AWS Pass | Private bucket (`biolab-sop-documents-23102371`), BPA on, SSE-S3, 2 versions retrieved, presigned URL 200 before expiry / 403 after; 16/16 storage unit tests pass. Live in-app PDF upload pending. | `evidence/integration/check-20261216-1808.txt`, `docs/storage/aws-storage-configuration.md` |
| **T5** | EBS UUID mount & snapshot restore | Preliminary AWS Pass | Encrypted 10 GiB gp3 mounted by UUID with `nofail`; snapshot `snap-02a9546e7c340b9a4` restored to temporary volume with matching SHA-256 hashes; temporary volume deleted. Live `pgdata` restore check pending. | `evidence/integration/check-20261216-1808.txt`, `docs/storage/aws-storage-configuration.md` |
| **T6** | Network isolation & IAM role | **EC2 Pass** | Allowed: external HTTP 80 and authorized SSH. Blocked: external TCP 5432 and unauthorized SSH (4 live screenshots). IAM: `LabRole` verified inside `app` container, IMDSv2 hop limit 2, and `organizations:ListAccounts` denied (`AccessDeniedException`). | `evidence/T6/T6-01..T6-04`, `evidence/integration/check-20261216-1808.txt`, `docs/storage/iam-permission-matrix.md` |
| **T7** | AWS CLI automation | Script & Unit Tests Pass | `scripts/aws_ops.sh` (`status`, `snapshot --dry-run`, `s3-check`, `cleanup-check`) passes 7/7 unit tests in CI; live EC2 output capture commands ready in `docs/testing/aws-evidence-commands.md`. | `scripts/aws_ops.sh`, `tests/test_aws_ops.py`, `evidence/T7/` |
| **T8** | Failure drill & recovery | **EC2 Pass** | T8a crash auto-restarted (`RestartCount` 0 → 1); T8b DB outage returned `/health` 503 with clear log diagnosis and recovered to 200 on `start db`. | `evidence/T8/` |

**Bonus (optional), verified live on EC2 on 17 December 2026:** the MCP server, the Gemini agent and the Caddy HTTPS proxy run on the same instance behind `https://biolab-mcp.duckdns.org` (Let's Encrypt certificate; HTTPS TCP 443 added to `biolab-web-sg`; the DuckDNS name follows the changing public IP because the Learner Lab does not allow Elastic IPs). Four demo clips pass: the in-app assistant books a device through `list_equipment → find_free_slots → book_equipment`; the Claude custom connector and Codex each act as the demo student with their own bearer token (Codex is refused by the SOP gate for an unacknowledged device, then books another); requests without a token or with a fake token get `401 Unauthorized`. Evidence: `evidence/bonus-ec2-2026-12-17.md`, `docs/testing/bonus-verification.md`.

## 5.3 Failure drills and recovery evidence (R4, R8)

We executed four operational resilience and recovery drills on `biolab-ec2` (`evidence/ec2-run-2026-12-16.md`):

1. **Application process crash (T8a):** Terminating PID 1 inside `app` caused the container to exit and Docker (`restart: unless-stopped`) to restart it automatically (`RestartCount` incremented `0 → 1`), returning `/health` to 200. Earlier local testing uncovered a ~30 s shutdown hang caused by unclosed `psycopg-pool` threads; adding an `atexit` pool close in `app/db.py` reduced clean stop and crash recovery to ~1 s.
2. **Database outage diagnosis and recovery (T8b):** Running `docker compose stop db` made `/health` return HTTP **503** (`{"database":"error","status":"degraded"}`) without crashing `app` or leaking stack traces to the browser. Inspecting `docker compose logs app` immediately identified `failed to resolve host 'db'`. Running `docker compose start db` restored `/health` to **200** on the next request without restarting `app`.
3. **EC2 stop/start persistence (T3):** Stopping `biolab-ec2` at 16:53 UTC and starting it from the AWS Console reassigned the public IP from `54.91.154.105` to `100.27.185.42` (private IP `10.0.1.59` unchanged). With zero manual commands, `/etc/fstab` remounted `biolab-data` by UUID, Docker restarted both containers healthy, and database records remained intact.
4. **EBS snapshot and restore (T5):** Snapshot `snap-02a9546e7c340b9a4` (`biolab-data-20261216`) was restored to a temporary volume, mounted read-only, verified via identical SHA-256 checksums on a synthetic file, and then detached and deleted to avoid ongoing storage charges.

## 5.4 Known limitations and lab constraints

- **Learner Lab IAM scope:** `LabRole` is pre-provisioned and cannot be narrowed by students; our denied-action test (`organizations:ListAccounts`) proves boundary enforcement exists, but production would use a custom S3-only role.
- **Session resets and dynamic public IP:** Learner Lab sessions end after up to 4 hours, stopping EC2 and reassigning its public IPv4 on restart (EBS and S3 data persist).
- **Short-lived presigned URLs:** URLs signed with Learner Lab temporary credentials expire when the session ends; SOP download links are therefore generated on demand with a 300 s TTL.
- **Single-instance, HTTP-only core MVP:** Core port 80 serves plain HTTP on one EC2 instance in `us-east-1a` with no multi-AZ failover; TLS termination on port 443 is provided in the optional bonus reverse-proxy profile (`mcp_server/Caddyfile`).
- **Remaining pre-submission verification:** Clean redeploy from `README.md` on a fresh EC2 instance (task 6.9), live in-app SOP PDF upload (T4), `pgdata` restore check (T5), Bundle 5 CLI script (T7), and two timed team demo rehearsals (`docs/testing/demo-script.md`).
