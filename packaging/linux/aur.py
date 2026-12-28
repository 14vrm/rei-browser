#!/usr/bin/env python3
"""Generate local Arch recipes for an already reviewed pair of release inputs."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import tarfile

ROOT=Path(__file__).resolve().parents[2]
VERSION=json.loads((ROOT/"surfer.json").read_text())["brands"]["release"]["release"]["displayVersion"]
if not re.fullmatch(r"b[1-9][0-9]*",VERSION):
    raise ValueError("Review the package version scheme after beta")

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()

def generate(artifacts,output,binary):
    package="rei-browser-bin" if binary else "rei-browser"
    archive=f"rei-{VERSION}-"+("linux-x64" if binary else "source")+".tar.xz"
    payload=artifacts/archive
    prefix="rei" if binary else f"rei-{VERSION}"
    with tarfile.open(payload,"r:xz") as tf:
        required=["rei","application.ini"] if binary else ["surfer.json","package-lock.json","package.json"]
        for filename in required:
            if not tf.getmember(prefix+"/"+filename).isfile():
                raise ValueError(filename)
        if not binary and json.load(tf.extractfile(prefix+"/surfer.json"))["version"]!=json.loads((ROOT/"surfer.json").read_text())["version"]:
            raise ValueError("Firefox pin mismatch")
    dest=output/package
    dest.mkdir(parents=True,exist_ok=True)
    files=[ROOT/"packaging/linux/install.sh",ROOT/"build/AppDir/rei.desktop",ROOT/"src/rei/welcome/rei/rei.svg"]
    for f in files:
        shutil.copyfile(f,dest/f.name)
    sums="\n            ".join("'"+digest(f)+"'" for f in [payload,*[dest/f.name for f in files]])
    text=f'''# Maintainer information should be added before submission.
pkgname={package}
pkgver={VERSION}
pkgrel=1
pkgdesc='Rei web browser with vertical tabs and workspaces'
arch=('x86_64')
url='https://github.com/14vrm/rei-browser'
license=('MPL-2.0')
depends=('gtk3' 'dbus-glib' 'libxt' 'libpulse' 'alsa-lib' 'libx11' 'libxcomposite' 'libxdamage' 'libxrandr' 'libxrender' 'libdrm' 'mesa' 'nss' 'ffmpeg')
options=('!strip' '!debug')
source=("$url/releases/download/$pkgver/{archive}" 'install.sh' 'rei.desktop' 'rei.svg')
sha256sums=({sums})
'''
    if binary:
        text+='''makedepends=('python')
provides=("rei-browser=$pkgver")
conflicts=('rei-browser')
'''
    else:
        text+='''makedepends=('python' 'nodejs' 'npm' 'rustup' 'clang' 'llvm' 'lld' 'nasm' 'yasm' 'zip' 'unzip' 'git' 'libcurl-gnutls' 'xorg-server-xvfb' 'autoconf2.13')

build() {
  cd "$srcdir/rei-$pkgver"
  export SURFER_COMPAT=x86_64 SURFER_PLATFORM=linux ZEN_RELEASE_BRANCH=release
  export ZEN_RELEASE=1 REI_BUILD_PROFILE=release REI_LTO=off REI_PGO=off CARGO_INCREMENTAL=0
  export RUSTUP_HOME="$srcdir/rustup" CARGO_HOME="$srcdir/cargo" MOZBUILD_STATE_PATH="$srcdir/mozbuild"
  npm ci
  npm run surfer -- ci --brand release --display-version "$pkgver"
  npm run download
  rustup toolchain install "$(sed -n 's/^channel *= *"\\(.*\\)"/\\1/p' rust-toolchain.toml)" --profile minimal
  sh scripts/fetch-site-search-dump.sh
  npm run import -- --verbose
  node scripts/check-tracking-lists.mjs
  node scripts/check-gecko-memory.mjs
  npm run bootstrap
  bash scripts/download-language-packs.sh
  npm run build
  npm run package
  local archives=(dist/rei-*.tar.xz)
  [[ ${#archives[@]} == 1 ]] || return 1
  tar -xJf "${archives[0]}" -C "$srcdir"
}
'''
    text+='''
package() {
  REI_ASSETS="$srcdir" bash "$srcdir/install.sh" "$srcdir/rei" "$pkgdir/usr"
}
'''
    (dest/"PKGBUILD").write_text(text,encoding="utf8",newline="\n")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("artifacts",type=Path)
    p.add_argument("output",type=Path)
    args=p.parse_args()
    for binary in (True,False):
        generate(args.artifacts,args.output,binary)
