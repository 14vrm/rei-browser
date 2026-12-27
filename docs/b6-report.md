# Rei Browser b6 validation report

Rei b6 introduces automatic native tab unloading and gradual workspace hibernation. The selected page remains live. A dashed outline indicates a pending tab that will reload when selected. There is no simulated sleep state. See [architecture and protection rules](b6-memory-management.md), [implementation sources](b6-optimization-research.md) and [protocol and limitations](b6-memory-benchmarks.md).

## Main result

On Windows 11 with an i5-1335U, Iris Xe and 8 GB installed, the real-time minimized run started at 1,069 MiB of private commit. After 30 minutes it had settled to **859 MiB with all ten fixtures still loaded**. At 37 minutes the first two were pending. By 40½ minutes nine were pending. At one hour the browser used **752 MiB**, with one selected fixture live and the scheduler timer stopped. No tab was repeatedly restored during this interval. The 107 MiB drop after the half-hour mark includes normal settling. A second one-hour disabled control would be needed to attribute it all to Memory Saver.

[All comparisons and charts](../tools/benchmarks/memory/results/b6/README.md) include Firefox 162.0.2, Zen 1.28b, Rei b5 and b6. Local b6 runs used updated resources over an optimized b5 host. Baseline source was [7a01fe6](https://github.com/14vrm/rei-browser/commit/7a01fe6a788ce650072516d4c0b718171d013295). The [renamed source](https://github.com/14vrm/rei-browser/commit/620a05cad4d0da88cfec9b440fc49341bea61115) received a separate resource and package check.

| Test | Observation |
| --- | --- |
| All 50 tabs loaded | Five-run median 1,237 MiB for b5, 1,244 MiB for b6 off, 1,243 MiB Balanced. Firefox used 1,121 MiB and Zen 1,239 MiB. No reduction demonstrated under equal load. |
| Fully expired 50-tab workload | Five-run median 1,380 MiB with saving off and 50 loaded. With one loaded, Conservative used 922 MiB, Balanced 922 MiB and Aggressive 920 MiB. The clock was advanced to a shared endpoint. |
| Five workspaces of ten tabs | 1,391 to 816 MiB median, down 41.4% with accelerated expiry. Four workspaces fully hibernated on all five trials. Activating a fixture left 48 pending. There was no mass restore. |
| Stress | 500 unload/restore cycles, 200 workspace cycles, 100 split protection cycles, 100 normal windows and 100 settings windows completed. Median selection to ready title was 215 ms for a tab and 299 ms for a workspace. |
| CPU | The quieter matched run showed 3.00% of one core for b5 and 3.14% for Balanced at idle. No demonstrated idle CPU win. |
| Pressure | A bounded 128 MiB external allocation completed. No critical-pressure or near-OOM experiment. Pressure thresholds and cooldown are covered deterministically. |

## Correctness and remaining risks

- The first live checks exposed a window identity mismatch, a separate module instance in Settings and a context menu initialized before its tab was available. All three were corrected and retested. A blocked page cannot monopolize repeated candidate checks. Active swap markers and revision checks prevent stale actions after activation.
- The source rename changed 2,846 tracked paths with no collisions. The source root, preferences, chrome resources, modules, localization filenames, native sources, build manifests and tooling now use Rei filenames. Existing profile paths, saved preference keys, selectors, actor/export identities, upstream acknowledgements and Zen Mods remain compatible. The upstream research links intentionally point to upstream paths.
- All 44 Node checks passed, along with eight pinned-source checks and three Python benchmark checks. Live tests verified form edits, selected and explicitly protected tabs, site exceptions, restore grace, a container ID, active playback, preference restart/reset and private-only exclusion. Abrupt termination of a disposable browser recovered the selected document and both pending fixtures. Actor and policy tests cover additional vetoes. Real hardware camera, call, printing, in-flight upload and every multi-window race have not been exercised end to end.
- Session, first-party login, cache isolation, browser privacy probes, hardware, enhanced timezone, strict DNS and regional DNS scripts ran on disposable profiles. Strict DNS rejected reset, timeout and certificate failures without a native lookup. Hardware probes on one machine cannot establish cross-device anonymity. No logging of private URLs or telemetry was added.
- No new leak was confirmed or fixed. After 100 normal windows private commit was 1,394 MiB, after 100 settings windows 901 MiB. Sampled observer counts returned to baseline. In a second 500-cycle diagnostic run, browser commit rose from 855 to 1,197 MiB and settled to 1,105 MiB after 90 seconds. Three browser contexts remained, with zero ghost windows, and the parent allocated heap fell below its initial value. The remaining commitment needs attribution. These checks cannot rule out leaks.
- Next priorities are native linked-build comparisons, longer disabled controls, additional pressure transitions, and profiling the retained commit and p99 restore delays. Avoid relaxing vetoes to meet savings targets.

## Running browser

| Control | Capture |
| --- | --- |
| Performance | [Balanced](b6-images/balanced.png) · [Conservative](b6-images/conservative.png) · [Aggressive](b6-images/aggressive.png) · [Custom](b6-images/custom.png) |
| Protection and diagnostics | [Site exceptions](b6-images/exceptions.png) · [Resource overview and hibernated workspace](b6-images/overview.png) |
| Fuji interface | [Unloaded tabs in Light](b6-images/tabs.png) · [Tab menu in Dark](b6-images/tab-popup-278.png) · [Workspace menu](b6-images/workspace-menu-278.png) |
| Version | [About Rei b6](b6-images/about.png) |

The screenshots are from isolated profiles. The native Settings window retained its dark palette when the browser switched to Light. The Light capture shows the browser sidebar. The hour-long fixture test and browser screenshots do not establish graphics or battery performance.

## Build provenance

The development history starts immediately after the b5 baseline. To list the committed changes locally, run `git log --reverse --oneline 7a01fe6a788ce650072516d4c0b718171d013295..main`. No release or tag is part of this work.
