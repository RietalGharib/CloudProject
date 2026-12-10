"""Experiment for decision record D4: how should BioLab Portal stop two
students booking overlapping slots on the same device?

Three throwaway schemas are created in a scratch database, one per design:
  app_check_only      : SELECT for a clash, then INSERT. No constraint.
  db_constraint       : the same, plus the exclusion constraint on bookings.
  lock_and_constraint : the same, plus a FOR UPDATE lock on the device row
                        first (the design used in app/bookings/service.py).
In each trial, THREADS workers are released at the same instant (barrier) and
all try to book the same new slot the way a web request would, then COMMIT.
A trial is a "double booking" if more than one row lands for its slot.
Deadlock errors raised by PostgreSQL are counted separately.

Part 2 measures what each design costs: the time per booking, for INSERTS
non-overlapping bookings in a row (each in its own transaction).

Usage (scratch database only; the script drops and recreates its three schemas):
  python experiments/booking_race.py --dsn postgresql://biolab:biolab-local@127.0.0.1:55432/biolab_experiment
Writes experiments/results/booking_race.json and prints a Markdown summary.
"""
import argparse
import json
import platform
import statistics
import threading
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

import psycopg

CONSTRAINT = ", CONSTRAINT no_overlap EXCLUDE USING gist (equipment_id WITH =, slot WITH &&)"
# schema name -> (constraint clause, lock the device row first?)
MODES = {
    "app_check_only": ("", False),
    "db_constraint": (CONSTRAINT, False),
    "lock_and_constraint": (CONSTRAINT, True),
}
BASE = datetime(2027, 1, 3, 6, 0, tzinfo=timezone.utc)


def reset_schema(dsn, schema, constraint):
    with psycopg.connect(dsn, autocommit=True) as conn:
        conn.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
        conn.execute(f"DROP SCHEMA IF EXISTS {schema} CASCADE")
        conn.execute(f"CREATE SCHEMA {schema}")
        conn.execute(f"CREATE TABLE {schema}.equipment (id BIGINT PRIMARY KEY)")
        conn.execute(f"INSERT INTO {schema}.equipment SELECT generate_series(1, 10)")
        conn.execute(
            f"""
            CREATE TABLE {schema}.bookings (
                id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                equipment_id BIGINT NOT NULL REFERENCES {schema}.equipment (id),
                user_id BIGINT NOT NULL,
                slot TSTZRANGE NOT NULL
                {constraint}
            )
            """
        )


def attempt(conn, schema, lock, equipment_id, user_id, start, end):
    """One booking request: (lock,) check, insert. Returns (outcome, seconds)."""
    began = time.perf_counter()
    try:
        with conn.transaction():
            if lock:
                conn.execute(f"SELECT id FROM {schema}.equipment WHERE id = %s FOR UPDATE", (equipment_id,))
            clash = conn.execute(
                f"SELECT 1 FROM {schema}.bookings WHERE equipment_id = %s AND slot && tstzrange(%s, %s, '[)')",
                (equipment_id, start, end),
            ).fetchone()
            if clash:
                outcome = "rejected_by_app_check"
            else:
                conn.execute(
                    f"INSERT INTO {schema}.bookings (equipment_id, user_id, slot) VALUES (%s, %s, tstzrange(%s, %s, '[)'))",
                    (equipment_id, user_id, start, end),
                )
                outcome = "inserted"
    except psycopg.errors.ExclusionViolation:
        outcome = "rejected_by_db_constraint"
    except psycopg.errors.DeadlockDetected:
        outcome = "deadlock_error"
    return outcome, time.perf_counter() - began


def race(dsn, schema, lock_device, trials, threads):
    barrier = threading.Barrier(threads)
    outcomes, latencies, lock = Counter(), [], threading.Lock()

    def worker(user_id):
        with psycopg.connect(dsn) as conn:
            for trial in range(trials):
                start = BASE + timedelta(hours=trial)
                barrier.wait()
                outcome, seconds = attempt(conn, schema, lock_device, 1, user_id, start, start + timedelta(hours=1))
                with lock:
                    outcomes[outcome] += 1
                    latencies.append(seconds)

    pool = [threading.Thread(target=worker, args=(u,)) for u in range(1, threads + 1)]
    for t in pool:
        t.start()
    for t in pool:
        t.join()

    with psycopg.connect(dsn) as conn:
        per_slot = conn.execute(
            f"SELECT count(*) AS n FROM {schema}.bookings GROUP BY slot"
        ).fetchall()
    rows_per_trial = [r[0] for r in per_slot]
    double = [n for n in rows_per_trial if n > 1]
    return {
        "trials": trials,
        "threads_per_trial": threads,
        "trials_with_double_booking": len(double),
        "double_booking_rate": round(len(double) / trials, 4),
        "max_rows_for_one_slot": max(rows_per_trial) if rows_per_trial else 0,
        "extra_rows_total": sum(n - 1 for n in double),
        "deadlock_errors": outcomes.get("deadlock_error", 0),
        "outcomes": dict(outcomes),
        "attempt_latency_ms": summarize(latencies),
    }


def insert_cost(dsn, schema, lock_device, inserts):
    """Seconds per uncontested booking (non-overlapping slots), one transaction each."""
    with psycopg.connect(dsn) as conn:
        timings = []
        for i in range(inserts):
            start = BASE + timedelta(days=400, hours=i)
            _, seconds = attempt(conn, schema, lock_device, i % 10 + 1, 1, start, start + timedelta(minutes=45))
            timings.append(seconds)
    return summarize(timings)


def summarize(seconds):
    ms = sorted(s * 1000 for s in seconds)
    return {
        "n": len(ms),
        "mean": round(statistics.mean(ms), 3),
        "median": round(statistics.median(ms), 3),
        "p95": round(ms[int(len(ms) * 0.95) - 1], 3),
        "max": round(ms[-1], 3),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--dsn", required=True, help="scratch database; two schemas are dropped and recreated")
    parser.add_argument("--trials", type=int, default=200)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--inserts", type=int, default=2000)
    parser.add_argument("--out", default=str(Path(__file__).with_name("results") / "booking_race.json"))
    args = parser.parse_args()

    with psycopg.connect(args.dsn) as conn:
        server_version = conn.execute("SHOW server_version").fetchone()[0]

    results = {
        "run_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "environment": {
            "postgres": server_version,
            "python": platform.python_version(),
            "psycopg": psycopg.__version__,
            "client_os": platform.platform(),
        },
        "race": {},
        "insert_cost_ms": {},
    }
    for schema, (constraint, lock_device) in MODES.items():
        reset_schema(args.dsn, schema, constraint)
        results["race"][schema] = race(args.dsn, schema, lock_device, args.trials, args.threads)
        reset_schema(args.dsn, schema, constraint)
        results["insert_cost_ms"][schema] = insert_cost(args.dsn, schema, lock_device, args.inserts)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(results, indent=2), encoding="utf-8")

    print(f"Race: {args.trials} trials x {args.threads} simultaneous requests for the same slot\n")
    print("| Design | Trials with a double booking | Deadlock errors | Median / p95 / max attempt (ms) |")
    print("|---|---|---|---|")
    for schema, r in results["race"].items():
        lat = r["attempt_latency_ms"]
        print(f"| {schema} | {r['trials_with_double_booking']} / {r['trials']} ({r['double_booking_rate']:.1%}) "
              f"| {r['deadlock_errors']} | {lat['median']} / {lat['p95']} / {lat['max']} |")
    print(f"\nUncontested cost: {args.inserts} non-overlapping bookings, one transaction each\n")
    print("| Design | Mean (ms) | Median (ms) | p95 (ms) |")
    print("|---|---|---|---|")
    for schema, r in results["insert_cost_ms"].items():
        print(f"| {schema} | {r['mean']} | {r['median']} | {r['p95']} |")
    print(f"\nRaw results: {out}")


if __name__ == "__main__":
    main()
