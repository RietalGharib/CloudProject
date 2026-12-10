#!/usr/bin/env bash
# =============================================================================
# BioLab Portal: deploy or redeploy the Compose stack on EC2 (task 4.5)
#
#     cd /opt/biolab-portal && bash scripts/deploy.sh [--pull]
#
#   --pull   git pull --ff-only first (deploy the latest main)
#
# Inputs: .env in the repo root (copy of .env.example, filled in).
#         DATA_MOUNT (default /mnt/biolab-data): the EBS data volume mount point.
# What it does, stopping at the first problem with a clear message:
#   1. pre-flight checks: .env complete, dev login off, EBS volume really mounted
#   2. creates DATA_MOUNT/pgdata if missing (PostgreSQL must not use the mount root)
#   3. docker compose up -d --build (only changed containers are recreated)
#   4. waits for both services to report healthy, then calls /health
# Expected result: "Deployed: app healthy at http://<public-ip>/" and exit 0.
# Exit code 1 on any failure; the last lines of the app log are printed.
# No credentials are read or printed (AWS access comes from the instance profile).
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/.."

DATA_MOUNT="${DATA_MOUNT:-/mnt/biolab-data}"
TIMEOUT_SECONDS="${TIMEOUT_SECONDS:-120}"

die() { printf '\nDEPLOY FAILED: %s\n' "$*" >&2; exit 1; }
step() { printf '\n== %s\n' "$*"; }

[[ "${1:-}" == "--pull" ]] && { step "git pull"; git pull --ff-only; }

# ----------------------------------------------------------------- 1. pre-flight
step "Pre-flight checks"
command -v docker >/dev/null || die "docker not installed: run scripts/bootstrap_ec2.sh"
docker compose version >/dev/null 2>&1 || die "docker compose plugin missing: run scripts/bootstrap_ec2.sh"
docker info >/dev/null 2>&1 || die "cannot talk to Docker: is it running, and are you in the docker group (log out/in)?"

[[ -f .env ]] || die ".env not found: cp .env.example .env and fill it in"
# Value of KEY in .env, or "" if absent/commented out. "|| true" matters: under
# set -e + pipefail a missing key would otherwise abort the script silently.
env_value() { { grep -E "^$1=" .env || true; } | tail -1 | cut -d= -f2-; }
for key in POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB DATABASE_URL SECRET_KEY S3_BUCKET; do
    [[ -n "$(env_value "$key")" ]] || die ".env: $key is empty"
done
[[ "$(env_value POSTGRES_PASSWORD)" != "change-me" ]] || die ".env: POSTGRES_PASSWORD is still the placeholder"
[[ "$(env_value SECRET_KEY)" != replace-with-* ]] || die ".env: SECRET_KEY is still the placeholder"
case "$(env_value ENABLE_DEV_LOGIN)" in
    1|true|yes|on) die ".env: ENABLE_DEV_LOGIN must be 0 on EC2 (password-less login)" ;;
esac
echo "  .env complete, development login off"

# The single most dangerous mistake: if the EBS volume is NOT mounted, Docker
# would silently create $DATA_MOUNT/pgdata on the ROOT disk and the database
# would not be on EBS at all (no snapshot, lost with the instance).
pgdata_dir="$(env_value PGDATA_DIR)"; pgdata_dir="${pgdata_dir:-$DATA_MOUNT/pgdata}"
mountpoint -q "$DATA_MOUNT" || die "$DATA_MOUNT is not a mount point: attach and mount the biolab-data EBS volume first"
[[ "$(findmnt -n -o SOURCE --target "$DATA_MOUNT")" != "$(findmnt -n -o SOURCE --target /)" ]] \
    || die "$DATA_MOUNT is on the root disk, not on the EBS data volume"
echo "  $DATA_MOUNT is a separate volume ($(findmnt -n -o SOURCE --target "$DATA_MOUNT"))"

# ------------------------------------------------------------- 2. data directory
if [[ ! -d "$pgdata_dir" ]]; then
    step "Creating $pgdata_dir (empty: PostgreSQL will initialise it and load db/schema.sql)"
    sudo mkdir -p "$pgdata_dir"
fi

# ---------------------------------------------------------------- 3. compose up
step "docker compose up -d --build"
docker compose config --quiet || die "compose.yaml / .env is invalid (see the message above)"
docker compose up -d --build --remove-orphans

# ------------------------------------------------------------------ 4. verify
step "Waiting for healthy services (up to ${TIMEOUT_SECONDS}s)"
deadline=$((SECONDS + TIMEOUT_SECONDS))
while :; do
    app=$(docker compose ps app --format '{{.Health}}' 2>/dev/null || true)
    db=$(docker compose ps db --format '{{.Health}}' 2>/dev/null || true)
    printf '  db=%-10s app=%s\n' "${db:-?}" "${app:-?}"
    [[ "$app" == healthy && "$db" == healthy ]] && break
    if (( SECONDS >= deadline )); then
        docker compose ps
        docker compose logs --tail 30 app
        die "services not healthy after ${TIMEOUT_SECONDS}s (logs above)"
    fi
    sleep 5
done

port="$(env_value APP_PORT)"; port="${port:-80}"
body=$(curl -fsS --max-time 5 "http://127.0.0.1:${port}/health") || die "/health did not return 200"
echo "  /health -> $body"

# Public IP changes after every stop/start in the Learner Lab: print the current one.
token=$(curl -fsS -X PUT --max-time 2 -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' \
    http://169.254.169.254/latest/api/token 2>/dev/null || true)
ip=$(curl -fsS --max-time 2 -H "X-aws-ec2-metadata-token: $token" \
    http://169.254.169.254/latest/meta-data/public-ipv4 2>/dev/null || echo "<public-ip>")
printf '\nDeployed: app healthy at http://%s/\n' "$ip"
