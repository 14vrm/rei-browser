#!/usr/bin/env bash
# MPL-2.0. Sign only explicitly reviewed, final package files on an offline host.
set -euo pipefail
[[ $# -gt 1 && $1 =~ ^[0-9A-F]{40}$ ]] || exit 2
fingerprint=$1
shift
[[ ! -e SHA256SUMS && ! -e SHA256SUMS.asc ]]
for path in "$@"; do
  [[ "$path" =~ ^[A-Za-z0-9][A-Za-z0-9._+-]*$ && -f "$path" && ! -L "$path" ]]
  case "$path" in
    *.tar.xz|*.deb|*.rpm|*.AppImage|*.flatpak) ;;
    *) exit 2 ;;
  esac
done
set -o noclobber
sha256sum -- "$@" > SHA256SUMS
gpg --local-user "$fingerprint" --armor --detach-sign SHA256SUMS
gpg --status-fd 1 --verify SHA256SUMS.asc SHA256SUMS |
  awk -v key="$fingerprint" '$2=="VALIDSIG" && ($3==key || $NF==key) {valid=1} END {exit !valid}'
sha256sum --check --strict SHA256SUMS
