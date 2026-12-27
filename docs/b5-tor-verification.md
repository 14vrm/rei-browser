# Rei b5 Tor verification

**Disabled.** The build gate in [ReiTorWindow.mjs](../src/rei/common/modules/ReiTorWindow.mjs) is false. No preference enables a Tor session. Ordinary private browsing stays independent. The disabled menu item provides no Tor routing.

The [controller tests](../scripts/test-rei-tor.mjs) run with Node and a simulated supervisor. Run them with `node --test scripts/test-rei-tor.mjs`. They check the build gate, port validation, private profile policy and 12 lifecycle cases. b5 requires an affirmative synchronous isolation and connection result, validates a profile path and rechecks confinement and circuit availability before launch. Unconfirmed checks, wrong listener addresses, cancellation, profile write failure and loss of the boundary or circuit before launch must stop the attempt. Simulated exit and crash exercise the process-stop, profile-removal and supervisor-disposal sequence.

## Release gates still open

| Boundary | Evidence needed before enabling |
|---|---|
| Process and profile | Verified daemon, authenticated supervisor, separate process and disposable profile with no ordinary or private cookies, credentials, session recovery or extensions |
| Traffic | OS containment before startup through final teardown. Capture direct IPv4, IPv6, DNS, DoH, WebRTC, QUIC, LAN, loopback and background service attempts |
| Failure | Interrupt the live circuit, kill the daemon, crash the browser and restart the machine. Verify denial of direct connections and cleanup of residual state |
| User interaction | Exercise downloads, external handlers, redirects and permission prompts. Review site isolation and fingerprinting independently |

These production components are absent. No live circuit, anonymity assessment, real daemon-failure test or packet-level isolation result is claimed. Follow the [release criteria](tor-window.md) before any change to availability.
