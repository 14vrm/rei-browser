#!/usr/bin/env bash
# Shared payload for native packages and the Flatpak /app prefix.
set -euo pipefail
payload=$(realpath -e "$1")
prefix=${2:?destination prefix required}
root=$(cd "$(dirname "$0")/../.." && pwd)
icon=${REI_ASSETS:-$root/src/rei/welcome/rei}/rei.svg
desktop=${REI_ASSETS:-$root/build/AppDir}/rei.desktop
id=${3:-rei}
test -x "$payload/rei"
test -f "$payload/application.ini"
grep -qx 'Name=Rei' "$payload/application.ini"
mkdir -p "$prefix"/{bin,lib/rei,share/applications}
cp -a "$payload/." "$prefix/lib/rei/"
ln -s ../lib/rei/rei "$prefix/bin/rei"
install -Dm644 "$icon" "$prefix/share/icons/hicolor/scalable/apps/$id.svg"
sed "s/^Icon=rei$/Icon=$id/" "$desktop" > "$prefix/share/applications/$id.desktop"
python3 - "$prefix/lib/rei/distribution/policies.json" <<'PY'
import json,sys
from pathlib import Path
path=Path(sys.argv[1])
path.parent.mkdir(exist_ok=True)
data=json.loads(path.read_text()) if path.exists() else {}
data.setdefault("policies",{})["DisableAppUpdate"]=True
path.write_text(json.dumps(data,indent=2)+"\n")
PY
