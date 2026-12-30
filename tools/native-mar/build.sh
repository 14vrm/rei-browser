#!/usr/bin/env bash
# MPL-2.0. Run only in the disposable Windows cross-build jobs.
set -euo pipefail
trap 'echo "::error::Native MAR check failed at line $LINENO: $BASH_COMMAND"' ERR
[[ $GITHUB_ACTIONS == true && $SURFER_PLATFORM == win32 && $SURFER_COMPAT == x86_64 ]]
case "$VARIANT" in
  base) offset=0 ;;
  target) offset=1 ;;
  *) exit 2 ;;
esac

# Order builds by commit time, independent of runner scheduling or reruns.
epoch=$(git show -s --format=%ct HEAD)
MOZ_BUILD_DATE=$(date -u -d "@$((epoch + offset))" +%Y%m%d%H%M%S)
export MOZ_BUILD_DATE
SURFER_MOZCONFIG_ONLY=1 npm run build
python3 tools/native-mar/configure.py
(cd engine && ./mach build && ./mach package)

dist=(engine/obj-*/dist)
[[ ${#dist[@]} == 1 ]]
dist=$(realpath "${dist[0]}")
out="$PWD/mar-test"
mkdir "$out"
cp "$dist"/*.en-US.win64.zip "$out/browser.zip"
python3 scripts/verify-rei.py "$out/browser.zip"

# Check the actual package, not just the source configuration.
work=$(mktemp -d)
unzip -q "$out/browser.zip" -d "$work"
app="$work/rei"
python3 tools/native-mar/configure.py "$app" "$MOZ_BUILD_DATE"
header="$dist/../mozilla-config.h"
if [[ ! -f $header ]]; then header="$dist/include/mozilla-config.h"; fi
grep -E '^#define MOZ_VERIFY_MAR_SIGNATURE 1[[:space:]]*$' "$header"

if [[ $VARIANT == target ]]; then
  # Leave signing to the offline workstation. No credentials on the runner.
  signer="$dist/bin/signmar.exe"
  if [[ ! -f $signer ]]; then signer="$dist/../modules/libmar/tool/signmar.exe"; fi
  cp "$signer" "$out/"
  export MAR="$dist/host/bin/mar" MOZ_PRODUCT_VERSION=1.28b8 MAR_CHANNEL_ID=reimar
  bash engine/tools/update-packaging/make_full_update.sh "$out/unsigned.mar" "$app" rei
  "$MAR" -T "$out/unsigned.mar" > "$out/contents.txt"
  grep -Fq 'MAR channel name: reimar' "$out/contents.txt"
  grep -Fq 'Product version: 1.28b8' "$out/contents.txt"
  for file in updatev3.manifest rei.exe updater.exe xul.dll; do
    grep -Fq $'\t'"$file" "$out/contents.txt"
  done
fi
echo "$VARIANT Windows x64 b8 build $MOZ_BUILD_DATE ($GITHUB_SHA)" >> "$GITHUB_STEP_SUMMARY"
(cd "$out" && sha256sum ./* > SHA256SUMS)
