# Rei Browser b7 engineering report

The b6 reference is [bab7bfd](https://github.com/14vrm/rei-browser/commit/bab7bfd5f1b131bbd4262b7d38457913110c4b30). The normal b7 build keeps Private Windows with Tor disabled on all platforms. No release or tag is needed for testing.

## Workspace behavior

The [workspace manager](b7-workspaces.md) keeps native tab history, defers selected-tab observation until the active strip overflows and cancels outstanding animation timers on completion. Overlapping ordinary switches converge on the latest request. The native performance pane and workspace menu support exceptions, custom inactivity intervals, selective resume and explicit full restoration.

The controller checks window ownership, workspace identity, lock state and selection after asynchronous work. This addresses stale actions and duplicate restores. No recovery of previously lost user data was demonstrated. Real crash recovery, multi-window conflicts, extension compatibility and large profile upgrades remain open. Inactive spaces still have DOM containers. This is partial virtualization.

![Workspace controls in a test profile](b7-images/workspace.png)

## Performance

**Compiled Windows release builds.** In [60 native trials](b7-workspace-benchmarks.md#compiled-release-comparison), 100 tabs across 20 workspaces used 7.67% less median private commit after inactivity in the pooled comparison, with 97 tabs pending. Nine of ten pairs favored b7 at that checkpoint. With all 100 tabs loaded, median commit rose 1.13%. Restoring the target document was faster in four of ten pairs. The 250 ms target was missed. The two 20-space series differed substantially, so these results do not establish a general performance gain.

![Compiled release workloads](b7-images/compiled-workspaces.svg)

In separate overlay diagnostics after 200 cycles and 90 seconds of recovery, b6 settled at 830.80 MiB and b7 at 831.84 MiB. All 24 diagnostic samples reported zero ghost windows. Both retained memory above the starting level. See [cycle data](b7-workspace-benchmarks.md#repeated-two-workspace-restoration).

### Earlier overlay measurements

The [trial records and methodology](b7-workspace-benchmarks.md) distinguish a resource overlay on the b6 Windows executable from a newly linked b7. The initial 40 observations show no consistent reduction in loaded memory. Median restoration improved by 5.35% and 4.34% at five and ten spaces. It regressed by 11.04% and 83.65% at two and twenty spaces. These tests allowed same-space restoration. A separate observer comparison saved about 4 MiB at ten tabs with higher median latency. Neither result establishes a general speedup.

![First pass by workspace count](b7-images/workspaces.svg)

## Regression checks

Windows disposable profiles exercised protection of edited forms, playing video, selections, sites and containers, restart/reset and exclusion of a private-only process. The workspace fixture verified keep-active, selective resume and explicit restoration of all six fixture pages. A 100-cycle observer unit test checks repeated attachment and removal. This does not establish long-term memory stability.

On the updated resources, the storage test passed. In strict DNS mode reset, timeout and certificate failures each failed without a native lookup. The default, hardware and enhanced probes each isolated 19 of 19 tested tracker cookies. All 12 device probes returned data. Canvas varied across sites, while 11 other values were stable on this machine. Worker, iframe and header checks passed. Standardized CPU reporting was observed in hardware and enhanced modes, UTC only in enhanced. Cross-device anonymity and protected-window isolation remain unverified.

The local checks passed 50 Node cases, seven Firefox source tests and three memory sweep tests, plus TypeScript, design tokens, compiler profiles and both Arti patch checks on Firefox 162.0.2.

## Protected browsing

The [upstream review](b7-upstream-integration.md) maps Brave's readiness and separate profile model to Rei. The disposable preference set uses Gecko fingerprint resistance and letterboxing, limits suggestions and disables auxiliary services. These choices draw on Tor Browser and Mullvad Browser. They do not establish equivalent protection.

The diagnostic patches add an independent Gecko utility process kind, a parent lease, ownership-checked IPC and an offline Rust library. Ordinary builds omit the experiment. There is no standalone daemon. Five Windows offline test cycles measured median initialization of 46.536 ms and close of 7.419 ms. The final process retained 1.16 MiB above baseline. No Tor traffic was attempted. The [verification checklist](b7-tor-verification.md), [threat model](b7-tor-threat-model.md) and [security blockers](b7-security-limitations.md) explain why the public gate must stay closed.

## Priorities

1. Verify cross-workspace latency and startup with matched release artifacts. Trace extra document activations before tuning animation or session handling.
2. Extend restart, stress, multi-window and low-memory coverage before detaching any additional UI state.
3. Resolve vendor policy, native library and advisory review. Link the Gecko diagnostic and run its native tests before attempting a protected browser launch. Require independently observed per-platform confinement, crash cleanup and security review before enabling traffic.

## Commit history

The [comparison from b6 to main](https://github.com/14vrm/rei-browser/compare/bab7bfd...main) includes later report and verification commits.

- 7831137 test: pin b6 source and native ThinLTO workspace control
- 800047b perf: scope selection observers to the active space and coalesce queued switches
- 3d4d2aa feat: coordinate workspace protection, per-space deadlines and guarded native restore
- acc9fe0 feat: expose workspace retention and restoration controls in native settings and menus
- 97c89e8 security: restrict background services and enable letterboxing in disposable Tor profiles
- 4c77b19 security: add pinned offline Arti library and test session ownership and teardown
- 2cc64de feat: stage independent Gecko Arti utility diagnostics and verify patch compatibility
- 16ea644 chore: set Rei display version and ThinLTO artifact names to b7
- bac96b6 security: isolate patched test SQLite from Gecko's native provider
- 283f26d feat: manage independent Arti process leases and asynchronous IPC transitions
- f485845 test: measure five offline client lifecycles with process resource sampling
- ed38e22 fix: exclude locked workspaces from settings and revalidate menu actions
- 28101fb build: lock Gecko Arti dependency resolution and check both overlays in isolation
- fde0280 docs: record Arti threat model, dependency review and offline lifecycle results
- 2357310 test: exercise interrupted workspace restores and stale ownership
- 6269cd9 style: normalize Arti manifest ending
- 1ba0b69 perf: create selected-tab observers only for overflowing active workspaces
- be3953b test: cover native workspace controls and add paired benchmark runner
- 660121b docs: report all forty first-pass workspace trials including long restores
- a11e61f build: permit imported source changes during diagnostic vendoring and protect edited vendor trees
- 5bb1cbd perf: release workspace animation deadlines on completion and cancellation
- d99f6bd test: separate workspace switch and selected tab latency in diagnostic runs
- ed5e288 docs: preserve observer comparison and separate switch traces from full restoration
- 2220fad test: keep first-run pages out of disposable privacy and DNS probes
- ee8260b build: support openssl-sys detection in the Gecko vcpkg stub without probing host libraries
- 3a81426 docs: distinguish combined Rust compilation from pending Gecko verification
- 4b67ca7 test: require an actual workspace transition in cross-workspace restore trials
- 94b894a docs: record five matched restores with confirmed workspace transitions
- 412c8ab ci: verify packaged display version and disabled Tor gate on all desktop targets
- cfd9055 test: measure automation startup and browser tree CPU separately from workspace restoration
- 4dbd605 fix: pluralize hibernation counts and exercise settings across workspace transitions
- da81aae docs: summarize b7 workspace trials, privacy checks and Arti release blockers
- 6997b4d test: track two-workspace restoration across 100 cycles and 200-cycle recovery
- e09c329 ci: suppress blocking Gecko notifications on macOS and allow pinned b6 verification
- 6321480 docs: verify compiled Windows b7 and capture hibernation and restoration states
- 87a8ec0 test: compare compiled ThinLTO b6 and b7 over sixty Windows trials

## Compiled Windows verification

The extracted b7 passed storage and three strict DNS failure tests with no native fallback in reset, timeout or certificate failure scenarios. All 19 tracker-cookie probes reported isolation in the default profile. These are ordinary browser tests. They provide no evidence of OS confinement for the disabled Tor window.

[Windows x64](https://github.com/14vrm/rei-browser/actions/runs/52375715718) and [Linux x64](https://github.com/14vrm/rei-browser/actions/runs/52375720830) passed on da81aae with release ThinLTO. Both jobs verified the packaged display version and disabled Tor gate. The extracted Windows package passed scripts/verify-rei.py. In a fresh profile the executable reported 1.28b7, display b7, build ID 20261228202047. The adaptive test passed video, unsaved form, tab, site, selection, container, restart, reset and private-only exclusions. The separate overlay session test also passed the loopback login redirect, cookie permission across restart, unrelated origin and private isolation checks.

![About Rei in the compiled Windows package](b7-images/about.png)

[Performance in light mode](b7-images/performance-light.png) · [Dark mode](b7-images/performance-dark.png) · [Five tabs unloaded](b7-images/inactive.png) · [One restored](b7-images/resumed.png) · [All restored](b7-images/restored.png)

The macOS b6 job reached the Mozilla build-complete message at 201 minutes and waited on terminal-notifier until the job limit. Commit e09c329 uses [Gecko's notification opt-out](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/python/mozbuild/mozbuild/base.py) on the hosted runner. The b6 comparison input checks out the exact b6 revision. The b7 product sources are unchanged from da81aae.

## Final cross-platform builds

Every linked job produced a test artifact with the release profile and ThinLTO. No release or tag was published. GitHub retains these artifacts for a limited time.

| Target | b6 | b7 |
| --- | --- | --- |
| Windows x64 | [52338969797](https://github.com/14vrm/rei-browser/actions/runs/52338969797) | [52375715718](https://github.com/14vrm/rei-browser/actions/runs/52375715718) |
| Linux x64 | [52338974899](https://github.com/14vrm/rei-browser/actions/runs/52338974899) | [52375720830](https://github.com/14vrm/rei-browser/actions/runs/52375720830) |
| macOS ARM64 | [52483245469](https://github.com/14vrm/rei-browser/actions/runs/52483245469) | [52483241249](https://github.com/14vrm/rei-browser/actions/runs/52483241249) |

Both macOS jobs used the corrected workflow at e09c329. The b6 checkout log confirms bab7bfd. The b7 job used e09c329 with unchanged browser sources from da81aae. Apple runner allocation failed several times. The alternate image lacked SDK 27.2 and was rejected. Both successful builds checked the display version and disabled Tor gate inside the mounted DMG. These checks do not establish macOS runtime behavior or platform sandbox safety. Production packages omit the diagnostic Arti integration.

The measurement report was committed at b5421c4. Later documentation-only changes are included in the comparison linked above.
