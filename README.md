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
| Run | Docker Compose: services `app` and `db` (the optional bonus adds `mcp`, `agent` and `proxy`) |

![Architecture](docs/architecture/architecture.png)

## Contents

1. [Repository layout](#repository-layout)
2. [Prerequisites](#prerequisites)
3. [Run locally](#run-locally)
4. [Deploy on AWS](#deploy-on-aws)
5. [Testing](#testing)
6. [Troubleshooting](#troubleshooting)
7. [Teardown and cleanup](#teardown-and-cleanup)
8. [Bonus (optional): AI agent and MCP server](#bonus-optional-ai-agent-and-mcp-server)
9. [Team](#team)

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

# Bonus only (optional, see the Bonus section):
mcp_server/         MCP server, its Dockerfile and the Caddy HTTPS proxy config
agent_service/      in-app AI agent (Gemini) and its Dockerfile
docs/bonus/         bonus design notes and architecture diagram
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

### 6. Quickstart: deploy Core + AI/MCP Bonus on a new AWS account

To stand up the entire project (web app, PostgreSQL on EBS, S3 SOP storage, and the AI Assistant + MCP bonus) on a brand-new AWS or AWS Academy Learner Lab account:

1. **Provision AWS resources (`us-east-1`):**
   - **VPC & Security Group (`biolab-web-sg`):** Custom VPC with a public subnet + Internet Gateway. Inbound rules: TCP `80` (`0.0.0.0/0`), TCP `22` (`<your-ip>/32`), and TCP `443` (`0.0.0.0/0`, only needed if exposing external HTTPS MCP to Claude/Codex). Never open TCP `5432`, `8001`, or `8002`.
   - **S3 bucket:** Create a globally unique private bucket (e.g. `biolab-sops-<unique-suffix>`) with all 4 **Block Public Access** flags enabled, **Versioning** enabled, and **SSE-S3 (`AES256`)** default encryption.
   - **EC2 + EBS:** Launch one `t3.small` running **Amazon Linux 2023** in the public subnet with public IP enabled, IAM instance profile `LabRole` (or a least-privilege S3/EC2/SSM role), **IMDSv2 required with hop limit 2** (so containers can read the instance role), and an attached **10 GiB encrypted `gp3` EBS volume**.
2. **Connect (SSH or SSM Session Manager) and mount EBS by UUID:**
   ```bash
   lsblk                                         # identify the 10 GiB volume, e.g. /dev/nvme1n1
   sudo mkfs -t ext4 /dev/nvme1n1                # new empty volume only
   sudo mkdir -p /mnt/biolab-data
   UUID=$(sudo blkid -s UUID -o value /dev/nvme1n1)
   echo "UUID=$UUID /mnt/biolab-data ext4 defaults,nofail 0 2" | sudo tee -a /etc/fstab
   sudo mount -a && findmnt /mnt/biolab-data
   ```
3. **Clone the repository and install Docker + Compose:**
   ```bash
   sudo dnf install -y git
   sudo git clone https://github.com/RietalGharib/CloudProject.git /opt/biolab-portal
   sudo chown -R ec2-user: /opt/biolab-portal
   bash /opt/biolab-portal/scripts/bootstrap_ec2.sh
   # log out and back in (or run: newgrp docker) so docker runs without sudo
   ```
4. **Create `/opt/biolab-portal/.env` (never commit this file):**
   ```bash
   cd /opt/biolab-portal
   cp .env.example .env
   # Set strong values for POSTGRES_PASSWORD and SECRET_KEY, set S3_BUCKET=<your-bucket>,
   # AWS_REGION=us-east-1, and keep ENABLE_DEV_LOGIN=0.
   # For the in-app Gemini AI Assistant, also add:
   #   AGENT_URL=http://agent:8002
   #   GEMINI_API_KEY=<key from https://aistudio.google.com>
   # For external HTTPS MCP (Claude / Codex), also add:
   #   MCP_DOMAIN=<your-subdomain>.duckdns.org
   #   COMPOSE_PROFILES=bonus
   ```
5. **Start the stack:**
   - **Core only (`app` + `db`):**
     ```bash
     bash scripts/deploy.sh
     ```
   - **Core + in-app AI Assistant (`app` + `db` + `mcp` + `agent`, works directly over EC2 public IP, no domain needed):**
     ```bash
     docker compose --profile bonus up -d --build app db mcp agent
     ```
   - **Core + full Bonus with external HTTPS MCP (Claude / Codex):** install DuckDNS (`sudo scripts/duckdns/install.sh <subdomain>`), open TCP `443` in `biolab-web-sg`, set `MCP_DOMAIN` and `COMPOSE_PROFILES=bonus` in `.env`, then run:
     ```bash
     bash scripts/deploy.sh
     ```
6. **Load demo data (optional) and verify:**
   ```bash
   # Optional: seed synthetic equipment, SOP records, and demo users, then immediately rotate passwords
   docker compose exec -T db psql -U biolab -d biolab < db/seed_dev.sql
   docker compose exec app flask --app wsgi set-password student.omar@biolab.test
   docker compose exec app flask --app wsgi set-password tech.salma@biolab.test

   # Verify containers, health, AWS ops script, and full integration suite
   docker compose ps
   curl -i http://127.0.0.1/health
   bash scripts/aws_ops.sh status
   bash scripts/integration_check.sh
   ```
   Open `http://<ec2-public-ip>/` in your browser, sign in, confirm **Book equipment**, **My bookings**, **SOPs**, and **Assistant** (when the bonus profile is running).

## AWS CLI automation (Bundle 5)

The reusable `scripts/aws_ops.sh` script uses the active AWS identity
(instance profile / Learner Lab session). It does not store AWS credentials.

Run from the repository root on an authorized AWS shell:

```bash
chmod +x scripts/aws_ops.sh
./scripts/aws_ops.sh --help
./scripts/aws_ops.sh status
./scripts/aws_ops.sh s3-check
./scripts/aws_ops.sh snapshot --dry-run
./scripts/aws_ops.sh cleanup-check
```

To create a real EBS snapshot, run
`./scripts/aws_ops.sh snapshot --name <snapshot-name>` only when a backup
is required and the operator has confirmed the target volume.

`cleanup-check` is read-only: it inventories tagged resources and prints
the teardown order. It does not delete AWS resources. Review the
[Teardown and cleanup](#teardown-and-cleanup) checklist before manually
removing resources. Never commit AWS credentials, session tokens, `.env`,
or private keys.

## Testing

**Automated tests** (143 tests: booking rules, concurrency, SOP gate, equipment management, pages, login, health, S3 storage, API, CLI, config, hygiene, AWS CLI automation, and bonus MCP/agent contracts) need a PostgreSQL:

```bash
docker run -d --name biolab-pg -e POSTGRES_USER=biolab -e POSTGRES_PASSWORD=biolab-local \
    -e POSTGRES_DB=biolab -p 127.0.0.1:55432:5432 postgres:16-alpine
docker exec biolab-pg psql -U biolab -c "CREATE DATABASE biolab_test"
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt     # Windows: .venv\Scripts\pip
.venv/bin/python -m pytest
```

Use `127.0.0.1`, not `localhost`: on Windows, `localhost` tries IPv6 first and each connection stalls for seconds.

**Continuous integration (GitHub Actions & SonarCloud):** `.github/workflows/ci.yml` runs on pushes to `main` and `bundle*/*` branches and on pull requests into `main`. It checks Python syntax/imports (`ruff`) and LF shell endings, verifies `db/schema.sql` + `db/seed_dev.sql` load cleanly on PostgreSQL 16, runs `pytest` with an 85% coverage gate, validates research decision records (`scripts/check_decision_records.py`), enforces secret and Compose hygiene, builds and smoke-tests the non-root `Dockerfile`, and runs SonarCloud Code Analysis (`sonar-project.properties`) once `SONAR_TOKEN` is added in repository Secrets.

**Brief test cases T1–T8, live demo playbook & AI declaration:** the master verification sheet is in [`docs/testing/test-sheet.md`](docs/testing/test-sheet.md), the complete copy-paste live demo playbook (Core + Bonus + Q&A) is in [`docs/testing/live-demo-guide.md`](docs/testing/live-demo-guide.md), the speaker run-of-show (task 6.4) is in [`docs/testing/demo-script.md`](docs/testing/demo-script.md), the AI-assistance declaration (task 6.3) is in [`docs/testing/ai-assistance-declaration.md`](docs/testing/ai-assistance-declaration.md), the integration review plan is in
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
6. Release any Elastic IP if one was allocated (idle Elastic IPs are charged; this deployment uses none, see the bonus DuckDNS step).
7. Delete the security group, subnets, route tables, detach and delete the internet gateway, then delete the VPC.

The full cost estimate and the tested cleanup checklist are owned by task 5.5/5.6.

## Bonus (optional): AI agent and MCP server

> **Not part of the required project.** Everything above is the required project and runs without this section.
> The bonus services only start with the Compose profile `bonus`; without it, `docker compose up` starts `app`
> and `db` exactly as before. Design details: [`docs/bonus/mcp-design.md`](docs/bonus/mcp-design.md).

![Bonus architecture](docs/bonus/architecture.svg)

What it adds:

- **MCP server** (`mcp_server/`): 7 typed tools over Streamable HTTP at `https://<MCP_DOMAIN>/mcp`. Every request
  needs `Authorization: Bearer <token>`; a missing or wrong token gets **401**. Each token belongs to one user and
  every tool calls the app's JSON API with that token, so the app's own rules (roles, ownership, SOP gate, overlaps)
  apply. The MCP server has no database access.
- **In-app AI agent** (`agent_service/`, Google Gemini free tier): the **Assistant** page in the portal. The agent
  discovers its tools from the MCP server and calls them in a loop (decide → call → read result → continue).
- **HTTPS proxy** (Caddy): port 443 with a free Let's Encrypt certificate, forwarding only `/mcp`.
- The same server is used by the app's agent, **Claude** (custom connector) and **Codex**.

### Tools

| Tool | Read / write | Inputs | What it does |
|---|---|---|---|
| `whoami` | read | none | Name, email and role of the token's user |
| `list_equipment` | read | none | Active devices; for students also `sop_state` (acknowledged / required / stale / none) |
| `get_day_schedule` | read | `equipment_id` (int ≥ 1), `date` (YYYY-MM-DD) | Opening hours and bookings that day (students don't see who booked) |
| `find_free_slots` | read | `equipment_id`, `date`, `duration_minutes` (15–480, steps of 15) | Start times free for the whole duration |
| `list_my_bookings` | read | none | The caller's upcoming bookings and recent history |
| `book_equipment` | **write** | `equipment_id`, `date`, `start_time` (HH:MM, :00/:15/:30/:45), `duration_minutes`, `purpose` (≤ 500 chars) | Creates a booking |
| `cancel_booking` | **write** (destructive) | `booking_id` (int ≥ 1), `reason` (≤ 500 chars) | Students: own bookings only; technicians: any, with a reason |

Acknowledging an SOP is deliberately **not** a tool: a person must confirm they read a safety procedure themselves.

### Environment variables (in `.env`, never committed)

| Variable | Example | Purpose |
|---|---|---|
| `MCP_DOMAIN` | `biolab-mcp.duckdns.org` | Public name of the MCP server; Caddy gets the certificate for it |
| `AGENT_URL` | `http://agent:8002` | Turns on the Assistant page (leave empty without the bonus) |
| `GEMINI_API_KEY` | from [Google AI Studio](https://aistudio.google.com) | The agent's model key |
| `GEMINI_MODEL`, `GEMINI_BACKUP_MODELS` | `gemini-3.5-flash` | Optional; backups are used when the free tier is busy |
| `COMPOSE_PROFILES` | `bonus` | Optional; makes every `docker compose` command (and `deploy.sh`) include the bonus services |

### Run locally

```bash
docker compose -f compose.yaml -f compose.local.yaml --profile bonus up -d --build
# only for a database created before the bonus existed: add the token table
docker compose -f compose.yaml -f compose.local.yaml exec -T db psql -U biolab -d biolab < db/migrations/001_api_tokens.sql
```

- MCP server: `http://127.0.0.1:8001/mcp`, or through the proxy at `https://localhost:8443/mcp` (self-signed).
- Assistant page: put `AGENT_URL=http://agent:8002` and `GEMINI_API_KEY=...` in `.env`, then open
  <http://127.0.0.1:8080/assistant/>.

### Deploy on EC2

Do this after the required deployment works (sections above).

1. **Domain name.** The Learner Lab does not allow Elastic IPs, so the public IP changes every session. Use a free
   [DuckDNS](https://www.duckdns.org) name instead: sign in, create a subdomain (e.g. `biolab-mcp`) and set it to the
   instance's current public IP.
2. **Keep the name pointed at the instance.** On the instance run `sudo scripts/duckdns/install.sh biolab-mcp` and paste
   the DuckDNS token at the hidden prompt. It installs a systemd timer that sends the new public IP to DuckDNS at every
   boot and every 10 minutes; the token is stored only in `/etc/biolab/duckdns.curl` (root, mode 600).
   Check: `nslookup biolab-mcp.duckdns.org` returns the instance's public IP.
3. **Open port 443.** Add an inbound rule to `biolab-web-sg`: HTTPS, TCP 443, source `0.0.0.0/0`.
4. **Configure.** In `/opt/biolab-portal/.env` add `MCP_DOMAIN=...`, `AGENT_URL=http://agent:8002`,
   `GEMINI_API_KEY=...` and `COMPOSE_PROFILES=bonus` (type the key in on the instance at a hidden prompt, e.g.
   `read -rs`; never paste it into chat, a screenshot or git).
5. **Add the token table** (only if the database was created before the bonus existed; a database created from the
   current `db/schema.sql` already has it):
   `docker compose exec -T db psql -U biolab -d biolab < db/migrations/001_api_tokens.sql`
6. **Start:** `./scripts/deploy.sh` (or `docker compose up -d --build`), then `docker compose ps`: `proxy`, `mcp` and `agent` should be running
   and healthy. `docker compose logs proxy` should show "certificate obtained successfully". Caddy proves the domain on port 443 (TLS-ALPN), so port 80 stays with
   the app.
7. **Check from your own computer:**
   ```bash
   curl https://<MCP_DOMAIN>/healthz                     # {"status":"ok"}
   curl -i -X POST https://<MCP_DOMAIN>/mcp              # HTTP/1.1 401, WWW-Authenticate: Bearer
   ```

### Tokens

One token per user **and** per client, so each can be revoked on its own. The token is printed once; store it in the
client's secret setting or an environment variable, never in a file in the repository.

```bash
docker compose exec app flask --app wsgi create-token student.omar@biolab.test --label claude
docker compose exec app flask --app wsgi list-tokens student.omar@biolab.test      # never shows tokens
docker compose exec app flask --app wsgi revoke-token <id>
```

### Claude (custom connector)

1. The server must be running at `https://<MCP_DOMAIN>/mcp` (Claude connects from Anthropic's cloud, so `localhost`
   does not work).
2. In Claude: **Settings → Connectors → Add custom connector**.
3. Name: `BioLab Portal`; URL: `https://<MCP_DOMAIN>/mcp` (with the `/mcp` path).
4. Authentication: add the request header `Authorization` with the value `Bearer <token>` (not OAuth).
5. Enable the connector in a chat and ask, for example, "What lab equipment can I book tomorrow afternoon?".

To change the token, remove the connector and add it again. Free Claude accounts can have one custom connector.

### Codex

Put the token in an environment variable, never in the config file:

```bash
export BIOLAB_MCP_TOKEN="<token>"                                              # macOS / Linux
```
```powershell
[Environment]::SetEnvironmentVariable('BIOLAB_MCP_TOKEN', '<token>', 'User')   # Windows, then reopen Codex
```

Add to `~/.codex/config.toml` (used by both the Codex app and the CLI):

```toml
[mcp_servers.biolab]
url = "https://<MCP_DOMAIN>/mcp"
bearer_token_env_var = "BIOLAB_MCP_TOKEN"
```

Fully quit and reopen Codex. In the CLI, `/mcp` lists the server and its 7 tools; then ask Codex to use them.

### Bonus troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `proxy` logs show certificate errors | Domain doesn't point at the current public IP, or port 443 is closed | `sudo systemctl start duckdns-update`, check `nslookup` and the 443 rule; then `docker compose restart proxy` |
| `proxy` exits at start | `MCP_DOMAIN` is empty | Set it in `.env` |
| `421` / "Invalid Host header" | Requests use a name other than `MCP_DOMAIN` | Use exactly `https://<MCP_DOMAIN>/mcp` |
| 401 although a token is sent | Token revoked, mistyped, or `Bearer ` prefix missing | `list-tokens`, or create a new one |
| A tool says "acknowledge the SOP first" | Working as designed: SOP gate | The user acknowledges it on the website |
| Assistant page: "AI service is busy" | Gemini free tier overloaded | Wait a minute; backup models are tried automatically |
| No "Assistant" link in the menu | `AGENT_URL` not set | Add it to `.env` and recreate `app` |
| Codex doesn't list the tools | It started before the variable was set, or still has an old token (server logs 401) | Quit Codex completely; on Windows the desktop app keeps the old environment until you sign out of Windows or restart |

Teardown: the bonus adds the `caddy-data` volume (removed with `docker compose down -v`), the HTTPS rule in `biolab-web-sg`, the DuckDNS name (delete it on duckdns.org) and the API tokens (`revoke-token`).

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
