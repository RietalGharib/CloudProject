# 5. Verification and recovery

BioLab Portal was validated across three tiers: automated GitHub Actions CI, a 21-check live EC2 audit (`scripts/integration_check.sh`, **21/21 passed** on 2026-12-16, `evidence/integration/check-20261216-1808.txt`), and manual cloud verification tests T1–T8 (`docs/testing/test-sheet.md`).

## 5.1 Automated tests and CI/CD

Every push and pull request runs `.github/workflows/ci.yml`:
- **`ruff` static checks & LF line-ending validation** across Python and shell scripts.
- **PostgreSQL 16 schema, seed, and migration checks** (`ON_ERROR_STOP=1`, including idempotency).
- **143 `pytest` tests** (booking invariants, 12-way concurrency race, SOP gate, 14 equipment management tests, auth/CSRF/throttling, `/health`, 16 S3 storage tests, API/hygiene, 7 `scripts/aws_ops.sh` tests, and bonus MCP/agent contract tests) exceeding the 85% coverage gate (~92% on `app/`).
- **Secret/Compose hygiene, D1–D4 decision-record validation, 3 non-root Docker builds (`app`, `mcp`, `agent`), and SonarCloud analysis.**

## 5.2 Verification test summary (T1–T8) and Bonus

| Test ID | Scope | Status (2026-12-17) | Verified result & evidence |
|---|---|---|---|
| **T1** | Public reachability & RBAC | **EC2 Pass** | EC2/VPC/SG/route tables, external `/login` & `/health` (200), student/technician login, logout, unauthenticated redirect, and cross-role 403 blocks (`evidence/T1/T1-01..T1-16`). |
| **T2** | Multi-container & health | **EC2 Pass** | `app` and `db` `running (healthy)`, `db` unpublished, DB on EBS `/dev/nvme1n1`, `app` uid `10001`, `/health` 200 (`evidence/T2/`). |
| **T3** | Persistence (recreate + stop/start) | **EC2 Pass** | Real bookings (#6, #7) survived `--force-recreate`; marker row, UUID EBS mount, and containers survived full EC2 stop/start (`evidence/T3/`). |
| **T4** | S3 privacy, versioning & presigned URL | **EC2 Pass** | Private buckets verified live (all 4 BPA flags `True`, `AES256`, Versioning `Enabled`, bucket/versioning/SOP UI screenshots, invalid-file rejection, presigned URL 200 → 403 expiry, cross-account `AccessDenied`, 16/16 unit tests) (`evidence/T4/`, `evidence/integration/`, `check-20261216-1808.txt`). |
| **T5** | EBS UUID mount & snapshot restore | **EC2 Pass** | Encrypted 10 GiB `gp3` mounted at `/mnt/biolab-data` (`/dev/nvme1n1`, `ext4`, UUID + `nofail`); snapshot `snap-02a9546e7c340b9a4` created, completed, and restored with matching SHA-256 hashes; live tagged snapshot `snap-09db52ea97018acfd` created via CLI (`evidence/T5/`). |
| **T6** | Network isolation & IAM role | **EC2 Pass** | External HTTP 80 & authorized SSH allowed; external TCP 5432 & unauthorized SSH blocked; in-container `LabRole`, IMDSv2 hop limit 2, allowed/denied IAM actions, and student upload 403 captured live (`evidence/T6/`, `check-20261216-1808.txt`). |
| **T7** | AWS CLI automation | **EC2 Pass** | `scripts/aws_ops.sh` (`--help`, `status`, `s3-check`, `snapshot --dry-run`, live `snapshot` → `snap-09db52ea97018acfd`, `cleanup-check`) ran cleanly on EC2 with `LabRole` + 7/7 CI unit tests (`evidence/T7/T7-01..03`). |
| **T8** | Failure drill & recovery | **EC2 Pass** | T8a crash auto-restarted (`RestartCount` 0 → 1); T8b DB outage returned `/health` 503 with clear log error and recovered to 200 on `start db` (`evidence/T8/`). |

**Optional Bonus (verified live on EC2, 17 Dec 2026):** The MCP server, Gemini agent, and Caddy HTTPS proxy run behind `https://biolab-mcp.duckdns.org/mcp` (Let's Encrypt TLS on TCP 443, DuckDNS systemd timer). All four required demo clips passed: in-app Gemini assistant booking (`list_equipment → find_free_slots → book_equipment`, Booking ID `#7`), Claude custom connector, Codex MCP client (SOP gate refusal + booking + server log), and `401 Unauthorized` rejection for missing/invalid tokens (`evidence/bonus-ec2-2026-12-17.md`, `evidence/bonus/bonus-01..05`, `docs/testing/bonus-verification.md`).

## 5.3 Failure drills, recovery, and limitations (R4, R8)

- **App crash (T8a):** Killing PID 1 triggered Docker auto-restart (`RestartCount` 0 → 1) and restored `/health` 200. Adding an `atexit` pool close in `app/db.py` eliminated an earlier 30 s `psycopg-pool` shutdown hang (~1 s recovery).
- **DB outage (T8b):** `docker compose stop db` returned HTTP 503 (`degraded`) with `failed to resolve host 'db'` in `app` logs; `docker compose start db` restored HTTP 200 without restarting `app`.
- **EC2 stop/start (T3) & EBS snapshot (T5):** After stopping and starting `biolab-ec2` (public IP `54.91.154.105` → `100.27.185.42`), `/etc/fstab` remounted EBS by UUID automatically and all DB rows persisted; snapshot `snap-02a9546e7c340b9a4` restored cleanly with identical SHA-256 checksums.
- **Known lab constraints:** Learner Lab fixes `LabRole` (production would use a single-bucket custom role), resets sessions after 4 hours with a new public IP (EBS/S3 persist; presigned URLs are generated on demand with 300 s TTL), and core port 80 serves single-AZ HTTP (TLS 443 is provided on the bonus proxy). All eight verification tests (T1–T8) and the optional Bonus MCP/Agent clips are verified on live EC2; only the two timed team demo rehearsals (`docs/testing/demo-script.md`) remain before oral presentation.
