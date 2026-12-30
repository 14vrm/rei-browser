# Security maintenance for b8

14vrm owns triage, integration, signing review and post-install checks. Use [private reporting](../SECURITY.md) for unresolved findings. Keep sensitive reproductions and signing logs out of public Actions.

```mermaid
flowchart LR
  Stable[Product Details stable] --> Watch[Read-only six-hour watch]
  Advisory[Mozilla advisories] --> Watch
  Watch --> Report[Version, date, severity and CVE titles]
  Report --> Candidate[Runner-only proposed source lock]
  Candidate --> Verify[SHA-512 check, import, tests, Gecko configure]
  Verify --> Review[Maintainer examines patch failures and exposure]
  Review --> Builds[Explicit native platform builds]
  Builds --> Gate[Profile and privacy verification before distribution]
```

Internal targets start at discovery. Review exploited issues immediately and aim to integrate within 24 hours. Target 24 hours for critical issues, 48 hours for high severity, seven days for moderate and the next maintenance cycle for low severity. These are planning targets.

The scheduled job reads Mozilla Stable and the Firefox vulnerability index, then retrieves relevant advisory pages. An upstream fixed version above the pin requires review. A version at or below the pin is not proof of safety. Check affected code paths, build flags, backports and downstream patches. If the index changes format, inspect the watch failure manually. The workflow cannot push, create branches or request merges. It has no update token.

To reproduce without changing main, first export a committed snapshot outside the working tree. In that disposable copy, run the following.

```sh
python3 scripts/firefox_source.py check
python3 scripts/firefox_source.py update
python3 scripts/firefox_source.py check
python3 -m unittest discover -s scripts -p 'test_*.py'
node --test scripts/test-rei-*.mjs
```

The update command edits the snapshot if Stable is newer. Review firefox-advisories.json, the proposed checksum from Mozilla SHA512SUMS and the version diff. Confirm the archive independently against Mozilla's signed checksums. The automated lock currently uses HTTPS and a pinned digest. A new pin still requires human verification. Use the compile-readiness workflow for source download, patch rejects, configuration and build backend checks. Inspect failures against the new upstream revision. Keep trust, sandbox, privacy, branding and package checks intact. Repeat all platform builds, verify updated binaries and run the upgrade matrix. Only report fixed exposure after confirming that the tested code is in the distributed build.

## Dependencies and protected browsing

Review weekly Dependabot results for npm, Python, Actions and both Rust workspaces. Check the lockfile diff, lifecycle scripts, package licenses and notices. Re-run the existing npm audit, locked Cargo checks and regression tests. Review new Python wheel versions and hashes, pinned third-party Actions, the Surfer lock, Rust toolchain, SDK downloads and packaging inputs separately. The candidate input SBOM omits much of the Firefox vendor tree and system packages.

Arti remains an offline experimental component. The standalone crate pins arti-client and tor-rtcompat 0.49.0 and Tokio 1.55.1. Cargo.lock records registry checksums. [Arti integration checks](b7-tor-verification.md) and the independent network-confinement, crash, profile separation and leak gates remain mandatory for every platform. No Tor window is enabled. Monitor RustSec, GitHub and upstream Arti advisories. The dependency graph includes rsa 0.9.10 through tor-llcrypto, tor-key-forge and ssh-key-fork-arti. [GHSA-c38w-74pg-36hr](https://github.com/advisories/GHSA-c38w-74pg-36hr) lists 0.10.0 as patched. Keep the alert open until compatible parents, regenerated locks and native tests establish remediation.

For an emergency, isolate the change, verify a complete signed replacement, suspend affected distribution if necessary and use a separately verified installer if update trust is compromised. Publish user guidance only after coordinated disclosure. Recheck the deployed bytes, restart, profile retention, channel and version on a disposable machine after release.
