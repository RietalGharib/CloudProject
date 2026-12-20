# BioLab Portal — Complete Live Demo Playbook (Core + Bonus)

A copy-paste-ready runbook to demonstrate **every feature, AWS requirement (R1–R8), verification test (T1–T8), CI/CD pipeline, and optional AI/MCP Bonus** live during the 12–15 minute CSE363 final presentation.

---

## 0. Pre-Demo Setup (10 Minutes Before Slot)

1. Start your AWS Academy Learner Lab session and verify `biolab-ec2` is **running** (2/2 status checks passed).
2. Open **AWS Systems Manager → Session Manager** (or SSH) to `biolab-ec2` and run:
   ```bash
   cd /opt/biolab-portal
   PUBLIC_IP=$(curl -s http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || \
     TOKEN=$(curl -s -X PUT "http://169.254.169.254/latest/api/token" -H "X-aws-ec2-metadata-token-ttl-seconds: 60") && \
     curl -s -H "X-aws-ec2-metadata-token: $TOKEN" http://169.254.169.254/latest/meta-data/public-ipv4)
   echo "Live URL: http://$PUBLIC_IP/"
   docker compose ps
   curl -i http://127.0.0.1/health
   ```
   Expected: `app`, `db` (and `mcp`, `agent`, `proxy` if bonus is enabled) are **Up (healthy)** and `/health` returns `200 {"database":"ok","status":"ok"}`.
3. Open 4 browser tabs:
   - **Tab 1:** BioLab Portal (`http://<PUBLIC_IP>/`)
   - **Tab 2:** AWS Console (EC2 → VPC Resource Map → EBS → S3; hide AWS Account ID)
   - **Tab 3:** GitHub repo (`https://github.com/RietalGharib/CloudProject` → Actions tab)
   - **Tab 4:** EC2 Session Manager terminal in `/opt/biolab-portal`

> **Important (Learner Lab F0-7):** Never reuse an old S3 presigned URL from before the session—always click **Open PDF** live during the demo so the app generates a fresh 300-second link.

---

## 1. Architecture & Engineering Decisions (2 min — Bundle 1)

Show `docs/architecture/architecture.png` and `docs/database/er-diagram.png`:
- **Compute & Network:** Single EC2 `t3.small` (Amazon Linux 2023) in `biolab-public-a`, custom VPC `biolab-vpc` with isolated `biolab-private-a` (no IGW, no NAT Gateway — saves $32.85/mo).
- **Storage split (D2):** PostgreSQL 16 on encrypted 10 GiB `gp3` EBS (`/mnt/biolab-data/pgdata`) + versioned SOP PDFs in private S3 with presigned URLs.
- **Database invariants (D4):** `no_overlapping_bookings` (GiST exclusion constraint + `SELECT ... FOR UPDATE`) and version-specific `booking_requires_acknowledgement`.
- **Docker quality (D3):** Multi-stage slim non-root image (`uid 10001`), reduced from **1,699 MB → 271 MB**.

---

## 2. Live Web Application Walkthrough (3 min — T1, T4, RBAC, Equipment)

### 2.1 Unauthenticated guard & Student login
1. Open `http://<PUBLIC_IP>/bookings` while logged out → redirects to `/login`.
2. Sign in as a **Student** (e.g., `student.omar@biolab.test`).
3. Try opening `http://<PUBLIC_IP>/technician/schedule` → **403 Forbidden** (RBAC enforced).

### 2.2 SOP Gate & Booking workflow
1. Open **Book equipment**:
   - Point out SOP badges: `SOP v1 acknowledged` (green), `SOP updated to v2: re-confirm` (amber), `No SOP published` (grey).
   - Select a device needing acknowledgement → booking form is blocked until the student acknowledges the current SOP version.
   - Click **Open PDF** (generates a fresh S3 presigned URL and opens the PDF) → click **Acknowledge SOP**.
2. Reserve a 1-hour slot on an acknowledged device → booking succeeds.
3. Try booking the **same device and overlapping time** → rejected cleanly (**409 Conflict**, no duplicate row in PostgreSQL).
4. Open **My bookings** → show the booking **ID** (`#<id>`), date, time, SOP version, purpose, and **Cancel** button.

### 2.3 Technician workflow (SOP Versioning + Equipment Management)
1. Sign out and sign in as a **Technician** (e.g., `tech.salma@biolab.test`).
2. Try opening `/bookings` (student-only) → **403 Forbidden**.
3. Open **Technician schedule** → show all lab bookings with `#<id>` and student names.
4. Open **Equipment** (`/equipment`) → demonstrate creating/editing/toggling a lab device (Bundle 5).
5. Open **SOPs** → show version history (`v2 Current` and `v1 Archived` both accessible via **Open PDF**), and optionally upload a new PDF (and show that uploading a non-PDF file is rejected).

---

## 3. AWS Compute, Networking & IAM Isolation (2.5 min — R1, R2, R3, T6)

### 3.1 VPC & Security Group rules (in AWS Console or CLI)
- Show `biolab-vpc` Resource Map: public subnet → IGW; private subnet → local route only.
- Show `biolab-web-sg`: inbound TCP `80` (`0.0.0.0/0`), TCP `22` (`<authorized-ip>/32`), optional TCP `443` (bonus Caddy proxy). **No TCP `5432`, `8001`, or `8002`.**

### 3.2 Network boundary tests (run from your laptop outside AWS)
```bash
# 1. Allowed path: public HTTP health check -> 200 OK
curl -i http://<PUBLIC_IP>/health

# 2. Blocked path #1: external PostgreSQL port 5432 -> times out / refused
nc -zv -w 5 <PUBLIC_IP> 5432

# 3. Blocked path #2: SSH from an unauthorized IP -> times out
ssh -o ConnectTimeout=5 ec2-user@<PUBLIC_IP>
```

### 3.3 IAM role & least-privilege verification (run on EC2)
```bash
# Verify IMDSv2 hop limit = 2 and LabRole inside the app container (no hardcoded keys)
docker compose exec app python -c "import boto3; print(boto3.client('sts').get_caller_identity()['Arn'])"

# Allowed action (S3 / EC2)
aws sts get-caller-identity
aws s3 ls s3://$S3_BUCKET

# Denied action (proves role boundary)
aws organizations list-accounts
# Expected: AccessDeniedException
```

---

## 4. Docker Multi-Container Stack, EBS Persistence & S3 Protection (2.5 min — R4, R5, R6, T2, T3, T4, T5)

Run on EC2 inside `/opt/biolab-portal`:

```bash
# T2: Both containers healthy, db publishes NO host port, app runs as non-root uid 10001
docker compose ps
docker compose exec app id

# T5: Encrypted 10 GiB EBS volume mounted by UUID with nofail
findmnt /mnt/biolab-data
grep biolab-data /etc/fstab
lsblk -f

# T3: Persistence across container recreation (new container IDs, same bookings)
docker compose ps -q
docker compose up -d --force-recreate
docker compose ps -q
docker compose exec db psql -U biolab -d biolab -c "SELECT id, status, purpose FROM bookings ORDER BY id DESC LIMIT 5;"

# T4: S3 Block Public Access, SSE-S3 encryption, and object versioning
source .env
aws s3api get-public-access-block --bucket "$S3_BUCKET"
aws s3api get-bucket-encryption --bucket "$S3_BUCKET"
aws s3api get-bucket-versioning --bucket "$S3_BUCKET"
aws s3api list-object-versions --bucket "$S3_BUCKET" --prefix sops/ --max-items 5
```

Fallback evidence for slow steps (EC2 stop/start + EBS snapshot restore): show `evidence/T3/` and `evidence/T5/`.

---

## 5. AWS CLI Automation, Failure Drill & Cost (2.5 min — R7, R8, T7, T8)

### 5.1 Reusable AWS CLI script (T7)
```bash
bash scripts/aws_ops.sh --help
bash scripts/aws_ops.sh status
bash scripts/aws_ops.sh s3-check
bash scripts/aws_ops.sh snapshot --dry-run
bash scripts/aws_ops.sh cleanup-check
```

### 5.2 Live Failure Drill — Database Outage & Recovery (T8b, ~20 seconds)
```bash
# 1. Stop PostgreSQL
docker compose stop db

# 2. Show degraded health endpoint (HTTP 503) and clear log diagnosis
curl -i http://127.0.0.1/health
docker compose logs --tail 15 app

# 3. Recover database without restarting app
docker compose start db
sleep 3
curl -i http://127.0.0.1/health
# Expected: HTTP 200 {"database":"ok","status":"ok"}
```

### 5.3 App Crash Auto-Restart (T8a — live or via `evidence/T8/`)
```bash
docker inspect --format '{{.RestartCount}}' biolab-portal-app-1
# Optional live trigger: docker compose exec app kill 1 && sleep 5
# Re-run docker inspect -> RestartCount increments by 1 and /health returns 200
```

### 5.4 Automated CI/CD & Cost Summary
- Open GitHub Actions tab → show green CI: `ruff`, PostgreSQL 16 schema/seed/migration checks, **143/143 pytest tests (92.18% coverage, >85% gate)**, D1–D4 decision record validator, secret/Compose hygiene, 3 non-root Docker builds, and SonarCloud.
- Show `evidence/integration/check-20261216-1808.txt` (**21/21 PASS** on live EC2).
- Highlight cost (`report/06-cost-reflection-and-conclusion.md`): **~$3.21/mo** lab usage (~80 hrs/mo), **$32.85/mo saved** by omitting NAT Gateway, and 4-step teardown order.

---

## 6. Optional Bonus Live Demo — AI Agent & MCP Server (2 min)

### 6.1 Verify Bonus Containers (EC2)
```bash
docker compose --profile bonus ps
# app (80->8000), db (internal), mcp (8001 internal), agent (8002 internal), proxy (443 if MCP_DOMAIN set)
```

### 6.2 In-App Gemini Lab Assistant (Browser)
1. Signed in as a Student, open **Assistant** (`http://<PUBLIC_IP>/assistant/`).
2. Prompt: `"Find the next free 1-hour slot on PCR thermocycler PCR-01 and book it for my lab practical!"`
3. Point out the transparent MCP tool chain (`list_equipment → find_free_slots → book_equipment`) and the returned **Booking ID**.
4. Click **My bookings** → confirm the exact `#<id>` row now exists in PostgreSQL.
5. Click **Assistant** again → show that chat history persists across navigation (and can be cleared with **Clear chat**).
6. Show SOP gate enforcement: ask the Assistant to book a device with an unacknowledged SOP → refuses and instructs the user to acknowledge it manually (AI cannot bypass safety SOPs).

### 6.3 External MCP Security & Clients (if `MCP_DOMAIN` + Caddy 443 are active)
```bash
# Health check -> 200 {"status":"ok"}
curl -s https://<MCP_DOMAIN>/healthz

# Missing / invalid token -> 401 Unauthorized
curl -i -X POST https://<MCP_DOMAIN>/mcp
```
Show Claude custom connector or Codex calling `whoami` / `list_equipment` (or fallback to `evidence/bonus/` and `evidence/bonus-ec2-2026-12-17.md`).

---

## 7. Oral-Defense Q&A Cheat Sheet

| Likely Instructor Question | Concise Answer |
|---|---|
| **Why is IMDSv2 hop limit set to 2?** | Containers sit behind Docker's bridge network (an extra hop); hop limit 1 blocks `boto3` inside `app` from reaching `169.254.169.254` for `LabRole` credentials. |
| **Why `/mnt/biolab-data/pgdata` instead of `/mnt/biolab-data`?** | Fresh `ext4` volumes contain `lost+found`; PostgreSQL `initdb` refuses to initialize a non-empty directory. |
| **Why `create_host_path: false` on the DB bind mount?** | If EBS fails to mount after reboot, Docker fails loudly instead of silently writing a brand-new empty DB onto the root disk. |
| **Why EBS for PostgreSQL and S3 for SOP PDFs (D2)?** | Databases require low-latency POSIX block storage (EBS); immutable PDFs benefit from S3 object versioning, 11-nines durability, and time-limited presigned URLs. |
| **How are double bookings prevented under concurrency (D4)?** | PostgreSQL `btree_gist` exclusion constraint (`no_overlapping_bookings`) plus `SELECT ... FOR UPDATE` device locking — verified by a 12-thread concurrency test in `tests/test_concurrency.py`. |
| **Why is there a private subnet if there is no NAT Gateway?** | Demonstrates clean network tiering (private subnet has zero route to IGW) while avoiding a $32.85/mo NAT Gateway charge; the DB is still doubly isolated (no host port + SG blocks 5432). |
| **How does the AI Assistant enforce permissions?** | The MCP server has no direct DB access; every tool calls Flask's JSON API with the user's scoped bearer token, so RBAC, overlap rules, and the SOP gate cannot be bypassed. |
