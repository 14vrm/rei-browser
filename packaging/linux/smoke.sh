#!/usr/bin/env bash
# Build tiny throwaway packages to exercise formats without a browser release.
set -euo pipefail
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
version=$(python3 -c 'import json;print(json.load(open("surfer.json"))["brands"]["release"]["release"]["displayVersion"])')
mkdir -p "$work/rei/distribution" "$work/rei-$version"
cp /usr/bin/true "$work/rei/rei"
printf '[App]\nName=Rei\n' > "$work/rei/application.ini"
echo '{"policies":{"DisableTelemetry":true}}' > "$work/rei/distribution/policies.json"
cp package-lock.json package.json surfer.json "$work/rei-$version/"
tar -C "$work" -cJf "$work/rei-$version-linux-x64.tar.xz" rei
tar -C "$work" -cJf "$work/rei-$version-source.tar.xz" "rei-$version"
python3 packaging/linux/aur.py "$work" "$work/aur"
for pkg in rei-browser rei-browser-bin; do
  (
    cd "$work/aur/$pkg"
    bash -n PKGBUILD
    if command -v makepkg >/dev/null; then
      cp "$work"/*.tar.xz .
      makepkg --printsrcinfo > .SRCINFO
      grep -F "pkgname = $pkg" .SRCINFO
      makepkg --verifysource --nodeps
      if [[ "$pkg" == rei-browser-bin ]]; then
        makepkg --nodeps
        bsdtar -tf ./*.pkg.tar.* | grep -Fx usr/bin/rei
      fi
    fi
  )
done
if [[ ${1:-} == aur ]]; then command -v makepkg; exit; fi
bash packaging/linux/package.sh "$work/rei" "$work/output" "$@"
if [[ -d "$work/check" ]]; then exit 1; fi
if compgen -G "$work/output/*.deb" >/dev/null; then
  dpkg-deb -x "$work/output/"*.deb "$work/check"
  python3 - "$work/check/usr/lib/rei/distribution/policies.json" <<'PY'
import json,sys
p=json.load(open(sys.argv[1]))["policies"]
assert p["DisableTelemetry"] and p["DisableAppUpdate"]
PY
fi
if compgen -G "$work/output/*.AppImage" >/dev/null; then
  (cd "$work"; ./output/*.AppImage --appimage-extract >/dev/null; ./squashfs-root/AppRun)
fi
