# b8 upstream implementation notes

The engine reference is the Firefox 162.0.2 source archive selected by [the SHA-512 lock](../build/firefox-source.json). No upstream browser code was copied from the comparisons below. License labels are project-level identifiers where available. Individual file notices and third-party terms still apply.

| Source examined | Finding and decision |
| --- | --- |
| Firefox 162.0.2, MPL-2.0, toolkit/mozapps/update/{UpdateService,AppUpdater}.sys.mjs, nsUpdateService.manifest, updater/moz.build and modules/libmar | Reuse Gecko for update ownership, scheduling, downloads, staging, recovery and restart. The manifest registers 21,600 seconds. The pinned downloader checks size. Add async SHA-512 before staging and retain independent native certificate checks. |
| [Zen Windows workflow](https://github.com/zen-browser/desktop/blob/7b33ee9f281524f408ed9c57a6f502b4f33955a4/.github/workflows/windows-release-build.yml), MPL-2.0 | Surfer produces architecture-specific MAR outputs. Rei uses its own channel and pins the trust anchors explicitly. |
| [Floorp artifact verifier](https://github.com/Floorp-Projects/Floorp/blob/575bd5deb7c02e4f9a518766e8069d55831e82e9/.github/workflows/verify-release-artifact.yml), MPL-2.0 | Preserve the link between a reviewed build and its artifact digest. Recompute hashes on a separate runner. |
| [Waterfox signing workflow](https://github.com/BrowserWorks/Waterfox/blob/8e8a8db58a0c24f9da32b15b9927dba048a80dfe/.github/workflows/sign.yml) | Distinct signing steps cover Windows, complete MAR repackaging and Apple notarization. Finish platform signing before generating any final MAR. |
| [Brave updater flags](https://github.com/brave/brave-core/blob/84048c83b5899d49818cd9e17ceafb53607bfba4/browser/updater/features.cc), MPL-2.0 | A fallback interval allows recovery during protocol migration. Keep the existing user-initiated verified installer path for legacy Rei. Do not fall back to unsigned content. |
| [TUF specification](https://github.com/theupdateframework/specification/blob/e2bc7d83d0740aaae8dd7133dd4f237ce3d86b16/tuf-spec.md) | Separate signing roles, expire targets and reject older build IDs. This experiment lacks threshold root rotation, persistent snapshot counters and full freeze protection. It is not a TUF client. |
| [Cosign verification](https://github.com/sigstore/cosign/blob/ce4ad9d2a0f54d1b584f66293c445885068b6318/cmd/cosign/cli/verify/verify.go), Apache-2.0 | Check issuer and workflow identity as well as artifact bytes. Use GitHub provenance for CI accountability. The browser still requires its own authenticated update chain. |

The [LibreWolf source repository](https://codeberg.org/librewolf/source) returned HTTP 504 during Git access. No source-level conclusions were drawn from it. Package-manager ownership in Rei follows its own Linux packaging policy.

## Delivery option under review

GitHub Releases could host immutable, versioned assets and Pages could serve small signed target descriptors. GitHub Actions artifacts expire. They are test inputs only. Keep discovery URLs independent of the artifact host, preflight redirect behavior, reject cross-product metadata and monitor expiry. A new production trust root, public URL, operational key rotation and a signed update to deliver those settings are outside the local fixture. Short-lived metadata needs regular renewal even without new binaries. Avoid putting the archive signer online to do that work.
