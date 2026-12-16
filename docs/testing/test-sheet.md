# BioLab Portal — Verification Test Sheet (T1–T8)

Owner: Bundle 6 — Testing & Documentation (Ammar Mahmoud, 23102389) · Task 6.1

> **Rule:** Every team member logs evidence for their own tests as soon as they run them, saving terminal logs and screenshots under `evidence/<test-id>/` (see `evidence/README.md`). Do not mark a test as **Pass** until the final EC2/AWS evidence file is committed.

## Summary status

| Test ID | Area | Owner | Local / Preliminary | Final AWS / EC2 |
|---|---|---|---|---|
| T1 | EC2 web reachability & health endpoint | Bundle 2 (2.9) | Pending | Pending |
| T2 | Docker Compose multi-container & health checks | Bundle 4 (4.9) | Pass (local, 2026-12-10) | Pending |
| T3 | Database persistence across recreation & EC2 stop/start | Bundle 4 (4.9) | Pass (recreation local, 2026-12-10) | Pending |
| T4 | S3 private bucket, versioning & presigned URL | Bundle 3 (3.9) | Preliminary AWS checks passed (2026-12-16) | Pending app integration and evidence |
| T5 | EBS volume mount by UUID, snapshot & restore | Bundle 3 (3.9) | Mount and file-level recovery passed (2026-12-16) | Pending final evidence |
| T6 | VPC / Security Group network isolation & IAM least privilege | Bundle 2 (2.9) / Bundle 3 (3.2) | Partial: preliminary network and IAM checks passed | Pending final integration and evidence |(3.2) | Partial (SSH + pre-DB 5432, 2026-12-11) | Pending |
| T7 | AWS CLI automation script execution | Bundle 5 (5.10) | Pending | Pending |
| T8 | Failure drill, diagnosis & recovery | Bundle 4 (4.9) | Pass (local, 2026-12-10) | Pending |

---

## Detailed test log (T1–T8)

| Test ID | Goal | Steps | Expected | Actual | Pass / Fail | Date | Evidence reference |
|---|---|---|---|---|---|---|---|
| **T1** | Verify the deployed web application and `/health` endpoint are reachable over public HTTP (port 80) on `biolab-ec2`, and login works end-to-end. | 1. From outside AWS, open `http://<public-ip>/` in a browser.<br>2. Run `curl -i http://<public-ip>/health`.<br>3. Sign in with a real account (`student` and `technician`) and verify role-restricted pages. | HTTP 200 on `/login`; `/health` returns `200 {"database":"ok","status":"ok"}`; student cannot access `/technician/schedule` (403); technician sees schedule. | *Pending EC2 app deployment* (local auth passed 20/20 automated + 6/6 manual on 2026-12-14). | Pending | — | `evidence/T1/` (local ref: `docs/deployment/local-verification.md`) |
| **T2** | Verify both `app` and `db` containers run, pass health checks, communicate over the internal Compose network, and `db` publishes no host port. | 1. Run `docker compose ps`.<br>2. Run `docker compose config` and inspect `db` ports.<br>3. Run `curl -i http://127.0.0.1/health`. | Both `app` and `db` show `running (healthy)`; `db` has no host port mapping; `/health` returns `200 {"database":"ok","status":"ok"}`. | Local run passed (`app` and `db` healthy, `db` internal `5432/tcp` only, `/health` 200). *EC2 run pending.* | Pending (Local Pass) | 2026-12-10 (local) | `evidence/T2/` (local ref: `docs/deployment/local-verification.md`) |
| **T3** | Verify PostgreSQL data persists on `/mnt/biolab-data/pgdata` across container recreation (`--force-recreate`) and across an EC2 stop/start cycle. | 1. Create a booking as a student and note its ID.<br>2. Run `docker compose up -d --force-recreate` and verify booking still appears.<br>3. Stop and start `biolab-ec2` from AWS Console, record new public IP, verify `findmnt /mnt/biolab-data` and confirm booking still exists. | New container IDs after recreate; EBS remains mounted by UUID after stop/start; booking still visible in My bookings. | Local container recreation passed (new IDs, booking persisted). *EC2 EBS + stop/start run pending.* | Pending (Local Pass) | 2026-12-10 (local) | `evidence/T3/` (local ref: `docs/deployment/local-verification.md`) |
| **T4** | Verify S3 bucket privacy, object versioning and presigned URL expiration. | 1. Verify Block Public Access.<br>2. Upload two object versions and list their VersionIds.<br>3. Retrieve both versions.<br>4. Test a 60-second presigned URL before and after expiry.<br>5. Verify actual PDF upload and download through the deployed application. | Private bucket; distinct VersionIds; previous version retrievable; valid presigned URL returns 200 and expired URL returns 403. | Private versioned bucket configured with SSE-S3 encryption. Two synthetic document versions uploaded and retrieved. Presigned URL returned HTTP 200 before expiry and HTTP 403 afterwards. Direct unauthenticated access and actual application PDF integration remain pending. | Pending (Preliminary AWS checks passed) | 2026-12-16 | `evidence/T4/`, `docs/storage/aws-storage-configuration.md` |
| **T5** | Verify encrypted EBS data volume, UUID-based persistent mount, snapshot and restoration. | 1. Verify EBS device and mount.<br>2. Check UUID-based fstab entry.<br>3. Create snapshot.<br>4. Restore to a temporary volume.<br>5. Compare original and restored file SHA-256 hashes.<br>6. Clean up temporary volume. | Separate encrypted EBS volume; persistent mount configuration; completed snapshot; restored data matches original data. | Encrypted 10 GiB gp3 volume formatted as ext4 and mounted at /mnt/biolab-data. Unmount and remount succeeded. Snapshot restored successfully and SHA-256 hashes matched. Temporary recovery volume deleted. PostgreSQL recovery not yet tested. | Pending (File-level recovery passed; evidence not committed) | 2026-12-16 | `evidence/T5/`, `docs/storage/aws-storage-configuration.md` |
| **T6** | Verify network isolation and IAM allowed versus denied operations. | 1. Verify public HTTP access.<br>2. Verify external PostgreSQL access is blocked.<br>3. Verify unauthorized SSH is blocked.<br>4. Run STS and S3 operations using LabRole.<br>5. Test a restricted read-only AWS Organizations operation. | HTTP reachable; unauthorized PostgreSQL and SSH access blocked; permitted AWS operations succeed; restricted operation returns AccessDenied. | Preliminary SSH allowed/blocked and pre-DB 5432 blocked passed on 2026-12-11. On 2026-12-16, STS, S3 and EBS operations succeeded using LabRole. organizations:ListAccounts returned AccessDeniedException. IMDSv2 required with hop limit 2. Strict least privilege is not established by these tests. Final network and container credential verification pending. | Pending (Partial) | 2026-12-11 and 2026-12-16 | `evidence/T6/`, `docs/deployment/network-tests.md`, `docs/storage/iam-permission-matrix.md` |
| **T7** | Verify reusable AWS CLI automation script runs cleanly across >= 2 AWS services (EC2, EBS, S3) with safe error handling and no hardcoded credentials. | 1. Run the Bundle 5 automation script from EC2 or authorized shell.<br>2. Verify expected structured output and exit code 0.<br>3. Test invalid-input error path to confirm safe handling. | Script succeeds across EC2/EBS/S3 using role/session credentials only, produces expected output, and exits cleanly on bad input. | *Pending Bundle 5 script.* | Pending | — | `evidence/T7/` |
| **T8** | Verify failure visibility, diagnosis from logs, and clean recovery for both an app crash and a database outage. | 1. App crash: terminate PID 1 inside `app` container; check `RestartCount` and `/health`.<br>2. DB outage: `docker compose stop db`, call `curl -i http://127.0.0.1/health`, inspect `docker compose logs app`, then `docker compose start db` and re-check `/health`. | App auto-restarts (`unless-stopped`) and returns healthy; during DB stop `/health` returns `503` and logs name DB error; after `start db`, `/health` returns `200` without restarting `app`. | Local T8a and T8b passed on 2026-12-10 (and shutdown pool fix verified 2026-12-12). *EC2 run pending.* | Pending (Local Pass) | 2026-12-10 (local) | `evidence/T8/` (local ref: `docs/deployment/local-verification.md`) |

---

## Automated test suite (CI + local)

In addition to the manual cloud verification tests T1–T8 above, the repository runs an automated `pytest` suite and configuration/security checks on every push and pull request via `.github/workflows/ci.yml`:

- `tests/test_auth.py` — email/password authentication, session handling, throttling, CSRF, dev-login guard, account CLI
- `tests/test_booking_rules.py` — booking overlap rules, opening hours, duration limits, cancellation rules
- `tests/test_concurrency.py` — multi-thread booking race verification against PostgreSQL
- `tests/test_health.py` — `/health` 200 and 503 responses
- `tests/test_pages.py` — end-to-end Flask student and technician page flows
- `tests/test_sop_gate.py` — version-specific SOP acknowledgement enforcement
- `tests/test_api_and_hygiene.py` — JSON API auth/validation/privacy, CLI `list-users`, `.env.example` and `compose.yaml` contract checks
- `scripts/check_decision_records.py` — validates research decision records D1–D4
- `tests/test_s3_storage.py` — 16 mocked S3 storage tests covering PDF validation, upload metadata, SHA-256 hashing, encryption, object version identifiers and version-specific presigned URL generation. All 16 tests passed locally on 2026-12-16 in 0.42 seconds.
