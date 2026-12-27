#!/usr/bin/env bash
# Use only the freshly compiled, trusted Rei payload. Nothing is uploaded.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
cd "$here/../.."
version=$(python3 -c 'import json;print(json.load(open("surfer.json"))["brands"]["release"]["release"]["displayVersion"])')
[[ $version =~ ^b[0-9]+$ && $(uname -m) == x86_64 ]]
payload=$(realpath -e "${1:?pass the extracted rei directory relative to repository root}")
out=$(realpath -m "${2:-dist/linux}")
shift
if (( $# )); then shift; fi
[[ $# -gt 0 ]] || set -- deb rpm appimage flatpak
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
mkdir -p "$out"
bash "$here/install.sh" "$payload" "$work/native/usr"
desktop-file-validate "$work/native/usr/share/applications/rei.desktop"
for target do
  case "$target" in
    deb)
      mkdir "$work/native/DEBIAN"
      cat > "$work/native/DEBIAN/control" <<EOF
Package: rei-browser
Version: 0~$version-1
Architecture: amd64
Maintainer: Rei Browser <14vrm@users.noreply.github.com>
Homepage: https://github.com/14vrm/rei-browser
Depends: libgtk-3-0t64 | libgtk-3-0, libdbus-glib-1-2, libxt6t64 | libxt6, libasound2t64 | libasound2, libpulse0, libx11-xcb1, libdrm2, libgbm1, libxcomposite1, libxdamage1, libxrandr2, libxrender1, libstdc++6
Description: Rei web browser with vertical tabs and workspaces
EOF
      deb="$out/rei-browser_0~$version-1_amd64.deb"
      dpkg-deb --root-owner-group -Zxz --build "$work/native" "$deb"
      dpkg-deb --info "$deb"
      dpkg-deb --extract "$deb" "$work/check"
      test -x "$work/check/usr/bin/rei"
      ;;
    rpm)
      rpmbuild -bb --define "_topdir $work/rpm" --define "rei_version $version" \
        --define "rei_payload $work/native" "$here/rei.spec"
      rpmfile="$work/rpm/RPMS/x86_64/rei-browser-$version-1.x86_64.rpm"
      rpm -qpl "$rpmfile" | grep -Fx /usr/bin/rei
      cp "$rpmfile" "$out/"
      ;;
    appimage)
      app="$work/AppDir"
      cp -a "$work/native/usr/lib/rei" "$app"

      mkdir -p "$app/usr"
      cp -a "$work/native/usr/share" "$app/usr/share"
      cp "$app/usr/share/applications/rei.desktop" "$app/"
      cp "$app/usr/share/icons/hicolor/scalable/apps/rei.svg" "$app/"
      ln -s rei.svg "$app/.DirIcon"
      install -m755 build/AppDir/AppRun "$app/AppRun"
      runtime=${REI_APPIMAGE_RUNTIME:-$work/runtime}
      if [[ ! -f "$runtime" ]]; then
        curl -fLsS --retry 3 https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$runtime"
      fi
      echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $runtime" | sha256sum -c -
      mksquashfs "$app" "$work/root.sqfs" -all-root -noappend -comp zstd -no-progress
      image="$out/rei-$version-x86_64.AppImage"
      cat "$runtime" "$work/root.sqfs" > "$image"
      chmod 755 "$image"
      test "$("$image" --appimage-offset)" = "$(stat -c %s "$runtime")"
      ;;
    flatpak)
      id=$(awk '/^app-id:/{print $2}' "$here/rei.yml")
      cp "$here/rei.yml" "$work/$id.yml"
      bash "$here/install.sh" "$payload" "$work/payload" "$id"
      (cd "$work" && flatpak-builder --user --repo=repo build "$id.yml" &&
        flatpak build-bundle repo "$out/rei-$version-x86_64.flatpak" "$id" master)
      ;;
    *) echo "Unknown package type $target" >&2; exit 2 ;;
  esac
done
