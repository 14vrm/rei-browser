#!/usr/bin/env bash
# Exercise the same common/platform concatenation used by Surfer.
set -eo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
export HOME="$tmp" ZEN_RELEASE=1 REI_CACHE=off
unset GITHUB_ACTIONS ZEN_CROSS_COMPILING REI_PGO_DIR REI_PGO_VALIDATED
ac_add_options() { echo "$*"; }
mk_add_options() { echo "$*"; }
xcrun() { return 1; }
profile() (
  REI_BUILD_PROFILE=$1 REI_LTO=$2 REI_PGO=$3
  source configs/common/mozconfig
  source "configs/$platform/mozconfig"
)
reject() {
  if profile "$@" > /dev/null 2>&1; then
    echo "Unexpectedly accepted $*" >&2
    exit 1
  fi
}
for platform in windows linux macos; do
  for SURFER_COMPAT in x86_64 aarch64; do
    for default in "" auto; do
      profile development "$default" "" > "$tmp/default-dev"
      grep -qx -- '--disable-lto' "$tmp/default-dev"
      profile release "$default" "" > "$tmp/default-release"
      grep -qx -- '--enable-lto=cross,thin' "$tmp/default-release"
      if grep -q -- '--enable-profile-' "$tmp/default-release"; then exit 1; fi
    done
    profile development off off > "$tmp/dev"
    grep -qx -- '--enable-optimize' "$tmp/dev"
    grep -qx -- '--disable-lto' "$tmp/dev"
    grep -qx 'export CARGO_INCREMENTAL=1' "$tmp/dev"
    if grep -Eq -- '--enable-(lto|profile-)' "$tmp/dev"; then exit 1; fi
    for lto in off thin full; do
      profile release "$lto" off > "$tmp/release"
      grep -qx -- '--enable-optimize' "$tmp/release"
      grep -qx 'export CARGO_INCREMENTAL=0' "$tmp/release"
      [[ $(grep -c -- '-lto' "$tmp/release") == 1 ]]
      if [[ $lto == off ]]; then
        grep -qx -- '--disable-lto' "$tmp/release"
      else
        grep -qx -- "--enable-lto=cross,$lto" "$tmp/release"
      fi
    done
  done
done
reject development thin off
reject development off generate
reject release invalid off
reject invalid off off
reject release off use
REI_PGO_DIR=$tmp
echo fixture > "$tmp/merged.profdata"
echo fixture > "$tmp/en-US.log"
reject release off use
REI_PGO_VALIDATED=1 profile release off use > "$tmp/use"
grep -qx -- '--enable-profile-use=cross' "$tmp/use"
profile release off generate > "$tmp/gen"
grep -qx -- '--enable-profile-generate=cross' "$tmp/gen"
SCCACHE_PATH=$tmp/sccache
echo '#!/bin/sh' > "$SCCACHE_PATH"
chmod +x "$SCCACHE_PATH"
REI_CACHE=required GITHUB_ACTIONS=true profile development off off > "$tmp/ci"
grep -Fqx -- "--with-ccache=$SCCACHE_PATH" "$tmp/ci"
grep -Fqx "export RUSTC_WRAPPER=$SCCACHE_PATH" "$tmp/ci"
echo "Rei compiler profile tests passed"
