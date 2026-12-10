#!/usr/bin/env bash
# =============================================================================
# Decision D3 measurement: compare app image designs (Bundle 4, task 4.8).
#
#   bash experiments/docker/measure_images.sh [output.csv]
#
# Builds four variants from the same requirements.txt and source:
#   naive-full    python:3.13        single stage, COPY . before pip, root
#   naive-slim    python:3.13-slim   same naive Dockerfile, slim base
#   naive-alpine  python:3.13-alpine same naive Dockerfile, musl-based base
#   final         python:3.13-slim   ./Dockerfile: multi-stage, deps layer cached, non-root
# and records for each:
#   size_mb       uncompressed image size (docker image inspect .Size)
#   cold_build_s  build time with --no-cache (base image already pulled)
#   rebuild_s     build time after a one-line change to app code
#   user          the user the container runs as
# Requires: docker with buildx, bash, date, awk. Takes 10-20 minutes the first
# time (the full python:3.13 base image alone is about 1 GB to pull). Changes nothing outside Docker's
# image store except a temporary edit to wsgi.py that is always restored.
# Timings depend on the machine and network: run variants back to back.
# =============================================================================
set -euo pipefail
cd "$(dirname "$0")/../.."

OUT="${1:-experiments/results/image_comparison.csv}"
mkdir -p "$(dirname "$OUT")"
NAIVE=experiments/docker/Dockerfile.naive

# Restore wsgi.py even if a build fails half-way.
cp wsgi.py /tmp/wsgi.py.bak
trap 'cp /tmp/wsgi.py.bak wsgi.py' EXIT

seconds() { date +%s.%N; }

build() {  # build <tag> <dockerfile> <base> [--no-cache]
    local tag=$1 file=$2 base=$3; shift 3
    docker build -q "$@" -f "$file" --build-arg "PYTHON_IMAGE=$base" -t "$tag" . >/dev/null
}

measure() {  # measure <name> <dockerfile> <base>
    local name=$1 file=$2 base=$3 tag="d3-$1"
    docker pull -q "$base" >/dev/null             # keep the download out of the timing
    local t0 t1 t2
    t0=$(seconds); build "$tag" "$file" "$base" --no-cache; t1=$(seconds)
    echo "# d3 rebuild probe $(date +%s%N)" >> wsgi.py   # a code-only change
    build "$tag" "$file" "$base"; t2=$(seconds)
    cp /tmp/wsgi.py.bak wsgi.py
    local size user
    size=$(docker image inspect "$tag" --format '{{.Size}}')
    user=$(docker run --rm --entrypoint id "$tag" -un)
    # awk for the arithmetic: bc is missing on Amazon Linux 2023 and Git Bash.
    awk -v n="$name" -v b="$base" -v s="$size" -v t0="$t0" -v t1="$t1" -v t2="$t2" -v u="$user" \
        'BEGIN { printf "%s,%s,%.0f,%.1f,%.1f,%s\n", n, b, s / 1048576, t1 - t0, t2 - t1, u }' | tee -a "$OUT"
}

echo "variant,base_image,size_mb,cold_build_s,rebuild_s,user" | tee "$OUT"
measure naive-full   "$NAIVE"     python:3.13
measure naive-slim   "$NAIVE"     python:3.13-slim
measure naive-alpine "$NAIVE"     python:3.13-alpine
measure final        Dockerfile   python:3.13-slim
echo "Saved $OUT  (measured $(date -u +%Y-%m-%dT%H:%MZ) on $(uname -sm), docker $(docker version --format '{{.Server.Version}}'))"
