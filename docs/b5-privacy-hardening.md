# b5 privacy verification

Rei keeps Strict tracking protection, the shield's site exceptions, encrypted DNS preference and normal first-party persistence. No blanket script blocking, audio injection, shutdown wipe or new per-site fingerprint database was added. The b5 hardware control exposes existing Gecko targets. The optional enhanced control uses native resistFingerprinting. b4 received equivalent preference overrides in the comparison, so these results describe engine behavior and control availability.

## Windows checks

| Controlled check | b4 | b5 |
|---|---|---|
| Tracker-cookie fixtures with a positive same-site control | 19/19 isolated | 19/19 isolated |
| Device probes across three test origins | 12 returned, canvas differed | 12 returned, canvas differed |
| Hardware override, main frame, iframe and worker | Four logical cores | Four logical cores |
| Enhanced mode, January and July offsets | Zero in both | Zero in both |
| Main language matches leading Accept-Language, same context values in worker and frame | Yes | Yes |
| First-party login and same-site embedded state after restart | Preserved | Preserved |
| Existing markers visible from unrelated site or private session | No | No |
| Explicit first-party cookie allow permission after restart | Preserved | Preserved |
| Tracking parameters removed | 23/23 | 23/23 |
| Native DNS control visible in logs | Yes | Yes |
| Strict resolver closure, timeout and invalid certificate | 3/3 failed without observed native lookup | 3/3 failed without observed native lookup |

The [sanitized probe results](../tools/benchmarks/memory/results/privacy.json) use [PrivacyTests revision 63508f7](https://github.com/privacytests/privacytests/tree/63508f7869d5e7da902e356a8b664405a900eab8) device code and tracker paths on disposable TLS aliases. No live trackers or cross-device linkage test were involved. The separate storage probes returned isolation or unavailability for JS and HTTP cookies, localStorage, IndexedDB, CookieStore and fetch/XHR caches. CacheStorage and directory access returned errors. Do not count those errors as proof of isolation or infer a full PrivacyTests score.

The controlled authorization redirect uses a test state parameter and a dummy code. It tests a cookie-based login through two origins, not a provider's token exchange, SSO, passwords, passkeys or production shopping sites. A first party can still associate a signed-in account with its server records.

## Hardware and time

Firefox 162 [clamps hardware concurrency](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/dom/workers/RuntimeService.cpp) to four under the hardcoded target on Windows and eight on macOS. The [time zone used by Gecko](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/toolkit/components/resistfingerprinting/nsRFPService.cpp) is Atlantic/Reykjavik. The check verifies this identifier and both offsets. Default local time remains available. The worker and blank frame inherit the test origin. The header check compares the leading language, without auditing all locale and accessibility combinations.

Audio readback remained stable across sites on this host in all modes. This does not establish whether it differs between machines. [Media checks](../tools/benchmarks/memory/results/media.json) exercised an offline compressor and analyser, channel readback, muted video advancement, WebGL clear, canvas frames, storage estimate, device enumeration, screen-share API availability and creating a WebRTC offer without ICE servers. All returned true in the three modes for both builds. No actual microphone, screen, audio output, remote call, professional editor or game was tested. Assess audible quality, font and screen entropy, WebGL capabilities, cross-device uniqueness, accessibility preferences, enterprise policy combinations and third-party worker contexts separately.

## DNS

In All Settings → Privacy and security → DNS over HTTPS, the engine's Default choice is regional. Rei ships with mode 2, the Custom preference for encrypted resolution with native fallback. The Custom warning option selects strict mode 3. Strict failures show a retry and a settings action. The explicit site-exceptions dialog bypasses encrypted resolution for entries and subdomains. Keep exceptions narrow.

The test uses a fresh random public host per process and reads resolver completion events after validating a native control. b4 used the default route and b5 also completed encrypted resolution for simulated BR, CN, DE, IN, NG, RU and US region preferences. These are preference simulations on one network. [Linux CI](https://github.com/14vrm/rei-browser/actions/runs/52104931283) also passed the isolated provider checks for Cloudflare, Google, Quad9 and Comodo in separate mount namespaces.

Strict failure tests used an IP-literal loopback endpoint with disposable certificate material. They verified contact and encrypted lookup failure for the requested name. No native resolution of that name appeared in the sampled window. No host resolver settings changed. The result excludes resolver-host bootstrap, local names, captive portal handling, explicit exclusions and any traffic outside the test window. A named resolver can require bootstrap resolution. Logs do not prove absence of every DNS packet. VPN, proxy, IPv6-only, network transitions, offline recovery and independent packet capture remain open. See [Gecko resolver design](https://firefox-source-docs.mozilla.org/networking/dns/dns-over-https-trr.html).

## Reproduction

Use the pinned PrivacyTests checkout, a disposable Windows host and the prerequisites in the [benchmark README](../tools/benchmarks/memory/README.md). Run from repository root.

```sh
python scripts/test-privacytests.py CHECKOUT EXE
python scripts/test-rei-privacy.py EXE
python scripts/test-rei-probes.py CHECKOUT EXE
python scripts/test-rei-probes.py CHECKOUT EXE --hardware
python scripts/test-rei-probes.py CHECKOUT EXE --enhanced
python scripts/test-rei-strict-dns.py EXE
python scripts/test-rei-dns.py EXE --regions
python tools/benchmarks/memory/sessions.py EXE
python tools/benchmarks/memory/media.py EXE
```

See [Tor validation](b5-tor-verification.md) and [measured overhead](../tools/benchmarks/memory/results/measurements.md). Tor remains disabled.

## Verification on the b5 memory changes

Tested in separate temporary Windows profiles with resource changes from a02dbf67b2f3fed69b3be1b945c1f8b50533a736 on the archived b5 executable. The first PrivacyTests invocation used an incomplete directory and failed before the assertions. The complete rerun used the pinned PrivacyTests checkout and checked dependency.

| Test | Result |
|---|---|
| sessions.py and test-rei-privacy.py | Passed persistence, exception and unrelated-site assertions |
| test-privacytests.py | 23 of 23 test parameters removed. No third-party marker reuse observed. CacheStorage and directory access reported errors, so those two APIs were unavailable in that context |
| test-rei-probes.py | 19 of 19 tracker aliases isolated in each of default, hardware and enhanced. Worker, iframe and header checks passed |
| Context controls | Standardized CPU in hardware and enhanced profiles only. UTC in enhanced only. The AudioContext value was stable here. One PC cannot prove cross-device uniformity |
| test-rei-strict-dns.py | Reset, timeout and certificate failure produced no native lookup |
| test-rei-dns.py --regions | Native positive control followed by encrypted resolver selection for BR, CN, DE, IN, NG, RU and US configuration inputs |

These are the repository probes, not a complete public PrivacyTests score. The regional inputs do not indicate seven physical locations. Experimental Tor remains disabled. The changes do not change signature verification, blocklists, the private profile boundary, the sandbox, site isolation or fingerprinting preferences.

The final resource overlay passed all eight local media smoke assertions in each of default, hardware and enhanced modes. They cover offline mixing, local video, RTC offer generation, media devices API availability, screen sharing API availability, quota, WebGL and canvas frames. The suite does not request device access or verify an actual call.
