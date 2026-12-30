<!--
   - This Source Code Form is subject to the terms of the Mozilla Public
   - License, v. 2.0. If a copy of the MPL was not distributed with this
   - file, You can obtain one at http://mozilla.org/MPL/2.0/.
   -->

# Rei Browser

<img src="configs/branding/release/logo128.png" width="80" alt="Rei">

Rei is a desktop browser with vertical tabs, workspaces, a Fuji sunrise
theme and a dedicated settings window. **b8** is a development build.
Enhanced Tracking Protection starts in Strict mode. Use the shield in
the address bar to add a site exception if a page stops working.

## Memory Saver

Open **Settings → Performance** to choose a mode, set a workspace timeout
or protect websites from automatic unloading. Balanced is the default.
A dashed outline marks an unloaded tab. Selecting it reloads the page.
Read [how Memory Saver works](docs/b6-memory-management.md) for safety limits.

## b8 update testing

The [candidate workflow](.github/workflows/b8-candidate.yml) builds an isolated
Windows x64 MAR pair alongside the standard packages. These test builds only
contact the loopback fixture and require dedicated test signatures. No public
update channel is live. Use [the test guide](docs/b8-update-verification.md)
only with disposable installations. Package-managed Linux users should update
through their package manager.

## Builds

Run a platform workflow manually. Beta builds upload unencrypted test
artifacts by default. Anyone can download them from the public workflow run
for seven days (three for MAR experiments). Clear **Upload unencrypted test files** for a verification-only
build. Test artifacts are unsigned and are not releases.

| Platform | Workflow | Package |
| --- | --- | --- |
| Windows x64 | [Windows](https://github.com/14vrm/rei-browser/actions/workflows/rei-windows.yml) | Installer and portable ZIP |
| Linux x64 | [Linux](https://github.com/14vrm/rei-browser/actions/workflows/rei-linux.yml) | tar.xz and optional DEB, RPM, AppImage and Flatpak |
| macOS Apple Silicon | [macOS](https://github.com/14vrm/rei-browser/actions/workflows/rei-macos.yml) | DMG |

Builds are unsigned development artifacts. [Release verification](docs/rei-releases.md)
covers Windows installer metadata. Ordinary private windows do not route
through Tor. The [Tor experiment](docs/tor-window.md) remains disabled.

See the [b5 test report](docs/b5-report.md) and
[Linux packaging and AUR guide](docs/linux-packaging.md).

## Window sync

Rei can keep tabs and workspaces in sync across windows on the same device.
Open **Settings → Tabs** to choose which tabs to share between windows.
These controls are separate from account sync across devices.

## Development

Read the [contribution guide](CONTRIBUTING.md) for local checks.

## Credits

Rei Browser is made by [14vrm](https://github.com/14vrm).
It builds on the Zen OSS Team's [Zen Browser 1.28b](https://github.com/zen-browser/desktop/releases/tag/1.28b)
at `05e2b84a651c98e16c7e5d574d32bd69c0efd009` and Firefox 162.0.2.
See [upstream credits](docs/upstream-README.md) and the source license
notices. Upstream DRM authorization and signing credentials do not transfer to Rei.
