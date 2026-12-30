# Windows releases

Actions builds the installer without access to signing credentials. Review the
tag, commit and workflow run, compare artifact digests and test the installer
before signing. Use a trusted checkout on the signing workstation with
PowerShell 7.2+, Node 22 and GitHub CLI. For example, with the b4 tag already
pushed and the reviewed installer in a local release directory, run

```powershell
./scripts/sign-rei-release.ps1 -Version b4 -Installer ./release/rei-b4-setup.exe
./scripts/draft-rei-release.ps1 -Version b4 -Directory ./release
```

The draft command checks the manifest signature, product, version, size and
installer SHA-256 before uploading. Inspect the draft before publishing.
Keep the two filenames unchanged. About checks public releases on request
and saves a verified installer for manual installation. This signs release
metadata only. Windows Authenticode and Firefox MAR updates are separate.

The private RSA key is non-exportable in the signing user's Windows key
store. Protect that account and machine. Losing the key requires a separately
trusted installer containing a replacement public key. Plan rotation before
retiring the workstation. For hosted signing, provision a new managed key,
limit signing access to an approved release environment and ship the new
public key in a build signed with the current key before switching signers.

Run `python scripts/test-rei-privacy.py PATH_TO_REI_EXE` on Windows with
the unpacked browser. It uses a disposable profile and loopback sites to
verify third-party cookie and localStorage isolation and first-party retention.
Also check login, payment redirects, camera calls and per-site exceptions
before release. This smoke test covers only part of PrivacyTests.org.

## b8 development channel

The above installer metadata remains compatible with the existing public key.
The [native update path](b8-update-architecture.md) uses separate lab identities
for signed target metadata and complete MAR archives. Follow the
[signing guide](b8-signing.md) and [acceptance checks](b8-update-verification.md).
Do not run the draft or tag commands for these candidates.
