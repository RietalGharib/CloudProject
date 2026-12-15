# BioLab Portal

Equipment booking and versioned safety-document (SOP) portal for university biology labs.
CSE363 Cloud Computing final project, Alamein International University.

Students book shared lab equipment. Before booking a device they must acknowledge the **current** version of its
Standard Operating Procedure, and publishing a new SOP version makes old acknowledgements stale for new bookings.
Technicians publish SOP PDFs and see the whole lab schedule. **All data is synthetic.**

| | |
|---|---|
| App | Python 3.13 · Flask · gunicorn, in a custom Docker image |
| Database | PostgreSQL 16 (`postgres:16-alpine`), data on a separate EBS volume |
| Files | SOP PDFs in a private, versioned S3 bucket, served through presigned URLs |
| Cloud | One EC2 `t3.small` (Amazon Linux 2023) in the public subnet of a custom VPC, `us-east-1` |
| Run | Docker Compose: services `app` and `db` |

![Architecture](docs/architecture/architecture.png)

## Contents

1. [Repository layout](#repository-layout)
2. [Prerequisites](#prerequisites)
3. [Run locally](#run-locally)
4. [Deploy on AWS](#deploy-on-aws)
5. [Testing](#testing)
6. [Troubleshooting](#troubleshooting)
7. [Teardown and cleanup](#teardown-and-cleanup)
8. [Team](#team)

## Repository layout

```
.github/workflows/  GitHub Actions CI (pytest on PostgreSQL 16, decision-record check, secret hygiene, Docker build)
app/                Flask application (bookings, SOP gate, technician pages, login, /health)
db/                 schema.sql (loaded on first start) and seed_dev.sql (synthetic demo data)
tests/              pytest suite, runs against a real PostgreSQL
evidence/           verification logs and screenshots grouped by test ID (T1-T8, integration)
scripts/            bootstrap_ec2.sh, deploy.sh, integration_check.sh, report tooling
experiments/        measurements behind decision records D3 and D4, with results
docs/               architecture, database, decisions (D1-D4), integration contracts, deployment & testing docs
report/             report sections (Markdown and Word)
Dockerfile          app image: multi-stage, python:3.13-slim, non-root
compose.yaml        app + db stack for EC2
compose.local.yaml  local-development override (named volume, demo data, dev login)
.env.example        every configuration key, placeholders only
```

The names, ports, environment variables and AWS resource names everyone builds against are in
[`docs/integration/contracts.md`](docs/integration/contracts.md).

## Prerequisites

**Local machine**

- Docker Desktop (or Docker Engine) with Compose v2: `docker compose version`
- Git
- Optional, to run the tests outside Docker: Python 3.12 or newer

**AWS** (AWS Academy Learner Lab, `us-east-1`)

- A running Learner Lab session (instances stop when it ends; EBS and S3 data persist)
- The VPC, subnets, security group, EC2 instance, EBS volume and S3 bucket from
  [contracts §1](docs/integration/contracts.md#1-aws-resources), all tagged `Project=biolab-portal`
- An SSH key pair for the instance (keep the `.pem` file out of this repository)

No AWS access keys are needed or used anywhere: on EC2 the app gets temporary credentials from `LabInstanceProfile`.

## Run locally

```bash
git clone <repository-url> biolab-portal
cd biolab-portal
cp .env.example .env
```

Edit `.env`: set `POSTGRES_PASSWORD` and the **same** password inside `DATABASE_URL`, and generate a `SECRET_KEY`:

```bash
python -c "import secrets; print(secrets.token_hex(32))"
```

Start the stack with the local override:

```bash
docker compose -f compose.yaml -f compose.local.yaml up -d --build
docker compose -f compose.yaml -f compose.local.yaml ps      # wait until both are "healthy"
```

Open <http://127.0.0.1:8080>. Sign in with a seeded account (for example `student.omar@biolab.test` or
`tech.amira@biolab.test`, password `biolab-dev-only`) or use the one-click development sign-in under the form.

| Action | Command (add `-f compose.yaml -f compose.local.yaml` after `docker compose`) |
|---|---|
| Logs | `docker compose logs -f app` |
| Health | `curl http://127.0.0.1:8080/health` → `{"database":"ok","status":"ok"}` |
| Stop | `docker compose stop` |
| Reset local data | `docker compose down -v` (deletes the local named volume) |

## Deploy on AWS

### 1. Infrastructure

Create the resources in [contracts §1](docs/integration/contracts.md#1-aws-resources) with exactly those names and
the tag `Project=biolab-portal`. Essentials:

- Security group `biolab-web-sg`: inbound TCP 80 from `0.0.0.0/0` and TCP 22 from your IP `/32` only.
  **No rule for 5432.**
- Instance `biolab-ec2`: Amazon Linux 2023, `t3.small`, subnet `biolab-public-a`, instance profile
  `LabInstanceProfile`, IMDSv2 required, **metadata hop limit 2** (the app runs in a container, one hop further from
  the metadata service; with 1, S3 calls fail with "Unable to locate credentials").
- EBS volume `biolab-data`: gp3, 10 GiB, **same AZ as the instance** (`us-east-1a`), attached to it.

### 2. Mount the EBS data volume (once)

```bash
lsblk                                         # find the 10 GiB volume, e.g. /dev/nvme1n1
sudo mkfs -t ext4 /dev/nvme1n1                # ONLY on a new, empty volume: this erases it
sudo mkdir -p /mnt/biolab-data
UUID=$(sudo blkid -s UUID -o value /dev/nvme1n1)
echo "UUID=$UUID /mnt/biolab-data ext4 defaults,nofail 0 2" | sudo tee -a /etc/fstab
sudo mount -a && findmnt /mnt/biolab-data
```

Mount **by UUID**: device names like `/dev/nvme1n1` can change after a stop/start.

### 3. Install Docker and get the code (once)

```bash
sudo dnf install -y git
sudo git clone <repository-url> /opt/biolab-portal
sudo chown -R ec2-user: /opt/biolab-portal
bash /opt/biolab-portal/scripts/bootstrap_ec2.sh     # Docker, Compose, buildx (checksum-verified)
exit                                                 # log out and back in for the docker group
```

### 4. Configure and deploy

```bash
cd /opt/biolab-portal
cp .env.example .env && nano .env      # real password, SECRET_KEY, S3_BUCKET; keep ENABLE_DEV_LOGIN=0
bash scripts/deploy.sh                 # pre-flight checks, build, start, wait for healthy
```

`deploy.sh` refuses to start if `.env` still has placeholders, the development login is on, or
`/mnt/biolab-data` is not a separately mounted volume. It ends with
`Deployed: app healthy at http://<public-ip>/`. The public IP **changes after every stop/start**.

### 5. Accounts and checks

```bash
docker compose exec app flask --app wsgi create-user someone@biolab.test --name "Some One" --role student
docker compose exec app flask --app wsgi set-password someone@biolab.test
docker compose exec app flask --app wsgi list-users
bash scripts/integration_check.sh      # every line should be PASS
```

> **If you load `db/seed_dev.sql` on EC2,** reset every seeded account's password with `set-password` straight away:
> the demo password `biolab-dev-only` is public in this repository.

**Redeploy after changes:** `bash scripts/deploy.sh --pull`.

## Testing

**Automated tests** (75 tests: booking rules, concurrency, SOP gate, pages, login, health, API, CLI, config, and hygiene) need a PostgreSQL:

```bash
docker run -d --name biolab-pg -e POSTGRES_USER=biolab -e POSTGRES_PASSWORD=biolab-local \
    -e POSTGRES_DB=biolab -p 127.0.0.1:55432:5432 postgres:16-alpine
docker exec biolab-pg psql -U biolab -c "CREATE DATABASE biolab_test"
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt     # Windows: .venv\Scripts\pip
.venv/bin/python -m pytest
```

Use `127.0.0.1`, not `localhost`: on Windows, `localhost` tries IPv6 first and each connection stalls for seconds.

**Continuous integration (GitHub Actions & SonarCloud):** `.github/workflows/ci.yml` runs on pushes to `main` and `bundle*/*` branches and on pull requests into `main`. It checks Python syntax/imports (`ruff`) and LF shell endings, verifies `db/schema.sql` + `db/seed_dev.sql` load cleanly on PostgreSQL 16, runs `pytest` with an 85% coverage gate, validates research decision records (`scripts/check_decision_records.py`), enforces secret and Compose hygiene, builds and smoke-tests the non-root `Dockerfile`, and runs SonarCloud Code Analysis (`sonar-project.properties`) once `SONAR_TOKEN` is added in repository Secrets.

**Brief test cases T1–T8, demo script & AI declaration:** the master verification sheet is in [`docs/testing/test-sheet.md`](docs/testing/test-sheet.md), the live demo script (task 6.4) is in [`docs/testing/demo-script.md`](docs/testing/demo-script.md), the AI-assistance declaration (task 6.3) is in [`docs/testing/ai-assistance-declaration.md`](docs/testing/ai-assistance-declaration.md), the integration review plan is in
[`docs/integration/integration-review.md`](docs/integration/integration-review.md), and local runs of T2, T3 and T8 are in
[`docs/deployment/local-verification.md`](docs/deployment/local-verification.md). Evidence goes in
`evidence/<test-id>/` (see [`evidence/README.md`](evidence/README.md)).

**Image measurement (decision D3):** `bash experiments/docker/measure_images.sh` (10–20 minutes).

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `docker compose up` stops with `set POSTGRES_PASSWORD in .env` | `.env` missing or incomplete | `cp .env.example .env` and fill it in |
| `db` won't start: `bind source path does not exist: /mnt/biolab-data/pgdata` | EBS volume not mounted (deliberate safety stop) | `findmnt /mnt/biolab-data`; `sudo mount -a`; check `/etc/fstab`; then `bash scripts/deploy.sh` |
| `db` exits: `initdb: directory ... exists but is not empty` | `PGDATA` points at the mount root (`lost+found`) | Use the subdirectory `/mnt/biolab-data/pgdata` |
| `/health` returns 503 | App can't reach the database | `docker compose ps`; `docker compose logs app` (look for `failed to resolve host 'db'`); `docker compose start db` |
| App container `unhealthy` but not restarted | Docker doesn't restart unhealthy containers, only exited ones | Find the cause in `docker compose logs app`, then `docker compose restart app` |
| Container stays `Exited (137)` | It was stopped or killed manually, which the restart policy respects | `docker compose up -d` |
| S3 calls fail: `Unable to locate credentials` | Metadata hop limit is 1, or the instance profile is missing | `aws ec2 modify-instance-metadata-options --instance-id <id> --http-tokens required --http-put-response-hop-limit 2 --http-endpoint enabled` |
| SOP link shows `AccessDenied` / `Request has expired` | Presigned URL expired, or the lab session ended | Reload the page to get a fresh link |
| Can't reach the site after restarting the lab | New public IP | `deploy.sh` prints it; or check the EC2 console |
| SSH times out | Your IP changed; SG allows only the old `/32` | Update the port 22 rule to your current IP |
| Edited `db/schema.sql` but nothing changed | Init scripts only run on an empty data directory | Add a migration in `db/migrations/` (see `docs/database/schema.md`) |
| `bad interpreter: /bin/bash^M` | File checked out with Windows line endings | `.gitattributes` prevents this; re-clone, or `sed -i 's/\r$//' <file>` |

## Teardown and cleanup

**Local:** `docker compose -f compose.yaml -f compose.local.yaml down -v` and `docker rm -f biolab-pg`.

**AWS:** delete in this order, then confirm nothing is left with
`aws resourcegroupstaggingapi get-resources --tag-filters Key=Project,Values=biolab-portal`:

1. Generate and save any evidence you still need (logs, screenshots, CLI output) into `evidence/` and commit it.
2. Terminate instance `biolab-ec2`.
3. Delete EBS volume `biolab-data` and any volumes restored from snapshots.
4. Delete EBS snapshots `biolab-data-*`.
5. Empty the S3 bucket **including all object versions and delete markers**, then delete the bucket.
6. Release any Elastic IP (idle Elastic IPs are charged).
7. Delete the security group, subnets, route tables, detach and delete the internet gateway, then delete the VPC.

The full cost estimate and the tested cleanup checklist are owned by task 5.5/5.6.

## Team

| Member | ID | Lead area |
|---|---|---|
| Wessam Elhaddad | 23101877 | Solution architect, research, integration |
| Menna Allah Abd El Nasser | 23101603 | AWS compute and networking |
| Eyad Ahmed | 23102371 | Identity and storage |
| Rietal Kamal | 23101565 | Docker and deployment |
| Kenzy Ahmed | 23101586 | Automation and cost |
| Ammar Mahmoud | 23102389 | Testing and documentation |

Who did what, with dates and evidence: [`CONTRIBUTIONS.md`](CONTRIBUTIONS.md).

**AI assistance:** generative AI (Claude, by Anthropic) assisted parts of this project. Each member reviewed and
verified the AI-assisted work in their area; details are in the report's AI-assistance declaration.
