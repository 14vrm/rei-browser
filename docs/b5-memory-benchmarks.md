# Rei Browser b5 performance report

## Decision

b5 fixes reproducible synchronized-window accumulation. It does not establish a general browsing speedup or meet the overall memory targets. There is a substantial difference between real sites and a 50-tab synthetic workload on this laptop. Keep the latter as a regression investigation. Do not use these data to claim lower RAM on every workload.

- [Full tables with ranges, process groups, timings, CPU and privacy overhead](../tools/benchmarks/memory/results/measurements.md)
- [Live sites and YouTube](../tools/benchmarks/memory/results/live/comparison.md)
- [Windows lifecycle investigation](b5-memory-leaks.md)
- [Sanitized samples](../tools/benchmarks/memory/results/data) and [reproduction instructions](../tools/benchmarks/memory/README.md)

![Memory by browser and workload](../tools/benchmarks/memory/results/comparison.svg)

## Environment

Windows 11 Home, Intel Core i5-1335U (10 cores and 12 logical processors), Iris Xe integrated graphics, 8 GB installed RAM with 8,286,953,472 usable bytes, 1920 × 1080. Python 3.15, psutil 7.2.2 and imageio-ffmpeg 0.8.2. The builds are Firefox 162.0.2, Zen 1.28b, Rei b4 at fbff8c9 and Rei b5 at 6be3008. All use the same Firefox base. The Windows b5 review archive has SHA-256 1d0027fb80da069b4bb9441b99c93d7f6ed62b9cb2a12fdee90c5b1c1573384c. The later About copy edit is outside this timed binary.

The primary short series used three independent fresh profiles per browser. A second three-run series started a profile once before measurement and matched tracking protection and disk cache settings. These two factors change together. Cold means a fresh profile, with no OS file-cache flush. Browser order was shuffled within a batch. b5 ran later, after compilation. Browser automation bypassed welcome and default-browser prompts and selected a blank startup page. The Windows desktop was in ordinary use. Power state, background load and OS trimming were uncontrolled.

The headless fixture serves one loopback origin with articles, code, images, scrolling, application state, video, large DOM trees and form controls. Tabs accumulate in stages with four-second settles. The first five include a photo and feed. All builds reported all 50 fixture tabs loaded, zero pending and one extra initial tab. A loaded tab here means a completed fixture title and no pending attribute. Working-set residency is a separate measurement. Only the diagnostics force collection.

## Headless comparison

All memory figures below are median private commit in MiB across the browser process tree. Positive reduction means less memory in b5, calculated as (baseline − optimized) / baseline × 100.

| Phase | Firefox | Zen | b4 | b5 | Reduction vs b4 |
|---|---:|---:|---:|---:|---:|
| Idle | 630.3 | 671.6 | 669.8 | 672.1 | −0.4% |
| 10 tabs | 722.1 | 830.3 | 829.7 | 828.1 | +0.2% |
| 20 tabs | 821.1 | 941.1 | 934.4 | 907.2 | +2.9% |
| 50 tabs | 1,125.8 | 1,215.3 | 1,204.9 | 1,305.3 | −8.3% |
| Sampled peak at 50 | 1,171.9 | 1,302.7 | 1,291.0 | 1,305.3 | −1.1% |
| Four seconds after closure | 678.5 | 699.3 | 710.0 | 666.2 | +6.2% |

The 10% idle, 5–10% active and 15% post-close targets were missed in this series. Idle private working set fell from 422.2 to 415.3 MiB. At 50 tabs it ranged from 155.4 to 653.6 MiB in b4 and 154.2 to 772.5 MiB in b5. A separate incomplete control reported zero RSS for every process, which exposed a zero-counter bug. That run was excluded and the sampler corrected. Commit measures reserved backing for private allocations. It is distinct from physical residency. Summing shared RSS overstates memory.

The headless startup-to-automation median increased from 2,296 to 2,699 ms. The last 30-tab batch increased from 870 to 1,109 ms and median undo to SSTabRestored rose from 41.9 to 98.3 ms. CPU over the short 50-tab settle increased from 8.9 to 54.9% of one logical core. These differences require matched follow-up. Both versions had 14 processes and similar reported graphics and image bytes at 50 tabs. Parent process commit and non-window JS were higher in b5. Warm matched commit rose by 1.8% at 50 tabs. Higher memory persisted in that comparison, with a smaller difference.

## Live desktop workload

Each build loaded Wikipedia, GitHub, MDN, Python documentation, NASA, Hacker News, Mozilla and BBC News three times in fresh visible browser sessions. Every page returned HTTP 200 and passed content, origin and scroll checks. The summed page-navigation median fell from 9.772 to 9.403 seconds. First contentful paint moved from 498 to 478 ms. Tab switching was effectively unchanged at 49.9 versus 50.0 ms and both browsers had a median scroll interval of 17 ms. CPU time during loading and scrolling rose from 29.9 to 30.4 seconds. Settled commit decreased from 1,741.5 to 1,724.7 MiB. Ten seconds after closing the sites, b5 retained 926.4 MiB versus 919.4 MiB. The ranges overlap. Network timing and page variation preclude a general speed claim.

## Engine and overhead

The local dashboard verified the same checksum on each run. The median steady calculation took 4 ms on b4 and 3 ms on b5. During activity, Baseline and Ion code buckets were about 714 and 112 KiB on b4, versus 1,954 and 357 KiB on b5. Both approached 151 and 8.5 KiB five seconds after navigation. Those buckets include chrome work. No native compilation time was measured. The evidence does not justify compiler tuning. See [research](b5-optimization-research.md).

At 50 tabs, hardware normalization increased median commit by 1.3% and enhanced mode by 1.8% relative to b5 defaults. CPU ranges overlapped. These are opt-in configurations. No fully isolated privacy-only binary or comprehensive switch-by-switch causality study was produced.

## Coverage limits

The [stress series](b5-memory-leaks.md) includes 50 undo operations and 50 windows. The separate three-window, workspace and tab-restore tests measure simultaneous state. Undo is not full session restoration. Linux and macOS compiled but did not undergo the Windows benchmark suite. Browser GUI validation used disposable profiles. No controlled Speedometer result, driver-level shared GPU accounting, real-user extension set or multi-day soak was obtained. Early baseline heap classification was unavailable before the reporter constant correction. Some Gecko paths are aggregated. Timing starts from automation and does not measure physical display presentation.

The first endurance attempt on b5 was interrupted to isolate the requested live-site test. Do not include it as a completed 30-minute result. Additional interleaved and endurance comparisons are pending.

## b5 follow-up methodology and attribution

[Repetition ranges, per-tab increments, lifecycle curves, code memory and endurance](../tools/benchmarks/memory/results/measurements.md#b5-refinement) are reported separately from the initial short series. [Document replay](../tools/benchmarks/memory/results/live/comparison.md#controlled-document-replay) preserves response bytes within the experiment. Cross-build differences below a few percent are difficult to interpret on this shared 8 GB PC. RSS, private working set, private committed bytes, allocator counters and shared GPU bytes answer different questions.

### Why the original 50-tab reading moved

The historical last-sample parent medians were about 496 MiB on b4 and 618 MiB on b5. Both had ten tab processes, whose combined medians were about 680 and 668 MiB. Images and graphics were similar. Two original b5 samples grew from roughly 503 to 626 and 508 to 618 MiB within a single settling window. A b4 sample also ended at 605 MiB. The excess was in the browser parent. More content processes and a constant extra charge per loaded tab do not fit these samples.

A slower diagnostic cadence moved the crest to around 25 tabs, roughly 33 seconds after launch. With no fixture tabs at all, a Gecko Profiler run on original b5 recorded the following parent values. Reporter buckets overlap.

| Seconds | Commit MiB | Explicit workers | Latin-1 | Array buffers |
|---|---:|---:|---:|---:|
| 30 | 405 | 3.4 | 5.5 | 23.0 |
| 34 | 528 | 86.4 | 66.7 | 23.8 |
| 37 | 463 | 9.7 | 7.1 | 24.1 |

Stacks included RemoteSettingsExperimentLoader, RemoteSecuritySettings, JSON validation and IndexedDB. A separate instrumented worker recorded canonical outputs of 1,123,159, 1,179,120 and 1,862,482 characters at approximately 30–32 seconds alongside certificate and intermediate imports. No payloads were collected. This explains a reproducible timing confounder of the right scale. It cannot retroactively assign all historical bytes to one function. A repeated five-run control changed the sign of the original b4 to b5 difference. No stable failing endpoint was available for commit bisection.

### Worker experiment

[RemoteSettings.worker.mjs](../src/services/settings/RemoteSettings-worker-mjs.patch) owns a structured clone already sorted by ID. Repeated splice shifted the tail for every replacement and tombstone. Compact the last live record per ID in a single forward pass instead. The canonical writer separately built character ropes for printable ASCII. Use native JSON string escaping only for that subset and preserve jsesc for other values. The serializer, ordering, timestamp, Unicode handling and verification checks stay in place.

The second batch cut the median delta workload from 298.9 to 146.8 ms with compaction alone. ASCII alone reduced the text case from 132.4 to 25.2 ms but slowed the delta case to 321.7 ms. Combined results were 25.2 ms text, 139.1 ms delta and 27.6 ms mixed. In the first batch the combined delta gain was smaller, 352.6 to 283.3 ms. This measures serialization work, not an equivalent whole-browser memory decrease. [Differential tests](../scripts/check-settings-worker.mjs) cover every UTF-16 unit, mixed strings, ordering, updates, and deletions. The [browser benchmark](../tools/benchmarks/memory/records.py) checks output equality on every invocation.

### Startup, graphics and process ownership

An independent headless graphics breakdown found explicit parent WebRender SWGL at 144.43 MiB on b5 and 85.43 on Firefox idle. With one selected fixture it was 236.25 and 105.43. After closing 20 it was 161.43 and 102.43. The idle difference exceeds the observed total gap because other categories offset it. These software surfaces are not an Intel VRAM reading. No compositor, transparency, image quality, acceleration or global cache change follows from this experiment.

The startup module inventory included the integration manager, calendar, Gmail, Notion, Figma, live folders, library utilities, boost manager, toolbar, progress, keyboard, workspace routing, window sync and Rei privacy. UI chrome also owns vertical tabs, split view, Glance, mods and theme nodes. The test profile bypasses onboarding. Its cost is excluded. Session reporters track window state and hidden browser counts. Module presence cannot assign unique bytes to shared code. Deferring provider registration reduced matching initial modules from 13 to 4 with all seven types available, but median first lookup went from 0.15 to 12.06 ms and median commit from 627.25 to 642.49 MiB across five starts each. This variant was rejected.

Process counts show creation and reuse without a demonstrated new threshold at 50. Process role is inferred from child command-line type. It cannot identify every preallocated or empty process. No cache was disabled or process limit changed. The browser already has Gecko pressure, image discard and runtime code-release policies. Native surface ownership and fragmentation remain open. A reliable frontend/backend split needs explicit native allocation stacks.

### Engine and compatibility limits

The previous blank-window fix has a direct tab-count regression test. Preview cleanup and tracking-list concurrency have functional tests. Existing SessionStore, TabUnloader, workspace, settings, privacy and other UI changes were delivered together. The older aggregate improvements cannot be assigned to each one. The separate worker and restore experiments avoid that inference.

The dashboard checked arithmetic, DOM updates, frame intervals and navigation with all JIT tiers. Both variants had median 3 ms steady calculations and 13 ms frames. Populated code fell from about 2.9 to 0.8 MiB after navigation. The sweep also records Baseline, Ion, nursery and GC heap reporters where available. They do not represent compilation counts, GC pause distributions, tenuring rates or isolated compiler allocations. No evidence justified C++ container, compiler, GC or process-policy changes. No Speedometer or JetStream result is implied.
