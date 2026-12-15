# D4: How should double bookings be prevented?

Owner: Bundle 1 (tasks 1.4, 1.9) · Status: decided · Data: `experiments/booking_race.py`, `experiments/results/booking_race.json`

## Decision question

How do we stop two students holding overlapping bookings on one device, even when they submit at once?

## Alternatives

- **A. Application check only:** `SELECT` for an overlap, then `INSERT` if none (READ COMMITTED).
- **B. Constraint only:** an `EXCLUDE USING gist` constraint makes PostgreSQL reject overlaps.
- **C. Lock + check + constraint:** lock the device row (`FOR UPDATE`), check as in A, keep B.

## Criteria

(1) No double bookings under concurrency; (2) a quick, clear message for the loser; (3) cost; (4) effort.

## Sources

- PostgreSQL 16, Range Types: https://www.postgresql.org/docs/16/rangetypes.html
- PostgreSQL 16, Explicit Locking: https://www.postgresql.org/docs/16/explicit-locking.html

## Evidence

100 rounds of 8 simultaneous requests for one slot (`experiments/booking_race.py`, 2026-12-05).

| Design | Rounds double-booked | Requests failed | Median / p95 time |
|---|---|---|---|
| A | 100 of 100 | 0 | 5.2 / 6.4 ms |
| B | 0 of 100 | 161 of 800 | 6.0 / 7,009 ms |
| C | 0 of 100 | 0 | 13.9 / 22.8 ms |

- [measured] A double-booked every round: all 8 requests saw the slot free before any committed.
- [measured] B's inserts deadlocked; each deadlock waits 1 s (`deadlock_timeout`), so p95 reached 7 s.
- [measured] Uncontended, the lock adds about 0.6 ms per booking (4.23 vs 3.64 ms, 1,000 bookings).
- [estimated] A few attempts per minute per device, so queuing them is invisible to users.

## Choice and justification

**C**: the only design meeting criteria 1 and 2, for one `FOR UPDATE` line and 0.6 ms. The check tells the loser which booking it overlaps; the constraint still stops scripts that skip the lock.

## Limitations

- Measured on a laptop, not EC2: absolute times will differ, the pattern should not.
- Thousands of requests per second on one device would make the lock a bottleneck.
