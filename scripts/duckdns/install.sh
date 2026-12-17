#!/bin/bash
# Installs the DuckDNS updater on the EC2 instance (bonus, run once).
# Usage: sudo scripts/duckdns/install.sh <subdomain>      e.g. biolab-mcp
# Asks for the DuckDNS token at a hidden prompt; it is stored only in
# /etc/biolab/duckdns.curl (root, mode 600).
set -euo pipefail
sub="${1:?usage: sudo $0 <duckdns-subdomain>}"
here="$(cd "$(dirname "$0")" && pwd)"
install -m 755 "$here/duckdns-update" /usr/local/bin/duckdns-update
install -m 644 "$here/duckdns-update.service" "$here/duckdns-update.timer" /etc/systemd/system/
install -d -m 700 /etc/biolab
while :; do
  read -rsp 'Paste DuckDNS token, then Enter: ' t; echo
  t=$(printf %s "$t" | tr -cd '0-9a-f-')
  [ ${#t} -eq 36 ] && break
  [ ${#t} -gt 0 ] && echo "Not a valid token (${#t} chars). Try again."
done
umask 077
printf 'url = "https://www.duckdns.org/update?domains=%s&token=%s&ip="\n' "$sub" "$t" > /etc/biolab/duckdns.curl
unset t
systemctl daemon-reload
/usr/local/bin/duckdns-update
systemctl enable --now duckdns-update.timer
echo "DuckDNS updater installed for $sub.duckdns.org"
