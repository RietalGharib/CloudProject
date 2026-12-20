# BioLab Portal — Live Demo Script (Task 6.4)

Owner: Bundle 6 — Testing & Documentation (Ammar Mahmoud, 23102389)  
Target duration: **12–15 minutes** · Speakers: **all 6 team members**  
Full copy-paste commands for every segment (Core + Bonus + Q&A): [`docs/testing/live-demo-guide.md`](live-demo-guide.md)

> **Critical reminder (finding F0-7):** Presigned S3 URLs signed with AWS Academy Learner Lab credentials expire when the lab session ends. **Generate and open the SOP presigned link live during the demo**—never reuse a link copied before the session.

---

## Pre-demo checklist (10 minutes before starting)

1. Start the AWS Academy Learner Lab session and confirm `biolab-ec2` passes status checks.
2. Record the instance's current public IPv4 (`http://<public-ip>/`) and update the SSH port 22 rule to the presenter's current `/32` IP if needed.
3. Verify `curl -i http://<public-ip>/health` returns `200 {"database":"ok","status":"ok"}`.
4. Open three browser tabs (or two windows + incognito):
   - Tab 1: BioLab Portal login page (`http://<public-ip>/`)
   - Tab 2: AWS Console (EC2, VPC Resource Map, EBS, S3 — hide the Account ID in the top-right corner)
   - Tab 3: SSM / SSH terminal on `biolab-ec2` inside `/opt/biolab-portal`
5. Have `evidence/` screenshots ready as fallback in case the Learner Lab session drops mid-demo.

---

## Run-of-show (14 minutes total)

| Time | Duration | Speaker | Segment | Live action / evidence shown |
|---|---|---|---|---|
| 00:00–02:00 | 2 min | **Wessam Elhaddad** (Bundle 1) | Problem, architecture & database rules | Show `docs/architecture/architecture.png` and `docs/database/er-diagram.png`. Explain the two core invariants enforced in PostgreSQL: `no_overlapping_bookings` (GiST exclusion + `FOR UPDATE` device lock, D4) and version-specific `booking_requires_acknowledgement`. |
| 02:00–04:30 | 2.5 min | **Menna Allah Abd El Nasser** (Bundle 2) | Custom VPC, EC2 & network isolation | Show VPC Resource Map (`biolab-vpc`, public vs private subnet, IGW) and `biolab-web-sg` (port 80 open, port 22 `/32`, **no 5432**). Show T1 live reachability and T6 blocked port 5432 / unauthorized SSH evidence. |
| 04:30–07:00 | 2.5 min | **Eyad Ahmed** (Bundle 3) | IAM least privilege, EBS & S3 versioning | Show `LabInstanceProfile` IAM matrix + `aws organizations list-accounts` (`AccessDeniedException`) evidence. Show `findmnt /mnt/biolab-data` and `/etc/fstab` UUID mount (T5). Show private S3 bucket (`biolab-sop-documents-23102371`, Block Public Access on, versioning on, two versions) and **generate/open a live presigned SOP PDF URL** (T4, F0-7). |
| 07:00–09:30 | 2.5 min | **Rietal Kamal** (Bundle 4) | Multi-container Docker stack, persistence & failure drill | Run `docker compose ps` (both healthy, `db` has no host port — T2). Explain multi-stage slim non-root Dockerfile + D3 size measurement (1,699 MB → 271 MB). Demo or walk through T3 persistence (`--force-recreate` / EBS stop-start), T8 DB stop → `/health` 503 → logs → `start db` → 200 recovery, and the live Bonus AI Agent / MCP assistant (`evidence/bonus-ec2-2026-12-17.md`) if requested. |
| 09:30–11:30 | 2 min | **Kenzy Ahmed** (Bundle 5) | Live app walk-through, AWS CLI automation & cost | Walk through student SOP acknowledgement → booking → overlap rejection (409) → technician schedule view. Run `scripts/aws_ops.sh status` and `scripts/aws_ops.sh s3-check` (T7) and highlight the monthly cost estimate (~$3.21/mo lab usage, $32.85/mo saved with no NAT Gateway) and teardown order. |
| 11:30–14:00 | 2.5 min | **Ammar Mahmoud** (Bundle 6) | Automated CI/CD, T1–T8 verification & clean redeploy | Show GitHub Actions CI run (`pytest` on PostgreSQL 16, 143 tests, 92% coverage, secret/Compose hygiene, Docker builds, SonarCloud) and the 21/21 `scripts/integration_check.sh` EC2 run. Walk through `docs/testing/test-sheet.md` (T1–T8 summary) and `evidence/`, summarize clean-redeploy verification (6.9), and open for instructor Q&A. |

---

## Oral-defense quick-reference cues (all members)

Every member should be ready to answer:
- **Why metadata hop limit = 2?** The app runs inside a Docker container (one extra network hop to IMDSv2); hop limit 1 causes `Unable to locate credentials` on S3 calls.
- **Why `/mnt/biolab-data/pgdata` instead of `/mnt/biolab-data`?** Fresh ext4 volumes contain `lost+found`; PostgreSQL `initdb` refuses a non-empty data directory (F0-3).
- **Why EBS for PostgreSQL and S3 for SOP PDFs?** PostgreSQL needs POSIX block storage attached to one host (EBS); SOP PDFs benefit from object versioning, durability, and direct browser downloads via presigned URLs (S3, D2).
- **Why `create_host_path: false` on the DB bind mount?** If EBS fails to mount after EC2 restart, Docker refuses to start `db` visibly instead of silently initializing an empty database on the root disk.

---

## Rehearsal log (minimum 2 rehearsals required)

| Rehearsal | Date | Attendees | Total duration | Issues spotted & fixes |
|---|---|---|---|---|
| Rehearsal 1 | *Pending* | All 6 members | — | *To be completed once EC2 deployment is live* |
| Rehearsal 2 | *Pending* | All 6 members | — | *Final timed dry-run before presentation* |
