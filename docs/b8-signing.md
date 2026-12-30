# Signing b8 candidates

| Role | Identity and boundary | Acceptance |
| --- | --- | --- |
| Legacy installer metadata | Existing non-exportable Windows RSA key, pinned ReiReleaseKey | RSA-PSS verification and SHA-256 of the installer |
| Lab target metadata | Separate RSA-3072 key protected by Windows DPAPI for the current account | SHA-256 RSA-PSS verification against metadata.spki and signed constraints |
| Complete MAR | Offline password-protected NSS database and dedicated development X.509 certificates | Windows signmar and the native updater |
| Authenticode | Disposable in-memory certificate or a separately authorized Windows certificate | Exercise untrusted development copies, require valid chain and timestamp for distribution |
| Developer ID | Reviewed Apple identity and notarization keychain profile | Nested signatures, notarization ticket, stapling and Gatekeeper |
| Linux packages | Offline OpenPGP signer for reviewed file hashes | Pin the signer fingerprint and verify every hash. Repository signatures are separate. |
| Build provenance | Dedicated Actions job with short-lived identity permissions | Verify repository and workflow identity before accepting a specific digest |

## Key handling

Keep development identities out of public packages. Never use the TLS test CA as an archive or metadata signer. The test root lives only in a disposable profile. A copied DPAPI blob is not a recovery plan. Use a separate offline recovery signer for production and verify restoration of encrypted backups for exportable lab keys. Protect key stores with separate access controls, audit signing events and monitor certificate validity at 90, 30 and 7 days. Never export the existing Windows release key.

Rotate by independently verifying the new public fingerprint and shipping overlap first. Test acceptance of both keys and rejection of an unrelated key on disposable installations. Confirm uptake before retiring the older identity. The lab metadata verifier currently pins one key. Add an explicitly reviewed overlap mechanism before rotating it. For compromise or loss, suspend downloads and signing, investigate affected artifacts and revoke affected platform credentials. If the remaining trusted channel cannot deliver a verified replacement, distribute a separately authenticated fresh installer. Do not silently trust a replacement downloaded from the compromised path.

## Offline procedures

Run only against copies on a controlled machine. The lab signer reads a test NSS password from DPAPI and passes it through standard input. Signing is never part of the untrusted workflow.

```powershell
./scripts/sign-rei-windows.ps1 -Development -Files @('.\stage\rei.exe','.\stage\updater.exe')
./tools/native-mar/sign-lab.ps1 -Lab $lab
./tools/native-mar/sign-metadata.ps1 -Mar "$lab/signed.mar" -Build $targetId
```

The development Authenticode command signs unsigned PE copies under a one-hour disposable identity. Windows must still distrust that certificate. For an approved production identity pass Files, Thumbprint, SignTool and an HTTPS Timestamp URI. Review the signer before proceeding. Sign each required first-party payload, verify existing vendor signatures, package, sign the installer, regenerate the complete MAR from final bytes and sign metadata last. Do not automatically resign third-party binaries. [SignTool documentation](https://learn.microsoft.com/windows/win32/seccrypto/signtool).

For macOS, run scripts/sign-rei-macos.sh with a staged app, a reviewed tab-separated path and entitlements plan, a Developer ID Application identity and a Keychain notary profile. List inner components first, use a dash for no entitlements and end with a dot for the app. Never invent sandbox or JIT entitlements. After successful validation, produce and separately assess the final DMG. No Apple signing or notarization was performed here. [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution).

On Linux run scripts/sign-rei-linux.sh with an offline signing fingerprint followed by explicit package basenames in a clean directory. Verify the checksum signature against the trusted fingerprint, then run sha256sum --check --strict SHA256SUMS. This does not provide APT InRelease signatures, RPM repository or package signatures, Flatpak OSTree signatures or AUR publication. Retain native package ownership and disabled application updates.

## Costs and eligibility

The isolated fixture requires no paid hosting or signing subscription. Standard hosted runners on public repositories can be free subject to [GitHub billing rules](https://docs.github.com/en/billing/concepts/product-billing/github-actions). Check larger runner and storage charges. Static metadata must fit [Pages limits](https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits). Apple lists [USD 99 per membership year](https://developer.apple.com/programs/enroll/) with local variations. [Microsoft Artifact Signing](https://learn.microsoft.com/en-gb/azure/artifact-signing/quickstart) limits individual public-trust applicants by region. Compare CA-issued individual certificates with hardware-backed key custody where available. No approval, eligibility or Windows price is assumed.
