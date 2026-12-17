# Verification Evidence Folder (Task 6.8)

Owner: Bundle 6 — Testing & Documentation (Ammar Mahmoud, 23102389)

Store all command outputs, logs, and screenshots here, grouped by test ID (`T1`–`T8`) and integration check runs (`integration/`).

## Directory layout

| Folder | What goes here | Owner |
|---|---|---|
| `evidence/T1/` | EC2 public HTTP `/health`, browser login & role screenshots | Bundle 2 (2.9) |
| `evidence/T2/` | `docker compose ps`, `docker compose config`, `/health` on EC2 | Bundle 4 (4.9) |
| `evidence/T3/` | Booking persistence across `--force-recreate` and EC2 stop/start | Bundle 4 (4.9) |
| `evidence/T4/` | S3 Block Public Access, `list-object-versions`, presigned URL & expiry | Bundle 3 (3.9) |
| `evidence/T5/` | `findmnt`, `/etc/fstab` UUID entry, EBS snapshot & restore output | Bundle 3 (3.9) |
| `evidence/T6/` | Network allowed/blocked tests (`:80`, `:5432`, `:22`) and IAM allowed/denied (`sts`, `iam create-user`) | Bundle 2 (2.9) / Bundle 3 (3.2) |
| `evidence/T7/` | AWS CLI automation script outputs and error-handling test | Bundle 5 (5.10) |
| `evidence/T8/` | Failure drill logs (`docker compose logs app`, `/health` 503 → 200, restart count) | Bundle 4 (4.9) |
| `evidence/bonus/` | Live EC2 bonus 4-container stack, AI Assistant booking, and portal UI screenshots | Bundle 6 (6.8) |
| `evidence/integration/` | Full `bash scripts/integration_check.sh` run logs (`check-YYYYMMDD-HHMM.txt`) | Bundle 1 (1.3) / All |

## Rules before committing evidence

1. **Name files clearly** with the test/check and date, e.g. `evidence/T6/sg-5432-blocked-20261215.txt` or `evidence/T2/compose-ps-ec2.png`.
2. **Never commit secrets or credentials:** strip `.env` values, session cookies, temporary AWS credentials, or private keys before saving. Hide the AWS Account ID in console screenshots.
3. **Update the test sheet** (`docs/testing/test-sheet.md`) in the same commit with the date, actual output summary, pass/fail status, and relative evidence path.
