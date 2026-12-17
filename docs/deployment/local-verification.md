# Local verification of the Compose stack (Bundle 4, Milestone B)

Run by: Rietal Kamal (23101565) · Date: 2026-12-10 · Machine: Windows 11 laptop, Docker Desktop (Engine 29.9.3)
Stack: `docker compose -f compose.yaml -f compose.local.yaml up -d --build` (named volume, seed data, dev login on 127.0.0.1:8080)

These are the **local** runs of T2, T3 and T8 for the Week 13 checkpoint. They were repeated on EC2 on 2026-12-16 (`evidence/T2`, `evidence/T3`, `evidence/T8`, summary in `evidence/ec2-run-2026-12-16.md`), where the data directory is the EBS volume instead of a named volume.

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
- **Why the `db` data mount uses the long syntax with `create_host_path: false`:** after an EC2 stop/start, Docker restarts the containers by itself (`restart: unless-stopped`), without running `deploy.sh`'s checks. If the EBS volume failed to mount (`nofail` lets the boot continue), the short `src:dst` syntax would make Docker create an empty `pgdata` on the root disk, and PostgreSQL would start a brand-new empty database. That looks exactly like data loss, with no error. With the guard, the `db` container fails visibly instead. Caveat: on Windows host paths, Docker Desktop's file sharing created the directory anyway. The test above uses a Linux path, which is how EC2 behaves. On EC2 the volume mounted correctly on every boot, including the stop/start test on 2026-12-16, so the guard was never triggered there; the failure case was only tested locally.
- **The log never leaks the reason to the browser:** `/health` is public on port 80, so it returns only `"database":"error"` and the detail goes to `docker compose logs app`.

## Repeated on EC2 (task 4.6 / finding F0-1): done 2026-12-16

1. T3 with the data on the EBS bind mount `/mnt/biolab-data/pgdata`: a test row and two real bookings survived container recreation (`evidence/T3/recreate.txt`, `booking-before.txt`, `booking-after.txt`).
2. **EC2 stop/start:** instance stopped and started from the console; new public IP, volume mounted again by UUID (`nofail`), containers healthy, data present (`evidence/T3/before-stop.txt`, `after-start.txt`).
3. T2 and T8 outputs are in `evidence/T2` and `evidence/T8`; results table in `evidence/ec2-run-2026-12-16.md`.


---

## Bundle 2 - Local Authentication Verification (Task 2.7)

**Tested by:** Menna Allah Abd El Nasser (23101603)  
**Date:** 2026-12-14  
**Environment:** Windows, Docker Desktop, local Compose stack  
**Status:** Local verification passed; EC2 verification pending.

### 1. Local deployment and health checks

The application was deployed locally using:

```bash
docker compose -f compose.yaml -f compose.local.yaml up -d --build
```

Both application and PostgreSQL containers started successfully and passed their health checks.

| Check | Expected | Actual | Result |
|---|---|---|---|
| Application container | Running and healthy | Running and healthy | PASS |
| PostgreSQL container | Running and healthy | Running and healthy | PASS |
| Application port | Local access on port 8080 | 127.0.0.1:8080 mapped to container port 8000 | PASS |
| Database exposure | No published database port | Internal port 5432 only | PASS |
| Health endpoint | HTTP 200 with database status OK | HTTP 200, `{"database":"ok","status":"ok"}` | PASS |

### 2. Manual authentication tests

All authentication tests used the standard email and password login form, not the development login shortcut.

| ID | Test | Expected | Actual | Result |
|---|---|---|---|---|
| AUTH-01 | Incorrect password | Reject login with a generic error | Incorrect email or password message displayed | PASS |
| AUTH-02 | Student login | Valid student can sign in | Student successfully accessed the equipment booking page | PASS |
| AUTH-03 | Logout | End session and return to login | Signed-out confirmation displayed | PASS |
| AUTH-04 | Unauthenticated access to `/bookings` | Redirect to login | Redirected to login with a next parameter | PASS |
| AUTH-05 | Technician login and role restrictions | Technician can access permitted pages but not student-only functionality | Technician identity displayed, restricted access returned 403, and lab schedule opened successfully | PASS |
| AUTH-06 | Repeated failed login attempts | Temporarily throttle further attempts | Too many failed sign-in attempts message displayed | PASS |

**Manual test summary:** 6 passed out of 6.

### 3. Automated authentication tests

A separate PostgreSQL 16 container named `biolab-pg` was created for automated testing.

The dedicated database `biolab_test` was accessed through localhost port 55432. This isolated the destructive test fixtures from the running application's database.

A Python virtual environment was created, and dependencies were installed from `requirements.txt` and `requirements-dev.txt`.

Test command:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_auth.py -v
```

| Metric | Actual result |
|---|---|
| Python version | 3.13.12 |
| Pytest version | 9.2.0 |
| Tests collected | 20 |
| Tests passed | 20 |
| Tests failed | 0 |
| Pass rate | 100% |
| Execution time | 4.27 seconds |

Actual terminal output:

```text
collected 20 items

tests\test_auth.py .................... [100%]

20 passed in 4.27s
```

The automated tests cover credential validation, session handling, safe redirects, CSRF protection, logout, login throttling, development login controls, and user-management commands.

No authentication source-code changes were required to pass these tests.

### 4. Security observations and limitations

- The local application is bound to the loopback interface.
- The application database is not published to the host.
- Automated tests use a separate test database.
- Development login is enabled by the local Compose override only; EC2 deployment must keep it disabled.
- Authentication errors do not disclose whether an email address exists.
- Login throttling is implemented in memory per Gunicorn worker, rather than through a shared distributed rate limiter.
- The automated tests verify the throttling threshold, but the manual browser test did not record the exact attempt count or HTTP 429 response.
- Local results do not establish successful authentication on EC2.

### 5. Evidence references

Suggested screenshot filenames for the local verification evidence:

- `local-containers-healthy.png`
- `local-health-check.png`
- `local-login-wrong-password.png`
- `local-student-login-success.png`
- `local-logout-success.png`
- `local-protected-page-redirect.png`
- `local-technician-access-forbidden.png`
- `local-technician-login-success.png`
- `local-login-throttling.png`
- `local-auth-automated-tests.png`

### 6. Remaining EC2 verification

- [ ] Deploy the application on the configured EC2 instance.
- [ ] Verify application and database container health.
- [ ] Confirm development login is disabled.
- [ ] Verify student and technician authentication.
- [ ] Verify role-based access restrictions.
- [ ] Capture final EC2 evidence.

**Conclusion:** Local authentication verification passed successfully, with 6/6 manual scenarios and 20/20 automated tests passing. Final EC2 verification remains pending.
