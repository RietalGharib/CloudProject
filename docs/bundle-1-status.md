# Bundle 1: Architect & Integration, deliverables and status

Bundle 1 lead: Wessam Elhaddad (ID 23101877)

| Task | Deliverable | Status |
|---|---|---|
| 1.1 Database schema + diagram | `db/schema.sql`, `docs/database/schema.md`, `docs/database/er-diagram.svg` / `.png`, `db/seed_dev.sql` | **Done**: loads on PostgreSQL 16 and is covered by tests |
| 1.2 AWS architecture diagram | `docs/architecture/architecture.svg` / `.png` | **Done**. Updated 2026-12-12 to show both Compose networks (F1-3). Deployed AWS IDs are in the inventory in `integration-review.md` |
| 1.3 Integration reviews | `docs/integration/contracts.md`, `docs/integration/integration-review.md`, `scripts/integration_check.sh` | **Review 0 done** (12 findings). **Review 1 pre-run 2026-12-12**: results and evidence in `evidence/review1/`, risks K1–K8, findings F1-1 to F1-11 (F1-1 port 80 fixed by Bundle 2 on 2026-12-14). Inventory has every resource ID, EBS and S3 included (2026-12-16). `integration_check.sh` hardened (F1-5). Review 2 runs in Week 14 |
| 1.4 Booking conflict check | `app/bookings/service.py`, `app/bookings/api.py`, 3 test files | **Done**: 38 tests pass; measured in D4 |
| 1.5 SOP acknowledgement gate | `app/sop_gate/` | **Done**: `publish_sop_version()` is the hook for task 3.7 |
| 1.6 Booking page UI | `app/templates/bookings/`, `app/bookings/routes.py` | **Done**: screenshots in `docs/ui/` |
| 1.7 Technician schedule UI | `app/templates/technician/`, `app/technician/routes.py` | **Done**: day and week views, cancel with reason |
| 1.8 Report: Introduction + Architecture | `report/01-introduction.md`, `report/02-architecture.md`, `report/appendix-a-database-schema.md`, `report/build/sections-1-2-introduction-architecture.docx` | **Done**: §1 0.9 page, §2 2.6 pages with Figure 1 (A4, measured 2026-12-15); the ER diagram moved to Appendix A, which does not count toward the page limit. §2.1 has a deployment-status line (16 December): update it once the app runs on EC2 |
| 1.9 Research section | `docs/decisions/D4-booking-conflict-enforcement.md` (with measurement), `docs/decisions/TEMPLATE.md`, D1–D3 (owned by 2.8, 3.8, 4.8), `scripts/check_decision_records.py`, `report/04-research-and-tradeoffs.md` | **Done**: D4 cut to one page (0.85 page). §4 compiled with D1, D3 and D4, which meets the brief's three-record minimum. D2 (3.8) is still a template (F1-7); rerun the compile command below when it is written |

## Run it locally (Windows, PowerShell)

```powershell
# 1. PostgreSQL in Docker (127.0.0.1, not localhost; see F0-11)
docker run -d --name biolab-pg -e POSTGRES_USER=biolab -e POSTGRES_PASSWORD=biolab-local -e POSTGRES_DB=biolab -p 127.0.0.1:55432:5432 postgres:16-alpine
docker cp db/schema.sql biolab-pg:/tmp/schema.sql; docker cp db/seed_dev.sql biolab-pg:/tmp/seed_dev.sql
docker exec biolab-pg psql -U biolab -d biolab -f /tmp/schema.sql
docker exec biolab-pg psql -U biolab -d biolab -f /tmp/seed_dev.sql
docker exec biolab-pg psql -U biolab -c "CREATE DATABASE biolab_test"

# 2. Python environment
python -m venv .venv; .venv\Scripts\pip install -r requirements-dev.txt

# 3. Tests (rebuild the schema in biolab_test every run)
.venv\Scripts\python -m pytest

# 4. App with the development login at http://127.0.0.1:5055
.venv\Scripts\python scripts/run_dev.py
```

Concurrency experiment (D4): `.venv\Scripts\python experiments/booking_race.py --dsn postgresql://biolab:biolab-local@127.0.0.1:55432/biolab_experiment` (create that database first). It takes a few minutes, mostly design B waiting on deadlocks.

Compile the research section once D1–D3 are finished:

```powershell
.venv\Scripts\python scripts/check_decision_records.py --compile --docx
```

Rebuild the Word version of sections 1–2 after editing the Markdown:

```powershell
.venv\Scripts\python scripts/md_to_docx.py report/build/sections-1-2-introduction-architecture.docx report/01-introduction.md report/02-architecture.md report/appendix-a-database-schema.md
```

## What other bundles need from Bundle 1 (send them these)

- **Everyone:** `docs/integration/contracts.md` (resource names, ports, env vars, endpoint names, S3 layout).
- **Bundle 2:** names and CIDRs (contracts §1), metadata hop limit 2; the endpoints `auth.login` / `auth.logout` and the `g.user` shape for 2.7.
- **Bundle 3:** `publish_sop_version()` for 3.7; the `sops.open` endpoint for 3.6; the PGDATA subdirectory rule (F0-3).
- **Bundle 4:** service names `app` / `db`, `wsgi:app`, `GET /health`, `db/schema.sql` mounted into initdb, `tzdata` in requirements, `ENABLE_DEV_LOGIN=0`.
- **Bundle 5:** the `Project=biolab-portal` tag for CLI filters and cleanup; opening-hours editing (F0-9); `db/seed_dev.sql` as a starting point for 5.7.
- **Bundle 6:** screenshots in `docs/ui/`, T-test hooks in `integration-review.md`, the figures for the report.
- **F0-1 owner:** resolved. Rietal (Bundle 4) took the R4 storage explanation and the stop/start demo.

## Oral defense: points to know cold

1. Why a **half-open range** `[start, end)`: 10:00–11:00 and 11:00–12:00 don't clash.
2. What the **exclusion constraint** does, and why it needs `btree_gist` (to use `=` on a plain column inside a GiST index).
3. The **three layers** against double booking, and what D4 measured: A double-booked 100/100 rounds; B produced 161 deadlock errors with a 7 s p95; C had 0 / 0.
4. Why acknowledgements point at a **version id**: new versions make old acknowledgements stale automatically; existing bookings keep their version.
5. The **composite foreign keys** that enforce the SOP gate in the database itself.
6. The database's **two levels of isolation**: no published port, plus no security-group rule.
7. What the **private subnet** gives you without a NAT gateway (no internet path either way) and why the stack isn't in it.
8. Why the browser downloads SOPs **directly from S3** with presigned URLs, and why those links die when the lab session ends.
9. Why the **metadata hop limit** must be 2 for containers.
10. Why `PGDATA` must be a **subdirectory** of the EBS mount (`lost+found`).

## AI-assistance declaration

> Generative AI (Claude, by Anthropic) assisted with the Bundle 1 tasks. The Bundle 1 lead reviewed and verified all AI-assisted work.
