#!/usr/bin/env bash
# Intended for a disposable Linux CI worker. No host resolver edits.
set -eu
exe=$(realpath "$1")
if [[ $EUID -eq 0 || ${GITHUB_ACTIONS:-} != true ]]; then
  echo "Run as the unprivileged Actions runner" >&2
  exit 2
fi
status=0
for pair in Cloudflare:1.1.1.1 Google:8.8.8.8 Quad9:9.9.9.9 Comodo:8.26.56.26; do
  resolver=$(mktemp)
  printf 'nameserver %s\n' "${pair#*:}" > "$resolver"
  # Mount only in the new namespace, then drop privileges before starting Rei.
  sudo unshare --mount --propagation private -- /bin/bash -ec '
    mount --bind "$1" /etc/resolv.conf
    exec runuser -u "$2" -- python3 scripts/test-rei-dns.py "$3" --provider "$4"
  ' probe "$resolver" "$(id -un)" "$exe" "${pair%%:*}" || status=1
  unlink "$resolver"
done
exit "$status"
