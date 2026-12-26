# Privacy regression checks

Use a disposable browser profile. The scripts create and discard one automatically.
Run from the repository root with Python 3.11+, Git and OpenSSL. Substitute the
path to a packaged Rei executable for REI.

```sh
git clone https://github.com/privacytests/privacytests.git ../privacytests
curl -fsSL https://cdn.jsdelivr.net/npm/idb-keyval@3/dist/idb-keyval.mjs -o ../privacytests/idb.mjs
python scripts/test-privacytests.py ../privacytests REI
python scripts/test-rei-privacy.py REI
python scripts/test-rei-probes.py ../privacytests REI
python scripts/test-rei-dns.py REI --regions
```

The probes use PrivacyTests revision `63508f7869d5e7da902e356a8b664405a900eab8`.
The device script runs on three first-party origins. Different values indicate
variation across observations. Stable readings on one machine require comparison
with additional hardware. No raw device readings are written to the report.

The cookie fixtures use 19 reserved .test aliases derived from the upstream list.
They avoid real ad requests and use a temporary TLS certificate scoped to the
disposable profile and test port. Each fixture must first set and return the
cookie under one site. A missing control or unreadable cross-site response is
inconclusive. These checks measure cookie isolation separately from tracker
blocking and site exceptions.

DNS checks contact random PrivacyTests subdomains. A native control must work.
Then resolver logs must show successful encrypted resolution without native
lookup of that hostname. The region setting simulates Firefox rollout regions,
not physical locations. The Linux workflow tests four additional OS resolver
configurations in separate mount namespaces. Browser logs indicate resolver
selection, not all network traffic. Default encrypted resolution can fall back
to the OS, including on networks that block the encrypted resolver.

The Linux job uploads the package before these diagnostics. Check the test step
before distributing an artifact. Local results are not official PrivacyTests scores.
