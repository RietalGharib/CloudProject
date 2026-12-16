#!/usr/bin/env bash
# =============================================================================
# BioLab Portal: integration check (task 1.3)
#
# Run ON THE EC2 INSTANCE, from the repository root, after `docker compose up -d`:
#     bash scripts/integration_check.sh | tee evidence/integration/check-$(date +%Y%m%d-%H%M).txt
#
# Read-only: it inspects the deployment and changes nothing.
# Inputs (read from ./.env if present, environment variables win):
#     S3_BUCKET, POSTGRES_USER, POSTGRES_DB    required for the S3 and schema checks
#     DATA_MOUNT   default /mnt/biolab-data    EBS data volume mount point
#     APP_URL      default http://127.0.0.1    where the app answers on the host
#     HEALTH_PATH  default /health             task 4.7 health endpoint
# Expected result: every line PASS (SKIP means a tool or input was missing).
# Exit code: 0 if nothing failed, 1 otherwise.
# No credentials are read or printed: AWS calls use the instance profile.
# =============================================================================
set -u -o pipefail

cd "$(dirname "$0")/.." || exit 1

if [[ -f .env ]]; then
    # Load KEY=value lines without executing anything else in the file.
    while IFS='=' read -r key value; do
        [[ "$key" =~ ^[A-Z_][A-Z0-9_]*$ ]] || continue
        [[ -n "${!key:-}" ]] && continue
        value="${value%\"}"; value="${value#\"}"
        export "$key=$value"
    done < <(grep -E '^[A-Z_][A-Z0-9_]*=' .env)
fi

DATA_MOUNT="${DATA_MOUNT:-/mnt/biolab-data}"
APP_URL="${APP_URL:-http://127.0.0.1}"
HEALTH_PATH="${HEALTH_PATH:-/health}"

pass=0; fail=0; skip=0
PASS() { printf '  PASS  %s\n' "$1"; pass=$((pass + 1)); }
FAIL() { printf '  FAIL  %s\n        -> %s\n' "$1" "$2"; fail=$((fail + 1)); }
SKIP() { printf '  SKIP  %s (%s)\n' "$1" "$2"; skip=$((skip + 1)); }
have() { command -v "$1" >/dev/null 2>&1; }
section() { printf '\n== %s\n' "$1"; }

echo "BioLab Portal integration check  $(date -u +%Y-%m-%dT%H:%M:%SZ)  host=$(hostname)"

# ----------------------------------------------------------------------------
section "Secrets and configuration"
# ----------------------------------------------------------------------------
if have git && git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
    tracked_secrets=$(git ls-files | grep -E '(^|/)\.env$|\.pem$|\.key$|(^|/)credentials$' || true)
    if [[ -z "$tracked_secrets" ]]; then PASS "no .env, .pem, .key or credentials files tracked by Git"
    else FAIL "secret-looking files are tracked by Git" "git rm --cached: $tracked_secrets"; fi

    key_hits=$(git grep -nE 'AKIA[0-9A-Z]{16}|aws_secret_access_key|BEGIN (RSA|OPENSSH) PRIVATE KEY' -- ':!scripts/integration_check.sh' ':!.github/workflows/ci.yml' || true)
    if [[ -z "$key_hits" ]]; then PASS "no AWS access keys or private keys in tracked files"
    else FAIL "possible credentials in tracked files" "$(echo "$key_hits" | cut -c1-120 | head -3)"; fi
else
    SKIP "Git secret checks" "not a Git checkout"
fi

if [[ -f .env ]]; then
    missing=""
    for key in POSTGRES_USER POSTGRES_PASSWORD POSTGRES_DB DATABASE_URL SECRET_KEY S3_BUCKET; do
        [[ -n "${!key:-}" ]] || missing="$missing $key"
    done
    if [[ -z "$missing" ]]; then PASS ".env defines every required key"
    else FAIL ".env is missing keys" "add:$missing (see .env.example)"; fi
else
    FAIL ".env exists" "copy .env.example to .env and fill it in"
fi

case "${ENABLE_DEV_LOGIN:-0}" in
    1|true|yes|on) FAIL "development login is disabled" "set ENABLE_DEV_LOGIN=0 in .env and recreate the app container" ;;
    *) PASS "development login is disabled (ENABLE_DEV_LOGIN=${ENABLE_DEV_LOGIN:-unset})" ;;
esac

# ----------------------------------------------------------------------------
section "Containers"
# ----------------------------------------------------------------------------
if have docker && docker compose version >/dev/null 2>&1; then
    for service in app db; do
        state=$(docker compose ps --format '{{.State}} {{.Health}}' "$service" 2>/dev/null | head -1)
        if [[ "$state" == "running healthy" ]]; then PASS "service '$service' is running and healthy"
        elif [[ -z "$state" ]]; then FAIL "service '$service' is running" "not found; run: docker compose up -d"
        else FAIL "service '$service' is running and healthy" "state is '$state'; check: docker compose logs $service"; fi
    done

    if docker compose config 2>/dev/null | awk '/^  db:/{f=1;next} /^  [a-z]/{f=0} f' | grep -qE '^\s+ports:'; then
        FAIL "db service publishes no ports" "remove the 'ports:' block from the db service in compose.yaml"
    else
        PASS "db service publishes no ports in compose.yaml"
    fi

    if docker compose config 2>/dev/null | grep -q "source: ${DATA_MOUNT}/pgdata"; then
        PASS "db data is bind-mounted from ${DATA_MOUNT}/pgdata"
    else
        FAIL "db data is bind-mounted from ${DATA_MOUNT}/pgdata" "set the db volume to ${DATA_MOUNT}/pgdata:/var/lib/postgresql/data"
    fi

    if [[ -n "${POSTGRES_USER:-}" && -n "${POSTGRES_DB:-}" ]]; then
        found=$(docker compose exec -T db psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -tAc \
            "SELECT count(*) FROM pg_constraint WHERE conname IN ('no_overlapping_bookings','booking_requires_acknowledgement')" 2>/dev/null | tr -d '[:space:]')
        if [[ "$found" == "2" ]]; then PASS "schema loaded (overlap and SOP-gate constraints present)"
        else FAIL "schema loaded" "constraints not found; was db/schema.sql mounted into /docker-entrypoint-initdb.d before the first start?"; fi
    else
        SKIP "schema check" "POSTGRES_USER / POSTGRES_DB not set"
    fi
else
    SKIP "container checks" "docker compose not available"
fi

# ----------------------------------------------------------------------------
section "Network"
# ----------------------------------------------------------------------------
if have curl; then
    code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 5 "${APP_URL}${HEALTH_PATH}")
    if [[ "$code" == "200" ]]; then PASS "app answers ${APP_URL}${HEALTH_PATH} with 200"
    else FAIL "app answers ${APP_URL}${HEALTH_PATH} with 200" "got HTTP $code; check: docker compose logs app"; fi
else
    SKIP "HTTP check" "curl not installed"
fi

if have ss; then
    if ss -ltnH '( sport = :5432 )' | grep -q .; then
        FAIL "nothing listens on host port 5432" "$(ss -ltnH '( sport = :5432 )' | head -1)"
    else
        PASS "nothing listens on host port 5432 (database reachable only inside Compose)"
    fi
else
    SKIP "host port check" "ss not installed"
fi

# ----------------------------------------------------------------------------
section "EBS data volume"
# ----------------------------------------------------------------------------
if have findmnt; then
    data_src=$(findmnt -n -o SOURCE --target "$DATA_MOUNT" 2>/dev/null)
    root_src=$(findmnt -n -o SOURCE --target / 2>/dev/null)
    if [[ -n "$data_src" && "$data_src" != "$root_src" ]]; then PASS "$DATA_MOUNT is a separate volume ($data_src)"
    else FAIL "$DATA_MOUNT is a separate volume" "it is on the root disk; attach and mount the biolab-data EBS volume"; fi
else
    SKIP "mount check" "findmnt not installed"
fi

if grep -E "[[:space:]]${DATA_MOUNT}[[:space:]]" /etc/fstab 2>/dev/null | grep -q '^UUID=.*nofail'; then
    PASS "/etc/fstab mounts $DATA_MOUNT by UUID with nofail"
else
    FAIL "/etc/fstab mounts $DATA_MOUNT by UUID with nofail" "device names like /dev/nvme1n1 can change after stop/start; use UUID=... and nofail"
fi

# ----------------------------------------------------------------------------
section "AWS identity, metadata and S3"
# ----------------------------------------------------------------------------
token=$(curl -s -X PUT --max-time 2 -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' http://169.254.169.254/latest/api/token 2>/dev/null || true)
if [[ -n "$token" ]] && have aws; then
    md() { curl -s --max-time 2 -H "X-aws-ec2-metadata-token: $token" "http://169.254.169.254/latest/meta-data/$1"; }
    instance_id=$(md instance-id)
    region=$(md placement/region)
    profile=$(md iam/info | grep -o '"InstanceProfileArn" *: *"[^"]*"' | sed 's/.*:\s*"//; s/"$//')
    if [[ "$profile" == *LabInstanceProfile* ]]; then PASS "instance profile is LabInstanceProfile"
    else FAIL "instance profile is LabInstanceProfile" "attach it: EC2 console > Actions > Security > Modify IAM role (got '${profile:-none}')"; fi

    hop=$(aws ec2 describe-instances --region "$region" --instance-ids "$instance_id" \
        --query 'Reservations[0].Instances[0].MetadataOptions.HttpPutResponseHopLimit' --output text 2>/dev/null)
    if [[ "$hop" =~ ^[0-9]+$ ]] && (( hop >= 2 )); then PASS "metadata hop limit is $hop (containers can reach IMDSv2)"
    elif [[ "$hop" =~ ^[0-9]+$ ]]; then FAIL "metadata hop limit >= 2" "is $hop; run: aws ec2 modify-instance-metadata-options --instance-id $instance_id --http-put-response-hop-limit 2 --http-tokens required --http-endpoint enabled"
    else SKIP "metadata hop limit" "describe-instances not permitted or failed"; fi

    sg_ids=$(aws ec2 describe-instances --region "$region" --instance-ids "$instance_id" \
        --query 'Reservations[0].Instances[0].SecurityGroups[].GroupId' --output text 2>/dev/null)
    if [[ -n "$sg_ids" ]]; then
        # A rule "covers" a port if it is an All-traffic rule (IpProtocol -1, which
        # has no FromPort/ToPort) or its port range includes the port.
        covers() { printf "IpProtocol=='-1' || (FromPort<=\`%s\` && ToPort>=\`%s\`)" "$1" "$1"; }
        # IPv4 and IPv6 sources of every inbound rule that covers port $1.
        sources() {
            aws ec2 describe-security-groups --region "$region" --group-ids $sg_ids \
                --query "SecurityGroups[].IpPermissions[?$(covers "$1")][].[IpRanges[].CidrIp, Ipv6Ranges[].CidrIpv6][][]" \
                --output text 2>/dev/null | tr '\t' ' '
        }
        db_rules=$(aws ec2 describe-security-groups --region "$region" --group-ids $sg_ids \
            --query "SecurityGroups[].IpPermissions[?$(covers 5432)][]" --output text 2>/dev/null)
        if [[ -z "$db_rules" ]]; then PASS "no security-group rule opens port 5432"
        else FAIL "no security-group rule opens port 5432" "remove the inbound rule that covers 5432 (a 5432 rule, a port range or an All-traffic rule) from $sg_ids"; fi

        open_ssh=$(sources 22)
        if [[ "$open_ssh" == *"0.0.0.0/0"* || "$open_ssh" == *"::/0"* ]]; then FAIL "SSH is limited to the team's IP" "22 is open to the whole internet ($open_ssh); restrict it to <your IP>/32"
        elif [[ -n "$open_ssh" ]]; then PASS "SSH is limited to: $open_ssh"
        else PASS "no SSH rule (port 22 closed)"; fi

        # Contract §1: the web app is public, so anyone (including the graders'
        # browsers during the demo) can reach it. A /32 here works only for one IP.
        open_http=$(sources 80)
        if [[ "$open_http" == *"0.0.0.0/0"* ]]; then PASS "port 80 is open to the internet (0.0.0.0/0)"
        else FAIL "port 80 is open to the internet (0.0.0.0/0)" "port 80 allows only: ${open_http:-nothing}; add inbound TCP 80 from 0.0.0.0/0 (contracts §1)"; fi
    else
        SKIP "security-group checks" "could not read the instance's security groups"
    fi
else
    SKIP "instance metadata and AWS checks" "not on EC2, IMDS unreachable, or aws CLI missing"
fi

if have docker && docker compose version >/dev/null 2>&1; then
    arn=$(docker compose exec -T app python -c "import boto3; print(boto3.client('sts').get_caller_identity()['Arn'])" 2>/dev/null | tail -1)
    if [[ "$arn" == *LabRole* ]]; then PASS "app container gets LabRole credentials ($arn)"
    else FAIL "app container gets LabRole credentials" "got '${arn:-error}'; check the hop limit above and that no AWS keys are set in .env"; fi
fi

if have aws && [[ -n "${S3_BUCKET:-}" ]]; then
    bpa=$(aws s3api get-public-access-block --bucket "$S3_BUCKET" \
        --query 'PublicAccessBlockConfiguration.[BlockPublicAcls,IgnorePublicAcls,BlockPublicPolicy,RestrictPublicBuckets]' --output text 2>/dev/null)
    if [[ "$bpa" == $'True\tTrue\tTrue\tTrue' ]]; then PASS "S3 Block Public Access is fully on for $S3_BUCKET"
    else FAIL "S3 Block Public Access is fully on" "got '${bpa:-error}' for $S3_BUCKET"; fi
    versioning=$(aws s3api get-bucket-versioning --bucket "$S3_BUCKET" --query Status --output text 2>/dev/null)
    if [[ "$versioning" == "Enabled" ]]; then PASS "S3 versioning is Enabled"
    else FAIL "S3 versioning is Enabled" "got '${versioning:-error}'; run: aws s3api put-bucket-versioning --bucket $S3_BUCKET --versioning-configuration Status=Enabled"; fi
else
    SKIP "S3 checks" "aws CLI missing or S3_BUCKET not set"
fi

# ----------------------------------------------------------------------------
printf '\nSummary: %d passed, %d failed, %d skipped\n' "$pass" "$fail" "$skip"
(( fail == 0 ))
