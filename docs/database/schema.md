# Database schema (task 1.1)

Source of truth: [`db/schema.sql`](../../db/schema.sql). Diagram: [`er-diagram.svg`](er-diagram.svg) (PNG: [`er-diagram.png`](er-diagram.png)).

![BioLab Portal ER diagram](er-diagram.png)

## Tables

| Table | One row is… | Written by | Read by |
|---|---|---|---|
| `users` | a synthetic student or technician account | login feature (2.7), seed (5.7) | every page |
| `equipment` | a bookable device | equipment pages (5.7) | booking + schedule pages |
| `equipment_availability` | a weekly opening window for one device, in lab local time | equipment pages (5.7) | booking rules (1.4) |
| `sop_versions` | one uploaded SOP PDF version, pointing at an S3 object version | SOP upload (3.7) via `publish_sop_version()` | SOP gate (1.5), SOP page (5.8) |
| `sop_acknowledgements` | "user X read SOP version Y" | SOP gate (1.5) | SOP gate, booking page |
| `bookings` | one reserved time slot on one device | booking rules (1.4) | booking + schedule pages |
| `api_tokens` (bonus) | one personal API token, stored only as its SHA-256 hash; added by `db/migrations/001_api_tokens.sql` | `create-token` command, Assistant page (one-request tokens) | JSON API sign-in (`/api/` only), MCP server |

## Rules the database enforces

These hold even if application code has a bug or someone types SQL by hand.

| Rule | How |
|---|---|
| No two confirmed bookings of one device overlap | `EXCLUDE USING gist (equipment_id WITH =, slot WITH &&) WHERE (status = 'confirmed')` (needs the `btree_gist` extension) |
| Back-to-back bookings are allowed | `slot` is a half-open range `[start, end)`; `10:00–11:00` and `11:00–12:00` don't overlap |
| Cancelling frees the slot | the exclusion constraint only covers `status = 'confirmed'` |
| Every booking is backed by an acknowledgement of that exact SOP version | composite FK `(user_id, sop_version_id) → sop_acknowledgements` |
| The acknowledged version belongs to the booked device | composite FK `(sop_version_id, equipment_id) → sop_versions (id, equipment_id)` |
| At most one active SOP version per device | partial unique index `ON sop_versions (equipment_id) WHERE is_active` |
| Version numbers are unique per device | `UNIQUE (equipment_id, version_number)` |
| Cancellation fields are consistent | `CHECK ((status = 'cancelled') = (cancelled_at IS NOT NULL))` |
| History is never lost | `ON DELETE RESTRICT` on bookings, SOP versions and acknowledgements; devices are deactivated (`is_active = false`), not deleted |

## Rules the application enforces

In `app/bookings/service.py` and `app/sop_gate/service.py`, because they depend on "now" or on the lab's time zone:

- the slot is in the future, at most 60 days ahead, on 15-minute steps, and no longer than the device's `max_booking_minutes`;
- the slot fits inside one opening window for that weekday (lab time zone, `APP_TIMEZONE`, default `Africa/Cairo`);
- the acknowledged version is the one that is **active right now** (the FK above only proves it was acknowledged);
- only the active SOP version can be acknowledged.

## Design decisions worth defending in the oral exam

1. **Ranges plus an exclusion constraint, not two timestamp columns.** PostgreSQL can index ranges and reject overlaps itself. A `CHECK` constraint can't look at other rows, and a trigger would re-implement what the exclusion constraint already does. See [decision record D4](../decisions/D4-booking-conflict-enforcement.md) for the measured comparison.
2. **One S3 key per device, with S3 versioning.** Uploading a revised SOP to `sops/equipment-<id>/sop.pdf` creates a new S3 object version. The database stores each upload's `VersionId`, so a presigned URL can point at the exact version a student acknowledged, and the brief's "show a prior version" test (R5) works on real data.
3. **Acknowledgements reference a version id, not a device.** Publishing v3 makes every v2 acknowledgement stale for *new* bookings automatically, with no clean-up job. Existing bookings keep their `sop_version_id`, so they stay valid (proposal, Workflow 2).
4. **Timestamps are `timestamptz` (stored in UTC); opening hours are `time` in lab local time.** Egypt has observed daylight saving time again since 2023. Storing UTC and converting with `zoneinfo` avoids shifting bookings by an hour twice a year.
5. **Identity columns (`GENERATED ALWAYS AS IDENTITY`)**, the SQL-standard replacement for `serial`.

## Loading and changing the schema

- **First start:** mount `db/` into the PostgreSQL container at `/docker-entrypoint-initdb.d/` (task 4.2). The official image runs `schema.sql` (and any other `*.sql`, alphabetically) **only when the data directory is empty**.
- **Development data:** `db/seed_dev.sql` loads four synthetic users, five devices, opening hours, SOP versions and a few bookings on the next lab days. The full synthetic seed for the deployment is task 5.7.
- **After the first deployment, never edit `schema.sql` in place to change a live database.** Add a numbered migration such as `db/migrations/002_add_x.sql`, apply it with `psql`, and also update `schema.sql` so fresh installs match. Tell the Bundle 1 lead, who reviews schema changes (task 1.3).
- **EBS gotcha:** point `PGDATA` at a *subdirectory* of the EBS mount (`/mnt/biolab-data/pgdata`), not the mount root. A freshly formatted ext4 volume contains `lost+found`, and `initdb` refuses to initialise a non-empty directory.

## Verifying

```bash
# Inside the running database container (task 4.2 names the service "db"):
docker compose exec db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c '\d bookings'
# Expect: "no_overlapping_bookings" EXCLUDE USING gist (equipment_id WITH =, slot WITH &&) WHERE (status = 'confirmed')
```

Automated tests covering every rule above: `tests/test_booking_rules.py`, `tests/test_sop_gate.py`, `tests/test_concurrency.py` (38 tests total including the page tests).
