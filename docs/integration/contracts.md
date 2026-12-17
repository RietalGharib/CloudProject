# Integration contracts

Owner: Bundle 1 (architect & integration). These are the names and interfaces every bundle builds against, so the pieces fit together without last-minute renaming. To change one, open a pull request that edits this file and tag the Bundle 1 lead.

## 1. AWS resources

Create every resource with the `Name` below **and** the tag `Project=biolab-portal`. The tag lets the CLI scripts (Bundle 5) find everything with one filter and makes the cleanup checklist (5.6) reliable.

| Resource | Name tag | Values | Owner |
|---|---|---|---|
| Region / AZ | — | `us-east-1` / `us-east-1a` | 2.1 |
| VPC | `biolab-vpc` | `10.0.0.0/16`, DNS hostnames on | 2.2 |
| Public subnet | `biolab-public-a` | `10.0.1.0/24`, us-east-1a, auto-assign public IPv4 on | 2.2 |
| Private subnet | `biolab-private-a` | `10.0.2.0/24`, us-east-1a | 2.2 |
| Internet gateway | `biolab-igw` | attached to `biolab-vpc` | 2.2 |
| Public route table | `biolab-public-rt` | `10.0.0.0/16 → local`, `0.0.0.0/0 → biolab-igw`; associated with `biolab-public-a` | 2.2 |
| Private route table | `biolab-private-rt` | `10.0.0.0/16 → local` only; associated with `biolab-private-a` | 2.2 |
| Security group | `biolab-web-sg` | in: TCP 80 from `0.0.0.0/0`; TCP 22 from the team's current IP `/32`; TCP 443 from `0.0.0.0/0` for the bonus HTTPS proxy only (added 2026-12-17; remove it if the bonus is not deployed). **No rule for 5432.** Out: all | 2.3 |
| EC2 instance | `biolab-ec2` | Amazon Linux 2023, `t3.small`, in `biolab-public-a`, SG `biolab-web-sg`, instance profile `LabInstanceProfile`, IMDSv2 required, **metadata hop limit 2** | 2.4 / 3.1 |
| EBS data volume | `biolab-data` | gp3, 10 GiB, **us-east-1a** | 3.3 |
| EBS snapshots | `biolab-data-YYYYMMDD` | from `biolab-data` | 3.4 |
| S3 bucket | `biolab-sop-documents-23102371` (created 2026-12-16; planned as `biolab-sops-<team-suffix>`) | Block Public Access all on, versioning on | 3.5 |

Why hop limit 2: the app runs inside a Docker container, which is one network hop further from the instance metadata service than the host. With a hop limit of 1, IMDSv2 token requests from the container are dropped and boto3 fails with "Unable to locate credentials". Check it with `scripts/integration_check.sh`. Fix it with:

```bash
aws ec2 modify-instance-metadata-options --instance-id <id> --http-tokens required --http-put-response-hop-limit 2 --http-endpoint enabled
```

## 2. Host layout on EC2

| Item | Value |
|---|---|
| EBS data mount point | `/mnt/biolab-data`, ext4, in `/etc/fstab` **by UUID** with `defaults,nofail` |
| PostgreSQL data | `/mnt/biolab-data/pgdata`, bind-mounted to `/var/lib/postgresql/data` in `db`. Use a **subdirectory**: the mount root contains `lost+found`, and `initdb` refuses a non-empty directory. |
| Repository checkout | `/opt/biolab-portal` (owned by `ec2-user`) |
| Published port | host `80` → `app` container `8000` |
| Internal port | `db:5432` on the Compose network only (never in `ports:`) |

## 3. Docker Compose

| Item | Contract |
|---|---|
| Service names | `app`, `db` (scripts and docs use these names). Bonus, only with the Compose profile `bonus`: `mcp`, `agent` and `proxy` (Caddy), all on `frontend` only, so none can reach `db` |
| App command | `gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 90 wsgi:app` (the timeout covers the bonus Assistant page) |
| App health | `GET /health` → `200 {"status": "ok", "database": "ok"}`, or `503` if the database is unreachable (task 4.7) |
| DB health | `pg_isready -U $POSTGRES_USER -d $POSTGRES_DB` |
| Start order | `app` `depends_on: db: condition: service_healthy` |
| Schema load | mount `./db/schema.sql` into `/docker-entrypoint-initdb.d/01-schema.sql` (read-only). Runs only when `pgdata` is empty. |
| Restart policy | `unless-stopped` for every service |
| Published ports | `app` only: host 80 → 8000. Bonus: `proxy` only, host 443. `db`, `mcp` and `agent` publish nothing |

## 4. Environment variables

`.env.example` (task 4.2) must list every key below, with placeholder values only. The real `.env` lives on the instance and is never committed.

| Key | Example placeholder | Used by |
|---|---|---|
| `POSTGRES_USER` | `biolab` | db, app |
| `POSTGRES_PASSWORD` | `change-me` | db, app |
| `POSTGRES_DB` | `biolab` | db, app |
| `DATABASE_URL` | `postgresql://biolab:change-me@db:5432/biolab` | app |
| `SECRET_KEY` | `generate with: python -c "import secrets; print(secrets.token_hex(32))"` | app (session signing) |
| `APP_TIMEZONE` | `Africa/Cairo` | app |
| `AWS_REGION` | `us-east-1` | app |
| `S3_BUCKET` | `biolab-sop-documents-23102371` | app, scripts |
| `PRESIGNED_URL_TTL_SECONDS` | `300` | app |
| `DB_POOL_MAX` | `10` | app |
| `ENABLE_DEV_LOGIN` | `0` (**must be 0 or absent on EC2**) | app |

Bonus keys, optional and commented out in `.env.example`: `COMPOSE_PROFILES` (`bonus` to start the bonus services), `MCP_DOMAIN` (the DuckDNS name, e.g. `biolab-mcp.duckdns.org`), `AGENT_URL` (`http://agent:8002`; empty hides the Assistant page), `GEMINI_API_KEY` (secret: only in the real `.env`), `GEMINI_MODEL` and `GEMINI_BACKUP_MODELS`.

Optional host settings for Compose: `PGDATA_DIR` (default `/mnt/biolab-data/pgdata`) and `APP_PORT` (default 80; 8080 locally).

No AWS access keys appear anywhere: on EC2 the app gets temporary credentials from `LabInstanceProfile` through IMDSv2.

## 5. Application (Flask)

- Factory: `create_app()` in `app/__init__.py`; WSGI entry: `wsgi:app`.
- Every blueprint is registered in `create_app()`. Templates extend `base.html`; forms include `{{ csrf_field() }}`; JSON POSTs send the `X-CSRF-Token` header.
- Signed-in user: `g.user` is `None` or a dict with keys `id`, `email`, `full_name`, `role` (`"student"` | `"technician"`). Protect views with `@login_required` or `@role_required("technician")` from `app/auth.py`.
- Database access: `with db.transaction() as conn:` from `app/db.py` (commits on success, rolls back on error). Rows come back as dicts.
- Accounts: no self-registration. Create and reset them with `docker compose exec app flask --app wsgi create-user <email> --name "<name>" --role student|technician`, `set-password <email>` and `list-users` (`app/cli.py`). Passwords are Werkzeug scrypt hashes.
- **Seed data on EC2:** every account in `db/seed_dev.sql` has the password `biolab-dev-only`, which is public in this repository. If the seed is loaded on EC2, run `set-password` for each seeded account straight away.
- Errors users should see: raise a subclass of `app.errors.RuleViolation` with a plain-language message.

Endpoint names that templates and other bundles rely on:

| Endpoint | URL | Owner | Status |
|---|---|---|---|
| `auth.login`, `auth.logout` | `/login`, `/logout` (POST) | 2.7 | done: email + password (`app/auth.py`, `tests/test_auth.py`) |
| `auth.dev_login` | `POST /login/dev` | 2.7 | local development only; 404 unless `ENABLE_DEV_LOGIN=1` |
| `health` | `GET /health` | 4.7 | done (`app/health.py`, `tests/test_health.py`) |
| `bookings.new`, `bookings.create`, `bookings.mine`, `bookings.cancel` | `/bookings/new`, `POST /bookings`, `/bookings`, `POST /bookings/<id>/cancel` | 1.6 | done |
| `sop_gate.acknowledge` | `POST /acknowledgements` | 1.5 | done |
| `technician.schedule`, `technician.cancel` | `/technician/schedule`, `POST /technician/bookings/<id>/cancel` | 1.7 | done |
| `bookings_api.schedule`, `bookings_api.create` | `GET /api/equipment/<id>/schedule`, `POST /api/bookings` | 1.4 | done |
| `sops.index` | `/sops/` | 3.7 / 5.8 | done (Bundle 3 first version, `app/sops/routes.py`); Bundle 5 may restyle it |
| `sops.open` | `GET /sops/<int:version_id>/open` → 302 to a presigned URL | 3.6 / 3.7 | done (`app/sops/routes.py`, `app/sop_gate/storage.py`) |
| `sops.upload` | `POST /sops/upload` | 3.7 | done: technicians only; calls `publish_sop_version()` |
| `equipment.index` | `/equipment` | 5.7 | to do; nav link appears automatically |
| `index` | `/` → the login page, the technician schedule or the booking page, by role | 1.6 / 1.7 | done |
| `bookings_api.me`, `bookings_api.equipment`, `bookings_api.my_bookings`, `bookings_api.cancel` | `GET /api/me`, `GET /api/equipment`, `GET /api/bookings/mine`, `POST /api/bookings/<id>/cancel` | bonus (4) | done; used by the MCP server |
| `assistant.page`, `assistant.ask` | `/assistant/`, `POST /assistant/ask` | bonus (4) | done; 404 unless `AGENT_URL` is set |

**JSON API sign-in (bonus):** `/api/` also accepts `Authorization: Bearer <token>` with a personal token from `flask --app wsgi create-token` (table `api_tokens`). A token acts as its user with that user's role; token requests need no CSRF header; HTML pages never accept tokens.

## 6. Database

- Schema owner: Bundle 1 (task 1.1), file `db/schema.sql`. Documentation: `docs/database/schema.md`.
- **Publishing an SOP (task 3.7):** upload the PDF to S3 first, then in one transaction call
  `publish_sop_version(conn, equipment_id=…, title=…, s3_key=…, s3_version_id=resp["VersionId"], uploaded_by=g.user["id"], file_sha256=…)`
  from `app/sop_gate/service.py`. It deactivates the old version and activates the new one atomically.
- **Bookings:** always go through `create_booking()` / `cancel_booking()` in `app/bookings/service.py`, never raw INSERTs, so the device lock, opening hours and SOP gate apply.
- Schema changes after the first deployment: add a numbered file in `db/migrations/` and update `schema.md`. The Bundle 1 lead reviews it.
- **API tokens (bonus):** table `api_tokens` (`db/migrations/001_api_tokens.sql`); use `app/api_tokens.py`, which stores only the SHA-256 hash of each token.

## 7. S3 objects

| Item | Contract |
|---|---|
| SOP key | `sops/equipment-<equipment_id>/sop.pdf`. Same key for every version; S3 versioning keeps history. |
| Upload | `ContentType="application/pdf"`; store the returned `VersionId` in `sop_versions.s3_version_id` |
| Download | `generate_presigned_url("get_object", Params={"Bucket", "Key", "VersionId"}, ExpiresIn=PRESIGNED_URL_TTL_SECONDS)` |
| Other prefixes | `backups/` (optional DB dumps, 5.x), `evidence/` (never; evidence lives in Git) |

## 8. Git and evidence

- Branches: `bundle<N>/<short-topic>` (e.g. `bundle3/sop-upload`). Merge to `main` through a pull request reviewed by one other member. Changes to `db/`, `docs/integration/` or `compose.yaml` also need the Bundle 1 lead.
- Evidence files go in `evidence/<test-id>/` (e.g. `evidence/T6/sg-5432-blocked.txt`), named by test ID (task 6.8).
- Never commit `.env`, `*.pem`, or command output that contains credentials or session tokens.
