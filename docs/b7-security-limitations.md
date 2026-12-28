# b7 security limitations

**Private Windows with Tor cannot be used.** The normal menu stays gated. No request can fall back to an ordinary private window. The test library has no path to network bootstrap. A dedicated utility kind limits sharing, but provides no assurance of network confinement.

## Dependency review

The pinned Firefox archive and integrated Cargo graph resolved using Firefox's vendored Git sources. The combined lock selects arti-client 0.49.0 and Tokio 1.55.1. Gecko started with 1.52.3. tor-async-utils needs at least 1.54.1. The upgrade also affects shared Tokio users. The diagnostic overlay declares the fallback feature needed by metrics on 32-bit targets in Gecko's otherwise unreachable portable-atomic stub. The new library refuses 32-bit compilation. No atomic operation was implemented or changed.

The three cargo tree projections (x86_64-pc-windows-msvc, x86_64-unknown-linux-gnu, aarch64-apple-darwin) all selected native-tls, rusqlite 0.37.0, libsqlite3-sys 0.35.0 and rsa 0.9.10. Only Linux selected openssl-sys. No target build is certified. Native TLS, NSS interactions, platform signing, cross-linking and dependency compatibility need real builds.

A [RustSec database snapshot](https://github.com/RustSec/advisory-db/tree/9cf119a0fb78a6366f6b65fe71e6a8bdee3d52e8) package and semver comparison found these items. This is triage, not a complete security audit.

- [SQLite](https://rustsec.org/advisories/RUSTSEC-2026-0459.html) affects the original bundled test version. The isolated harness was updated to libsqlite3-sys 0.40.0. Firefox's own third_party/sqlite3 header reports 3.53.4. Require upstream resolution or verified backport evidence for the browser. Do not link a second SQLite into Gecko.
- [RSA](https://rustsec.org/advisories/RUSTSEC-2023-0071.html) is present through Arti dependencies. Require upstream remediation or an independently reviewed applicability assessment. No replacement cryptography or forced major-version override.
- [crypto-bigint](https://rustsec.org/advisories/RUSTSEC-2026-0387.html) 0.5.5 appears in the harness lock. It was absent from the three normal/build dependency projections. Recheck each feature set and release.
- The harness lock also has unmaintained notices for bincode, chrono, humantime and paste. Re-evaluate at update time. Recheck each lock and the [Arti project advisories](https://gitlab.torproject.org/tpo/core/arti/-/issues) before integration.

Mozilla's vendor policy flags unicode-segmentation and unicode-xid, pulled through derive_more procedural macros. Review host-only applicability with upstream. The added BSD notices for coarsetime, curve25519-dalek, ed25519-dalek, x25519-dalek, zstd, zstd-safe and zstd-sys need review and inclusion where applicable. No policy or license bypass was applied. Complete mach vendor rust, cargo vet, licenses, duplicate checks and clean build verification before any packaging decision.

## Unmet gates

No signed integrated component, authenticated production launch chain, confined protected browser, live fail-closed tests, independent network observations, verified profile or cross-session isolation, crash cleanup, integrated update process or independent security approval exists. The public UI must remain disabled on every platform. See [threat model](b7-tor-threat-model.md), [evidence](b7-tor-verification.md) and [original criteria](tor-window.md).
