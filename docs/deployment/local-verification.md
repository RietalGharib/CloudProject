# Local verification of the Compose stack (Bundle 4, Milestone B)

Run by: Rietal Kamal (23101565) · Date: 2026-12-10 · Machine: Windows 11 laptop, Docker Desktop (Engine 29.9.3)
Stack: `docker compose -f compose.yaml -f compose.local.yaml up -d --build` (named volume, seed data, dev login on 127.0.0.1:8080)

These are the **local** runs of T2, T3 and T8 for the Week 13 checkpoint. The same tests must be repeated on EC2 for the final evidence (`evidence/T2`, `evidence/T3`, `evidence/T8`), where the data directory is the EBS volume instead of a named volume.

| Test | Goal | Steps | Expected | Actual | Result |
|---|---|---|---|---|---|
| T2a | Both services run and pass their health checks | `docker compose ps` | `app` and `db` running, healthy; db shows `5432/tcp` with **no** host mapping | `app running healthy 127.0.0.1:8080->8000/tcp`; `db running healthy 5432/tcp` | Pass |
| T2b | App reaches the database over the Compose network | `curl -i http://127.0.0.1:8080/health` | `200 {"database":"ok","status":"ok"}` | `HTTP/1.1 200 OK`, `{"database":"ok","status":"ok"}`, `Cache-Control: no-store` | Pass |
| Slice | Vertical slice: request → app → data created and read back | Dev-login as Omar (student), acknowledge PCR-01 SOP v1, `POST /api/bookings` next workday 16:00–17:00 | `201` with a booking id | `201 {"id":6}` | Pass |
| Rule | Overlapping booking is rejected | Same `POST` again | `409` with a plain-language message | `409 "That time overlaps an existing booking (16:00-17:00)…"` | Pass |
| T3 | Booking survives container recreation | `docker compose up -d --force-recreate`, then sign in and open My bookings | New container IDs; booking 6 still listed | IDs changed (app `0ac1081c2224`→`3cee8127f74f`, db `1a0881ec9990`→`538448c6fe9d`); booking listed | Pass |
| T8a | Crashed app process is restarted automatically | `docker exec biolab-portal-app-1 python -c "import os,signal; os.kill(1, signal.SIGTERM)"` | Container exits, Docker restarts it (`restart: unless-stopped`), healthy again | `RestartCount` 0 → 1, `Up … (healthy)` | Pass |
| Guard | If the EBS volume is not mounted, `db` refuses to start instead of creating an empty database | `PGDATA_DIR=/var/tmp/no-such-ebs/pgdata docker compose -p d3-guardtest up -d db` (a Linux path inside Docker Desktop's VM) | Error, no directory created | `bind source path does not exist: /var/tmp/no-such-ebs/pgdata`; directory not created | Pass |
| T8b | Database outage is visible and diagnosable, and recovers | `docker compose stop db`; `curl /health`; `docker compose logs app`; `docker compose start db`; `curl /health` | 503 while down, the log names the cause, 200 after restart | `503`; log: `failed to resolve host 'db'` + `PoolTimeout`; `200 {"database":"ok","status":"ok"}` after `start db` | Pass |

## Notes for the demo and oral defence

- **Slow shutdown, found and fixed 2026-12-12.** A re-test showed the restart in T8a only happened about 30 s after the crash: each gunicorn worker waited ~5 s per open database-pool thread before exiting (log: `couldn't stop thread 'pool-1-scheduler' within 5.0 seconds`). That also pushed `docker compose stop` past Docker's 10 s limit, so the app was killed instead of stopping cleanly. `app/db.py` now closes the pool at process exit: restart within ~1 s, `stop` in ~1 s with exit code 0, no warnings.
- **`docker kill` does not trigger the restart policy.** Docker treats it as a manual stop, so the container stays `Exited (137)` with `RestartCount 0`. To demonstrate automatic restart, end the process from inside the container (T8a). To demonstrate diagnosis and recovery, stop the container and bring it back yourself (T8b). Both are valid T8 scenarios; they show different things.
- **Why `/health` says 503 and not 500:** the app itself is fine and can explain the problem; the dependency is unavailable. 503 is "Service Unavailable", which is what load balancers and health checks expect.
- **The app does not crash when the database is down;** the pool keeps retrying, and the first request after the database returns succeeds. No restart of `app` is needed.
- **Why the `db` data mount uses the long syntax with `create_host_path: false`:** after an EC2 stop/start, Docker restarts the containers by itself (`restart: unless-stopped`), without running `deploy.sh`'s checks. If the EBS volume failed to mount (`nofail` lets the boot continue), the short `src:dst` syntax would make Docker create an empty `pgdata` on the root disk, and PostgreSQL would start a brand-new empty database. That looks exactly like data loss, with no error. With the guard, the `db` container fails visibly instead. Caveat: on Windows host paths, Docker Desktop's file sharing created the directory anyway. The test above uses a Linux path, which is how EC2 behaves. Confirm it on EC2 during the stop/start demo.
- **The log never leaks the reason to the browser:** `/health` is public on port 80, so it returns only `"database":"error"` and the detail goes to `docker compose logs app`.

## Still to do on EC2 (task 4.6 / finding F0-1)

1. T3 again with the data on the EBS bind mount `/mnt/biolab-data/pgdata`.
2. **EC2 stop/start:** book a slot, stop the instance from the console, start it, note the new public IP, open My bookings. Requires `/etc/fstab` to mount the volume by UUID with `nofail` (task 3.3), otherwise the database starts on an empty directory.
3. Save the outputs under `evidence/T2`, `evidence/T3`, `evidence/T8`.
