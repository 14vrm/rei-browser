# Linux packaging and AUR handoff

b5 is a review branch. No release, repository signing or public package upload runs here. The packaging scripts target x86_64. The browser still displays b5. Debian needs a leading digit, so its package version is 0~b5-1. Other native recipes use b5 with packaging revision 1.

## Test the formats

Use a disposable Ubuntu runner with Python 3.11+, desktop-file-utils, rpm, dpkg, squashfs-tools, curl, Flatpak and flatpak-builder. The [fixture workflow](../.github/workflows/rei-linux-packages.yml) documents the runtime and Firefox BaseApp installation. Its fixture substitutes /usr/bin/true and exercises packaging only. The [Linux workflow](../.github/workflows/rei-linux.yml) also has an optional check_formats input for testing the compiled browser on the runner.

```sh
bash packaging/linux/smoke.sh deb rpm appimage
bash packaging/linux/smoke.sh flatpak
# From the repository root with a trusted, extracted build
bash packaging/linux/package.sh /path/to/rei dist/linux deb rpm appimage flatpak
```

Native packages install to /usr/lib/rei and link /usr/bin/rei. Flatpak installs under /app. The launcher, desktop entry and Rei logo come from this tree. Existing policy keys are preserved and browser self-updates are disabled for package-managed files. AppImage updates currently require replacing the file. The runtime is checked against a pinned SHA-256. To reproduce after a runtime update, supply the matching file via REI_APPIMAGE_RUNTIME. Review a new digest independently before updating the pin.

Before distribution, audit shared libraries, runtime support, source licenses, third-party notices and any restricted components. Verify install, update, uninstall, browser sandbox, desktop activation, default browser integration and profile migration on clean systems. Check Wayland, X11, audio, WebRTC, portals, downloads, printing and GPU acceleration for Flatpak. Its proposed ID is io.github._14vrm.Rei. Confirm ownership and metadata requirements before Flathub submission. Plan signed APT and RPM repositories, an AppImage download with signed checksums and a signed Flatpak repository or Flathub submission separately.

## Preparing the two AUR entries

The AUR holds packaging instructions. Its users either build the browser or repackage a reviewed archive. The two packages install the same paths and cannot coexist.

| Package | Input from a future approved GitHub release |
|---|---|
| rei-browser | rei-b5-source.tar.xz containing rei-b5/ with the matching source tree, lockfile and engine pins |
| rei-browser-bin | rei-b5-linux-x64.tar.xz containing rei/rei and rei/application.ini |

The names above illustrate b5 naming. Recheck [AUR name availability](https://aur.archlinux.org/packages?K=rei-browser) before submitting. Do not publish the review build. Use the approved release's tag and matching checkout. Build a source archive from that exact commit and verify that Surfer can run on the extracted tree without Git metadata. For example, once approved, `git archive --prefix=rei-b5/ b5 | xz -T0 > rei-b5-source.tar.xz` packages tracked sources. Include any required submodules or generated inputs separately. Check the source recipe's downloads, Rust toolchain, npm dependencies and bootstrap behavior in an Arch clean chroot. Pin or vendor remaining network-fetched dependencies before submission. The source build has a separate validation gate from the binary recipe.

On Arch, install base-devel, git, devtools, namcap and Python. Generate both recipes locally from the two archives only after checking them against the maintainer's signed release manifest. The generator records hashes of the supplied files. A locally computed hash alone does not authenticate a release.

```sh
python3 packaging/linux/aur.py /path/to/verified-archives /tmp/rei-recipes
# Repeat in each generated directory as an ordinary user
cd /tmp/rei-recipes/rei-browser-bin
# Add maintainer contact and inspect PKGBUILD and the three support files.
makepkg --verifysource
makepkg --printsrcinfo > .SRCINFO
pkgctl build
namcap PKGBUILD ./*.pkg.tar.zst
```

Run install and launch tests on a disposable Arch system. A new upstream version updates pkgver, refreshes verified checksums and resets pkgrel to 1. Changes only to the packaging increment pkgrel. Regenerate .SRCINFO for every change. Validate ordering with vercmp when leaving beta.

## Publishing after review

1. Register an [AUR account](https://aur.archlinux.org/register). Use a separate key pair, for example `ssh-keygen -t ed25519 -f ~/.ssh/rei_aur`. Choose a new filename if it already exists. Add only the .pub content to your AUR account. Keep the private key outside the repo. Verify the host key against the [AUR homepage](https://aur.archlinux.org/).
2. Select the dedicated key and clone the intended package base. Use a fresh working directory for each package. Stop if another maintainer already owns the name.
3. Copy only the reviewed recipe, metadata and support files. The final push publishes the entry. Repeat for rei-browser after its source build passes independently.

```sh
export GIT_SSH_COMMAND="ssh -i $HOME/.ssh/rei_aur -o IdentitiesOnly=yes"
pkg=rei-browser-bin
git clone "ssh://aur@aur.archlinux.org/$pkg.git" "$pkg"
cd "$pkg"
cp "/tmp/rei-recipes/$pkg/"{PKGBUILD,.SRCINFO,install.sh,rei.desktop,rei.svg} .
git add PKGBUILD .SRCINFO install.sh rei.desktop rei.svg
git diff --cached --check
git diff --cached
git commit -m "Package reviewed Rei Browser release"
git push origin HEAD:master
```

Never commit a browser archive, package, token or private key to the AUR. Keep initial uploads manual. A later automation could use a dedicated, narrowly scoped AUR deploy key in an approval-protected GitHub environment. Keep it separate from release signing and build jobs.

See the [AUR submission guidelines](https://wiki.archlinux.org/title/AUR_submission_guidelines), [PKGBUILD manual](https://man.archlinux.org/man/PKGBUILD.5.en), [.SRCINFO guide](https://wiki.archlinux.org/title/.SRCINFO), [Flatpak manifest reference](https://docs.flatpak.org/en/latest/manifests.html) and [AppImage runtime](https://github.com/AppImage/type2-runtime).
