# Contribution log

Each member adds a row when they finish a task (brief §3: member, task, date, commit/evidence). Keep it weekly; task 6.3 owns the final table.

| Member | Task | Date | Commit / evidence |
|---|---|---|---|
| Wessam Elhaddad (23101877) | 1.1 Database schema + ER diagram | 2026-12-05 | `db/schema.sql`, `docs/database/schema.md`, `docs/database/er-diagram.svg` |
| Wessam Elhaddad (23101877) | 1.2 Final AWS architecture diagram | 2026-12-05 | `docs/architecture/architecture.svg` / `.png` |
| Wessam Elhaddad (23101877) | 1.3 Integration: contracts, Review 0 (design review), Review 1/2 checklists, check script | 2026-12-05 | `docs/integration/contracts.md`, `docs/integration/integration-review.md`, `scripts/integration_check.sh` |
| Wessam Elhaddad (23101877) | 1.4 Booking conflict check (device lock + overlap query + exclusion constraint) | 2026-12-05 | `app/bookings/service.py`, `tests/test_booking_rules.py`, `tests/test_concurrency.py` |
| Wessam Elhaddad (23101877) | 1.5 Version-specific SOP acknowledgement gate | 2026-12-05 | `app/sop_gate/`, `tests/test_sop_gate.py` |
| Wessam Elhaddad (23101877) | 1.6 Booking page UI (book, my bookings, cancel) | 2026-12-05 | `app/bookings/routes.py`, `app/templates/bookings/`, `docs/ui/booking-page.jpg`, `docs/ui/sop-gate.jpg` |
| Wessam Elhaddad (23101877) | 1.7 Technician schedule page UI (day/week, cancel with reason) | 2026-12-05 | `app/technician/`, `app/templates/technician/schedule.html`, `docs/ui/technician-schedule-day.jpg` |
| Wessam Elhaddad (23101877) | 1.8 Report: Introduction + Architecture | 2026-12-05 | `report/01-introduction.md`, `report/02-architecture.md`, `report/build/sections-1-2-introduction-architecture.docx` |
| Wessam Elhaddad (23101877) | 1.9 Research section: D4 record with measurement, template, checker/compiler | 2026-12-05 | `docs/decisions/D4-booking-conflict-enforcement.md`, `experiments/booking_race.py`, `scripts/check_decision_records.py` |

Replace the evidence paths with commit hashes once the repository exists (`git log --oneline -- <path>`).
