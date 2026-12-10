# 4. Research and trade-offs

We investigated the design decisions below before building. Each record compares at least two feasible alternatives against stated criteria, cites official documentation, and labels every piece of evidence as measured (we ran it), estimated (calculated or looked up) or opinion.

| Record | Question | Choice | Key measurement |
|---|---|---|---|
| D4: How should double bookings be prevented? | How do we guarantee that two students never hold overlapping bookings on one device, even when they submit at the same moment? | C, the only option meeting criteria 1 and 2: A is fast but wrong; B is correct but about 1 in 5 losing requests fails after seconds. | A double-booked every round: all 8 requests read "free" before any insert committed. |

> Pending (not yet complete): D1: EC2 or managed compute?, D2: EBS or S3 for each kind of data?, D3: Base image and build design

## 4.1 D4: How should double bookings be prevented?

### Decision question

How do we guarantee that two students never hold overlapping bookings on one device, even when they submit at the same moment?

### Alternatives

- **A. Application check only.** `SELECT` for an overlapping booking, `INSERT` if none (default READ COMMITTED). Simple and portable.
- **B. Database exclusion constraint only.** `EXCLUDE USING gist (equipment_id WITH =, slot WITH &&)` makes PostgreSQL reject overlaps; the app catches the error.
- **C. Device row lock + check + constraint.** Lock the device's `equipment` row (`FOR UPDATE`) so requests for one device run one at a time, then check as in A, keeping B's constraint as a safety net.

### Criteria

1. Zero double bookings under concurrency.
2. Losing requests get a clear message, not an error or a long wait.
3. Cost per booking without contention.
4. Effort to build and explain.

### Sources

- PostgreSQL 16, Range Types: Constraints on Ranges: https://www.postgresql.org/docs/16/rangetypes.html#RANGETYPES-CONSTRAINT
- PostgreSQL 16, Read Committed isolation: https://www.postgresql.org/docs/16/transaction-iso.html#XACT-READ-COMMITTED
- PostgreSQL 16, Row-level locks and deadlocks: https://www.postgresql.org/docs/16/explicit-locking.html#LOCKING-ROWS
- PostgreSQL 16, `deadlock_timeout` (default 1 s): https://www.postgresql.org/docs/16/runtime-config-locks.html#GUC-DEADLOCK-TIMEOUT

### Evidence

100 rounds of 8 simultaneous requests for one slot; PostgreSQL 16.16 in Docker on a laptop; 2026-12-05.

| Design | Rounds double-booked | Requests failed | Median / p95 time |
|---|---|---|---|
| A | 100 of 100 | 0 | 5.2 / 6.4 ms |
| B | 0 of 100 | 161 of 800 | 6.0 / 7,009 ms |
| C | 0 of 100 | 0 | 13.9 / 22.8 ms |

- [measured] A double-booked every round: all 8 requests read "free" before any insert committed.
- [measured] B never double-booked, but concurrent conflicting inserts deadlocked; PostgreSQL aborted one per `deadlock_timeout`, so p95 reached 7 s.
- [measured] C had no double bookings and no errors; losers see "overlaps 10:00–11:00".
- [measured] Without contention, 1,000 bookings averaged 3.64 ms (A), 3.69 ms (B), 4.23 ms (C): the lock adds about 0.6 ms.
- [measured] Our 12-way test (`tests/test_concurrency.py`) failed 4 of 5 runs with B and passed 8 of 8 with C.
- [estimated] At most a few attempts per minute per device (5 devices, a few hundred students), so serialising per device is invisible.
- [opinion] The constraint stays worthwhile: seed scripts or manual SQL that skip the lock still cannot create an overlap.

### Choice and justification

**C**, the only option meeting criteria 1 and 2: A is fast but wrong; B is correct but about 1 in 5 losing requests fails after seconds. The cost is one `FOR UPDATE` line and about 0.6 ms. Each layer has one job: the lock orders requests, the check explains the clash, the constraint guarantees correctness. Code: `create_booking()` in `app/bookings/service.py`; `no_overlapping_bookings` in `db/schema.sql`.

### Limitations

- Measured on a laptop, not EC2; absolute times will differ, the pattern should not.
- Thousands of requests per second on one device would make the lock a bottleneck; SERIALIZABLE with retries would then be worth measuring.
- Databases without exclusion constraints (e.g. MySQL) would need one row per 15-minute slot with a unique key instead.
