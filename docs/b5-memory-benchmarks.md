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
