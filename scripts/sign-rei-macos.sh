#!/usr/bin/env bash
# MPL-2.0. Run only on a private macOS signing host with a reviewed bundle.
set -euo pipefail
[[ $(uname -s) == Darwin && $# == 4 ]] || { echo "Expected application, signing plan, identity, notary profile" >&2; exit 2; }
app=$(cd "$1" && pwd -P)
plan=$2
identity=$3
profile=$4
[[ "$app" == *.app && "$identity" == "Developer ID Application: "* && -n "$profile" ]]
[[ -s "$plan" && -d "$app/Contents/MacOS" ]]
tmp=$(mktemp -d)
trap 'rm -f "$tmp/notary.zip"; rmdir "$tmp"' EXIT
# Tab-separated, inside-out. Explicit entitlements per binary. The root must be last.
root=false
while IFS=$'\t' read -r target entitlement; do
  [[ -n "$target" && "$target" != /* && "$target" != *..* && $root == false ]]
  path="$app/$target"
  python3 - "$app" "$path" <<'PY'
import sys
from pathlib import Path
root, target = [Path(p).resolve(strict=True) for p in sys.argv[1:]]
target.relative_to(root)
PY
  opts=()
  if [[ "$entitlement" != "-" ]]; then
    plutil -lint "$entitlement"
    opts+=(--entitlements "$entitlement")
  fi
  if [[ "$target" == "." ]]; then root=true; path="$app"; fi
  codesign --force --timestamp --options runtime --sign "$identity" "${opts[@]}" "$path"
done < "$plan"
[[ "$root" == true ]]
codesign --verify --deep --strict --verbose=2 "$app"
ditto -c -k --keepParent "$app" "$tmp/notary.zip"
xcrun notarytool submit "$tmp/notary.zip" --keychain-profile "$profile" --wait
xcrun stapler staple "$app"
xcrun stapler validate "$app"
spctl --assess --type execute --verbose "$app"
