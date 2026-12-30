<!--
   - This Source Code Form is subject to the terms of the Mozilla Public
   - License, v. 2.0. If a copy of the MPL was not distributed with this
   - file, You can obtain one at http://mozilla.org/MPL/2.0/.
   -->

# Contributing to Rei Browser

Search [Rei issues](https://github.com/14vrm/rei-browser/issues) before
filing a report. Include the build label from About Rei, operating system,
steps to reproduce and expected behavior. Remove personal data from examples.
Use [private security reporting](SECURITY.md) for sensitive details.

## Source layout

Rei's browser components live under [src/rei](src/rei). Preference
definitions are in [prefs/rei](prefs/rei), and Fluent resources use the
`rei-` filename prefix. Keep existing profile keys, extension contracts
and CSS selectors stable when changing a module or asset path.
Run `node --test scripts/test-rei-*.mjs` after a change.

## Settings design

Use Rei's native settings window for new preferences. Place editable controls
in the relevant sidebar section using the same cards, rows and switches as
General and Appearance. Reuse the underlying preference bindings, respect
policy locks and include new controls in settings search. Use a nested panel
with a Back button for advanced options. Avoid embedding or opening a full
Firefox settings page.

## Local checks

Use the Node version in `.nvmrc` and run `npm ci`. Run the focused tests with
`node --test scripts/test-rei-releases.mjs scripts/test-rei-tor.mjs`.
For a Windows package, run `python scripts/verify-rei.py rei-b8-win64.zip`.

Use the [platform workflows](.github/workflows) for toolchain setup and
build commands. Edit the overlays in `src/` and the defaults in `prefs/`.
Changes to the generated engine directory disappear on reimport.

Submit changes against `main`. Include the checks you ran and screenshots
for visible changes. Keep upstream license headers intact.

## b8 candidates

Use the [release checklist](docs/b8-release-checklist.md). Browser compilation
runs on GitHub Actions. Run Node and Python tests locally first. Regenerate
development credentials outside Git and review the complete public-key diff
before building against a new trust set. Keep the prototype retired.
