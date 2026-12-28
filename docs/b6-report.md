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
- All 45 Node checks passed, along with eight pinned-source checks and three Python benchmark checks. Live tests verified form edits, selected and explicitly protected tabs, site exceptions, restore grace, a container ID, active playback, preference restart/reset and private-only exclusion. Abrupt termination of a disposable browser recovered the selected document and both pending fixtures. Actor and policy tests cover additional vetoes. Real hardware camera, call, printing, in-flight upload and every multi-window race have not been exercised end to end.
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

### Verified builds

All three workflows compiled and packaged b6 from [862d41d](https://github.com/14vrm/rei-browser/commit/862d41d5e43e5e8d98564e687841c61146bbd048). Each passed the release, privacy and security checks. Public test uploads were disabled. No tag or release was created. These runs do not constitute desktop runtime tests on Linux or macOS.

| Platform | Result |
| --- | --- |
| Windows x64 | [Passed](https://github.com/14vrm/rei-browser/actions/runs/52190731166), including packaged resource verification |
| Linux x64 | [Passed](https://github.com/14vrm/rei-browser/actions/runs/52190727545), including packaged privacy checks. Optional alternate formats were skipped. |
| macOS ARM64 | [Passed on attempt two](https://github.com/14vrm/rei-browser/actions/runs/52190734907). GitHub could not assign a runner on the first attempt. |

The initial builds at d9c89a9 stopped because the renamed library files sorted before their sections directory. The fix reordered the Gecko source list and added a regression check. All eight local privacy and session scripts also passed again after the rename.

### Commits through the verified build

- [2e75155](https://github.com/14vrm/rei-browser/commit/2e75155dc3e25fe531a85682512c84fca656e5d1) pin b5 memory baseline and comparison protocol
- [e47ff40](https://github.com/14vrm/rei-browser/commit/e47ff40eeb55ee38b58c723ad9a85519e199ff95) add adaptive pressure, inactivity and tab importance policy
- [3d76552](https://github.com/14vrm/rei-browser/commit/3d7655277a01e528521720be1a6b8e86700778f3) check document edits, print and active media in Gecko window actors
- [8e6df49](https://github.com/14vrm/rei-browser/commit/8e6df49d8e843beb2a7e93f3137df7e7b1cc19d8) coordinate native memory watcher and safe automatic tab reclamation
- [f11a7f7](https://github.com/14vrm/rei-browser/commit/f11a7f7ddf1ee1fce7d7be6ccfeceda20838c1eb) hibernate inactive workspaces through guarded native discards
- [3a0f86d](https://github.com/14vrm/rei-browser/commit/3a0f86d0161d7447d4fd66e37d703eb1fbe17e60) add native Performance controls, resource diagnostics and site exceptions
- [6a08cd3](https://github.com/14vrm/rei-browser/commit/6a08cd3cdf70b68569246c5c447ebe8e13f1d010) update Rei Browser and build metadata to b6
- [186f47a](https://github.com/14vrm/rei-browser/commit/186f47a937e4edbbb7727022d47759a77b8f4ed0) share the browser scheduler with settings and revalidate swaps and activity
- [fdd1aa5](https://github.com/14vrm/rei-browser/commit/fdd1aa55b08cff3f197bba54a8fdbe5b82ce652c) populate protection commands after Gecko resolves the context tab
- [52284a2](https://github.com/14vrm/rei-browser/commit/52284a242bc99ee8445cb5bc17cb563a4742dc49) exercise adaptive modes, real idle, restoration, protections and workspace cycles
- [76cf2f3](https://github.com/14vrm/rei-browser/commit/76cf2f3a91267ef1834f168461d51fde78642f6f) explain b6 architecture, source reviews and verified native controls
- [40ed326](https://github.com/14vrm/rei-browser/commit/40ed3265e9ed962c09d095f2264f0269639cff63) measure matched residency and verify recovery of pending tabs after exit
- [e33f9fc](https://github.com/14vrm/rei-browser/commit/e33f9fc88fa0d8cbe9361b49e01ff8298a79e82b) verify active playback and include b5 in interleaved mode controls
- [620a05c](https://github.com/14vrm/rei-browser/commit/620a05cad4d0da88cfec9b440fc49341bea61115) rename source, assets, preferences and localization files to Rei
- [4b18a19](https://github.com/14vrm/rei-browser/commit/4b18a194cc7070617f95e7fd896165015257a9ad) direct security reports and contributor guidance to Rei
- [451c61d](https://github.com/14vrm/rei-browser/commit/451c61d48e06c8e50604604669a8aaf88e870fe7) verify renamed sources, JAR inputs and packaged b6 resources
- [d9c89a9](https://github.com/14vrm/rei-browser/commit/d9c89a96be789590599f0803cd6d7b12941d4af6) publish b6 methodology, measured results, charts and limits
- [862d41d](https://github.com/14vrm/rei-browser/commit/862d41d5e43e5e8d98564e687841c61146bbd048) sort renamed Library sources for Gecko build configuration

## Maintaining the b6 build

### Compiler profiles

Choose **development** (default) or **release** in the Windows, Linux or macOS build workflow. Both retain b6 branding, standard compiler optimization and the same privacy settings. Hosted builds start with a clean checkout, so both use sccache across runs and skip Cargo's local incremental graph. Each job records the revision, profile, LTO choice, build time and compiler cache statistics. These figures exclude bootstrap and packaging.

For local development, keep the existing object directory between builds. Set `REI_BUILD_PROFILE=development` and run `npm run build` with Surfer in dev or release mode. Cargo incremental compilation is enabled locally. Install sccache on PATH for C/C++ caching, or use ccache as a fallback. Set `REI_CACHE=off` to measure a cold build without the compiler wrapper. Use a clean object directory when changing profiles or toolchains.

Set `REI_BUILD_PROFILE=release` for ThinLTO with Cargo incremental compilation disabled. The default `auto` setting selects ThinLTO for release builds and disables LTO for development builds. This applies to local builds, all three platform workflows and AUR source builds. Compare `REI_LTO=off`, `thin` and `full` separately at the same revision and target. Record clean build time, peak linker memory, package size and repeated startup, browsing and JavaScript results. Keep cache state and workloads matched. Development rejects explicit ThinLTO and full LTO selections.

PGO is a local release experiment. Use `REI_PGO=generate` for instrumentation. Train on the target platform and verify the merged profile with the matching LLVM tools. Validate the training workload, jar log, revision and target before setting `REI_PGO_DIR` to the absolute directory holding `merged.profdata` and `en-US.log`, `REI_PGO_VALIDATED=1` and `REI_PGO=use`. The flag is a maintainer acknowledgement. The build checks file presence and size only. Both stages omit compiler caching. Hosted builds leave PGO off.

### Maintenance checks

The native measurements above predate the dependency and workflow updates. The Windows, Linux and macOS workflows now default to uploading unencrypted beta artifacts for seven days. These files are public. Disable the upload input for builds that should stay off the artifact page.

Every push and pull request runs **Compile readiness**. It validates the Firefox source lock, tests, generated files, Python and npm dependencies, TypeScript and the locked Rust helper. It then checks the Mozilla archive against the pinned SHA-512, imports Rei's patches and generates the Linux Gecko build configuration and backend. Passing this check still leaves compilation, packaging and browser tests on each platform. CodeQL runs separately on main, pull requests targeting main and a weekly schedule.

Dependabot proposes dependency updates for npm, Python, Cargo and GitHub Actions. **Firefox release watch** checks Mozilla stable releases and security advisories every six hours. It proposes a new Firefox source pin without changing Rei's version. Review the source digest against Mozilla's manifest, inspect patch conflicts and test all three native builds before merging. Resolve changes to Gecko APIs and patch contexts in the update PR. The automation never approves or merges changes.

For draft Firefox PRs, configure the Actions secret `REI_UPDATE_TOKEN` with a fine-grained token limited to this repository and read/write permissions for Contents and Pull requests. Keep the built-in Actions PR creation and approval switch off. When a newer release is available and the secret is missing, the run retains a patch artifact for 14 days and reports an error. After installing or rotating the secret, run **Firefox release watch** manually on main.
