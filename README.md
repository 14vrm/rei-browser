<!--
   - This Source Code Form is subject to the terms of the Mozilla Public
   - License, v. 2.0. If a copy of the MPL was not distributed with this
   - file, You can obtain one at http://mozilla.org/MPL/2.0/.
   -->

# Rei Browser

<img src="configs/branding/release/logo128.png" width="80" alt="Rei">

Rei is a desktop browser with vertical tabs, workspaces and a dedicated
settings window. The b3 development version targets Windows x64.

## Building and checking a package

The [Windows workflow](.github/workflows/rei-windows.yml) builds an unsigned
installer and portable ZIP on manual dispatch. Run the offline session tests
with `node --test scripts/test-rei-tor.mjs`. Check a packaged ZIP with
`python scripts/verify-rei.py rei-b3-win64.zip`.

The Tor window is an unavailable experiment. Ordinary private windows do
not use Tor. See the [release criteria](docs/tor-window.md).

## Upstream

Based on [Zen Browser 1.28b](https://github.com/zen-browser/desktop/releases/tag/1.28b)
at `05e2b84a651c98e16c7e5d574d32bd69c0efd009` and Firefox 162.0.2.
See the [original project credits](docs/upstream-README.md) and source license
notices. Upstream signing credentials and DRM authorization are not included.
