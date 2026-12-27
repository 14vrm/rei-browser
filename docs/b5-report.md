# Rei b5 development report

Rei b5 is based on Zen 1.28b and Firefox 162.0.2. The comparison starts at [b4](https://github.com/14vrm/rei-browser/commit/fbff8c97f323cbd12e869b1f9248c6f62fe5c337). The principal result is a fix to cross-window blank tab accumulation. Overall RAM and responsiveness goals remain open.

## Memory refinement on main

**The historical 50-tab increase did not reproduce consistently.** Under the five-run protocol, median private commit was 1,124 MiB for Firefox, 1,225 for Zen, 1,265 for b4, 1,224 for the original b5 and 1,241 for the first patch. A separate five-run repeat using the original instrumented harness measured 1,300 on b4 and 1,277 on b5. A delayed parent allocation also occurs with zero fixture tabs. It coincides with Remote Settings activity and moved to 25 tabs under a different cadence. This is a timing-sensitive comparison, with no confirmed 50-tab threshold or unique historical cause.

The initial full diagnostic on the final resource change measured 668 MiB at idle, 834 at 10, 945 at 20, 1,155 at 50 and 1,384 at 75 before a system commit guard stopped the run. All sampled numbered documents remained loaded. These are individual endpoints, not medians. No claim of meeting the RAM targets, beating Firefox or improving video decoding is justified. The original b5 endurance median was 1,013 MiB after 30 minutes in the background and 561 MiB after five minutes of recovery. The final resource comparison requires separate measurements.

* [Measurements, charts, ranges and data](../tools/benchmarks/memory/results/measurements.md#b5-refinement) and [controlled HTML replay and historical video curves](../tools/benchmarks/memory/results/live/comparison.md#controlled-document-replay)
* [Profiler findings, startup, rejected experiments and limits](b5-memory-benchmarks.md#b5-follow-up-methodology-and-attribution), [window ownership](b5-memory-leaks.md#follow-up-on-restored-windows) and [external source review](b5-optimization-research.md#follow-up-source-review)
* [Privacy checks](b5-privacy-hardening.md#verification-on-the-b5-memory-changes)

The merge baseline is 81b7ad8505e09e18feec8bf137b0877a8dea3bd3. Local main began at 50fbf84de6a0e7a93f58eaf7114354c6dfd39c31 including the later native settings and branding changes. The original Windows package came from 6be30080d34751219cb4b4f367552d4ebb599736. The final product code here is a02dbf67b2f3fed69b3be1b945c1f8b50533a736. Local testing used isolated copies of the archived executable with rebuilt resource archives, including patched Gecko JavaScript compiled at runtime and English UI changes. It did not rebuild native binaries, locales or C++ branding locally. The checkout lacked the Gecko build tree and native Mozilla toolchain. All product versions remain b5. No release artifacts were requested.

The new window lifecycle test verifies immediate listener detachment and the worker tests verify canonical output. The final worker run measured text, delta and mixed medians of 16, 95 and 20 ms versus 89, 202 and 123 ms on the original worker. This gain is specific to the worker. Window recovery still depends on collection and process lifetimes. No tab suspension, new cache restrictions, compiler heuristics, tracking exceptions or experimental Tor activation were introduced.

## Original results and evidence

| Area | Result | Evidence |
|---|---|---|
| Windows measurements | Eight public sites loaded and scrolled successfully in 48 of 48 navigations. Median settled commit fell 1.0%. Median loading CPU time rose 1.7%. | [Live pages and YouTube](../tools/benchmarks/memory/results/live/comparison.md) |
| Synthetic workload | 20-tab commit decreased 2.9%. The initial 50-tab comparison increased 8.3%. Four seconds after closing, commit decreased 6.2%. | [Methods, comparison and limitations](b5-memory-benchmarks.md) |
| Window accumulation | No extra pending blank tabs after 15 cycles, compared with 15 in b4. Commit after 50 cycles fell 29.6% but continued to grow. | [Root cause and controls](b5-memory-leaks.md) |
| Privacy | All 19 tracker aliases isolated in both builds. First-party markers and an explicit cookie allowance survived restart. Strict DNS failed without native lookup observed in three failure cases. | [Coverage and limitations](b5-privacy-hardening.md) |
| Tor | Disabled. Controller tests passed. Live circuit and OS boundary verification are outstanding. | [Tor gates](b5-tor-verification.md) |
| Engine | Reduced several allocation paths. Left JIT, process limits, sandbox and Fission intact. | [Project research and decisions](b5-optimization-research.md) |

## Source changes

1. Window synchronization now retires consumed bookkeeping entries, settles failed swaps, checks selection after asynchronous preview decoding, closes bitmaps and revokes temporary URLs. A generated blank homepage in a newly synced window follows the placeholder path. Explicit URLs and user tabs remain intact.
2. Settings initialize less-used sections on demand, coalesce search engine refreshes and narrow label observers. Workspace changes avoid repeated layout, array copies and inactive sorting. No new automatic tab suspension policy was added.
3. Gecko session storage preallocates known entry counts. Closed-tab counts avoid reconstructing and sorting full restore lists. TabUnloader filters unrelated process IDs. Classifier updates convert bytes in bounded batches while retaining verification.
4. Advanced settings expose optional native audio and CPU fingerprinting protection alongside enhanced time normalization. Default local time, first-party persistence and existing resolver behavior are preserved. The Tor controller requires positive confinement and connection checks.
5. About shows b5 and a single “Made by 14vrm” credit. The obsolete contributor paragraph was removed from 42 locales. Source and license acknowledgements remain.
6. The macOS workflow uses an Xcode 27 runner with an SDK check. Linux can package all four additional formats. Future workflow artifact uploads require explicit opt-in and use no separate encryption. No release, tag, AUR submission or store publication was made.

## Build provenance

The [Windows](https://github.com/14vrm/rei-browser/actions/runs/52091637953), [Linux](https://github.com/14vrm/rei-browser/actions/runs/52091640838) and [macOS ARM64](https://github.com/14vrm/rei-browser/actions/runs/52091643985) builds succeeded at [6be3008](https://github.com/14vrm/rei-browser/commit/6be30080d34751219cb4b4f367552d4ebb599736). Windows benchmarks use the verified, unmodified archive. About was subsequently verified in an extracted copy with the revised UI resources. The original archive predates the credit edits. No claim is made that those original binaries contain later changes.

The [real Linux package validation](https://github.com/14vrm/rei-browser/actions/runs/52104931283) built DEB, RPM, AppImage and Flatpak without upload. [Arch CI](https://github.com/14vrm/rei-browser/actions/runs/52104827742) validated the two generated recipes and built a fixture binary package. The actual Arch source build, distribution-level runtime testing and signing remain outstanding. Read [Linux packaging](linux-packaging.md).

## Continuing b5 priorities

1. Repeat the 50-tab experiment on a dedicated PC using fully rebuilt binaries. Profile allocator ownership before changing JIT thresholds.
2. Trace residual normal and private window growth over longer repeated workloads. Separate caches and delayed process shutdown from reachable closed UI objects.
3. Test hardware privacy on diverse machines, real media calls and accessibility configurations. Add independent network evidence for DoH fallback under VPN and network changes.
4. Validate Linux installation and upgrades in clean environments and test a complete Arch source build. Keep Tor unavailable until independent containment tests pass.

## YouTube and quality checks

Two live YouTube videos were opened in fresh visible profiles with four background sites. Both builds completed at least three 30-second intervals on each video. b5 completed seven of eight attempts and b4 completed six. One b4 splashdown attempt loaded the player but produced no frames. Each build had one Apollo attempt that ended paused. The cause is unknown. Both failures and successful samples are retained.

| Completed playback intervals | b4 | b5 |
|---|---:|---:|
| Splashdown first observed playback | 7.33 s | 8.30 s |
| Splashdown median commit | 1,660.4 MiB | 1,626.2 MiB |
| Splashdown process CPU, percent of one logical core | 107.5 | 88.2 |
| Apollo first observed playback | 6.50 s | 6.14 s |
| Apollo median commit | 1,648.8 MiB | 1,622.2 MiB |
| Apollo process CPU, percent of one logical core | 75.5 | 61.2 |

No dropped frames or waiting events were recorded inside the successful measurement intervals. Startup frames were excluded. Automatic stream quality varied and the sample is small. The CPU differences do not establish a decoder speedup. [Full results, ranges and failures](../tools/benchmarks/memory/results/live/comparison.md).

All 32 Node regression tests, two imported Gecko memory checks and three classifier checks passed. The visible About footer was checked in an extracted Windows test copy. The in-tree browser-chrome suite was not run in full. The b5 source includes test, packaging, documentation and attribution commits beyond the benchmarked revision. No further compilation is scheduled.

## Change history

The following commits cover the implementation through the live test tooling. For all report-only commits as well, run `git log --oneline --reverse fbff8c9..81b7ad8^2` on the merged repository.

- [a4397ae](https://github.com/14vrm/rei-browser/commit/a4397ae2783efdc4385f1f54241cbedf4ac4daed) docs: evaluate engine lifetimes, browser memory and privacy tradeoffs
- [44bb874](https://github.com/14vrm/rei-browser/commit/44bb8748dbf068d436395dd6b01022bc383f3afb) test: collect disposable process-tree, Gecko and lifecycle baselines
- [47a8d64](https://github.com/14vrm/rei-browser/commit/47a8d6449267859fb9e1a26f584dc834f21e9bf3) fix: settle failed window swaps and release transient preview resources
- [eb0a272](https://github.com/14vrm/rei-browser/commit/eb0a272dce0d3abfe8041879be8e6258871bac4d) perf: narrow settings observers, batch translations and skip workspace sorting
- [d2026ee](https://github.com/14vrm/rei-browser/commit/d2026eeb3314b41b77af353650108b823244d47f) privacy: reject ambiguous Tor isolation checks and exercise startup failures
- [77d5328](https://github.com/14vrm/rei-browser/commit/77d5328415c6c5dd665f72ccd25a73e88eb0a25b) privacy: offer native hardware normalization and explain UTC and resolver options
- [bf2e40f](https://github.com/14vrm/rei-browser/commit/bf2e40f0c396d6513f2bb74f2932512f5c71c6f7) chore: prepare b5, check Apple SDKs and restrict review packages
- [9b9cd56](https://github.com/14vrm/rei-browser/commit/9b9cd56ff084bb31dda342cbd69e770bf7041984) ci: select the Xcode 27 ARM64 image for the Firefox 162 SDK
- [888363d](https://github.com/14vrm/rei-browser/commit/888363d0e7080fef7c479bb6f8926f33bae51d12) perf: defer settings panels and deduplicate workspace layout and engine refreshes
- [8b83cfe](https://github.com/14vrm/rei-browser/commit/8b83cfe821e1b39b6df7fd9a9d63b74ba7255364) perf: cut Gecko restore allocations and batch classifier byte conversion
- [6be3008](https://github.com/14vrm/rei-browser/commit/6be30080d34751219cb4b4f367552d4ebb599736) fix: stop blank startup tabs accumulating across synchronized windows
- [0665a47](https://github.com/14vrm/rei-browser/commit/0665a47fe2adc848a3f02de8290e97e5a72fa99d) docs: explain Gecko tradeoffs and outstanding Tor isolation gates
- [2ac64d2](https://github.com/14vrm/rei-browser/commit/2ac64d20b93b9ccbda91a2fe8681ccc6b5a35953) test: exercise DNS failures, cookie exceptions, media APIs and native fingerprinting targets
- [b09db4d](https://github.com/14vrm/rei-browser/commit/b09db4de3c929c73b78b14a5b541c2bf534e2bf6) test: isolate automation retention and measure JIT, workspace and restoration costs
- [5eb7c49](https://github.com/14vrm/rei-browser/commit/5eb7c491cc7b55f8cc7609f0976638885551348f) test: report compiler memory and use the Gecko reporter heap constant
- [ebe30b7](https://github.com/14vrm/rei-browser/commit/ebe30b706595f47ea7a173d14bd870bd5f7bd2c9) fix: preserve zero sample counters and flag unavailable resident memory
- [bf377f5](https://github.com/14vrm/rei-browser/commit/bf377f5b55e576bb4e5661d7c0828409c75e4b53) build: stage Rei Linux formats and generate separate Arch recipes for review
- [9442918](https://github.com/14vrm/rei-browser/commit/944291882dbccf8f1e20b8a976c4bcd527c236cf) ci: run fixture packaging checks for changes on the b5 branch
- [6044e2e](https://github.com/14vrm/rei-browser/commit/6044e2e0ef5c18e56397db64b9ddd749bb253fad) docs: describe Linux validation and reviewed AUR submission steps
- [c6023bc](https://github.com/14vrm/rei-browser/commit/c6023bc2d8a1382d65836e421ac0a903a6a08844) ci: remove test build encryption and make public artifact uploads explicit
- [47783fe](https://github.com/14vrm/rei-browser/commit/47783fe29886abdf63905739e5a440076d4bbe52) branding: credit 14vrm in About Rei and link the Rei repository
- [e0a85fe](https://github.com/14vrm/rei-browser/commit/e0a85fed36754d4c2ae1729e397473b6172f9df8) branding: remove the duplicate About attribution from all 42 locales
- [28a866d](https://github.com/14vrm/rei-browser/commit/28a866dca6a25f980e2ac009d4198d24fd11bea9) docs: report measured retention, privacy controls and short-run comparisons
- [7ef9cac](https://github.com/14vrm/rei-browser/commit/7ef9cac5c125f47269ee800f2b2965e8b0e4d016) test: compare visible multi-site browsing and real video playback in separate profiles
