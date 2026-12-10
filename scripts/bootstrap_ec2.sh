#!/usr/bin/env bash
# =============================================================================
# BioLab Portal: one-time EC2 host bootstrap (brief R1 "bootstrap steps")
#
# Run ONCE on a fresh Amazon Linux 2023 instance, as ec2-user:
#     sudo dnf install -y git
#     sudo git clone <repo-url> /opt/biolab-portal && sudo chown -R ec2-user: /opt/biolab-portal
#     bash /opt/biolab-portal/scripts/bootstrap_ec2.sh
# then log out and back in (docker group membership), and run scripts/deploy.sh.
#
# Installs: Docker Engine (from the AL2023 repo), the Docker Compose v2 and
# buildx CLI plugins (from their official GitHub releases, checksum-verified,
# because AL2023 does not package them), and git/jq helpers.
# Safe to re-run: every step checks whether it is already done.
# Inputs (optional env vars): COMPOSE_VERSION, BUILDX_VERSION.
# Expected result: last line "Bootstrap complete" and the three versions printed.
# =============================================================================
set -euo pipefail

COMPOSE_VERSION="${COMPOSE_VERSION:-v2.40.3}"
BUILDX_VERSION="${BUILDX_VERSION:-v0.29.1}"
PLUGIN_DIR=/usr/local/lib/docker/cli-plugins

log() { printf '\n== %s\n' "$*"; }
die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }

[[ -r /etc/os-release ]] && . /etc/os-release
[[ "${ID:-}" == "amzn" ]] || die "expected Amazon Linux (found ${ID:-unknown}); adapt the package commands"
[[ $EUID -ne 0 ]] || die "run as ec2-user, not root (the script uses sudo where needed)"

case "$(uname -m)" in
    x86_64)  ARCH=amd64; COMPOSE_ARCH=x86_64 ;;
    aarch64) ARCH=arm64; COMPOSE_ARCH=aarch64 ;;
    *) die "unsupported CPU architecture $(uname -m)" ;;
esac

log "Packages: docker, git, jq"
sudo dnf install -y docker git jq

log "Docker service (start now and at every boot)"
sudo systemctl enable --now docker
if ! grep -qw docker <<<"$(id -nG "$USER")"; then
    sudo usermod -aG docker "$USER"
    echo "Added $USER to the docker group: log out and back in before running deploy.sh"
fi

# install_plugin <name> <url> <sha256-url>
install_plugin() {
    local name=$1 url=$2 sum_url=$3 tmp
    if [[ -x "$PLUGIN_DIR/docker-$name" ]]; then
        echo "docker-$name already installed"; return
    fi
    tmp=$(mktemp -d)
    curl -fsSL -o "$tmp/docker-$name" "$url"
    # Verify the download against the checksum published with the release.
    expected=$(curl -fsSL "$sum_url" | awk '{print $1}')
    actual=$(sha256sum "$tmp/docker-$name" | awk '{print $1}')
    [[ -n "$expected" && "$expected" == "$actual" ]] || die "checksum mismatch for docker-$name"
    sudo install -D -m 0755 "$tmp/docker-$name" "$PLUGIN_DIR/docker-$name"
    rm -rf "$tmp"
}

log "Docker Compose $COMPOSE_VERSION"
base=https://github.com/docker/compose/releases/download/$COMPOSE_VERSION
install_plugin compose "$base/docker-compose-linux-$COMPOSE_ARCH" "$base/docker-compose-linux-$COMPOSE_ARCH.sha256"

log "Docker buildx $BUILDX_VERSION (Compose needs it to build images)"
base=https://github.com/docker/buildx/releases/download/$BUILDX_VERSION
file=buildx-$BUILDX_VERSION.linux-$ARCH
if [[ ! -x "$PLUGIN_DIR/docker-buildx" ]]; then
    tmp=$(mktemp -d)
    curl -fsSL -o "$tmp/docker-buildx" "$base/$file"
    expected=$(curl -fsSL "$base/checksums.txt" | awk -v f="$file" '$2 == f || $2 == "*"f {print $1}')
    actual=$(sha256sum "$tmp/docker-buildx" | awk '{print $1}')
    [[ -n "$expected" && "$expected" == "$actual" ]] || die "checksum mismatch for docker-buildx"
    sudo install -D -m 0755 "$tmp/docker-buildx" "$PLUGIN_DIR/docker-buildx"
    rm -rf "$tmp"
else
    echo "docker-buildx already installed"
fi

log "Versions"
sudo docker version --format 'Docker Engine {{.Server.Version}}'
sudo docker compose version
sudo docker buildx version

echo
echo "Bootstrap complete. Next: mount the EBS data volume at /mnt/biolab-data (task 3.3),"
echo "create .env from .env.example, then run: bash scripts/deploy.sh"
