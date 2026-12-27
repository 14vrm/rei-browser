# b5 window and resource lifetime investigation

## Confirmed defect

With an empty startup page, opening and closing 15 normal synchronized windows in b4 left 15 additional pending about:blank tabs in the surviving window. This also occurred with Marionette window tracking paused. Every additional tab kept a browsing context alive. Observers for the Boosts actor grew by one per cycle. Merely switching the actor to weak observers in a local experiment did not resolve the accumulation.

The initial tab classifier used the process type to recognize a placeholder. A synthesized blank homepage could load in a normal web process. Startup then treated the placeholder as a real URL and window synchronization propagated it. The fix in [6be3008](https://github.com/14vrm/rei-browser/commit/6be30080d34751219cb4b4f367552d4ebb599736) marks only a generated blank homepage launched from a synced opener. The workspace consumes and deletes the marker during initialization. Explicit arguments, adopted tabs, nonblank homepages, unsynced launches and private sessions retain their paths. The implementation uses the existing placeholder removal code. It never sweeps user-created blank tabs.

## Evidence and automation effects

[Diagnostic data](../tools/benchmarks/memory/results/data) came from separate disposable processes. The diagnostic requests minimization after each batch of five, then waits 16 seconds and repeats after the final batch. The main benchmark never requests minimization. All four endpoints had one open browser window.

| After 15 closes and final settle | Pending blank tabs | Window objects MiB | Private commit MiB |
|---|---:|---:|---:|
| b4, normal automation | 15 | 133.6 | 839.5 |
| b5, normal automation | 0 | 15.7 | 402.6 |
| b4, automation window tracking paused | 15 | 21.1 | 676.5 |
| b5, automation window tracking paused | 0 | 15.7 | 410.3 |

The b4 cycle-collector and GC graphs contained a path through the startup measurement promise, then a path through the automation window manager's context-to-window map after startup settled. With driver tracking paused, the 112.6 MiB detached-window bucket disappeared even though the extra tabs remained. The detached-window figure substantially overstates the ordinary browsing impact. A missing reporter bucket does not prove zero bytes. Both b5 diagnostics kept three Boosts update observers, a single tab and no pending blank tabs. The separate three-window test also showed one tab in each b5 window. b4 and Zen accumulated extra tabs. Full graphs stayed out of Git.

## Resource fixes and unresolved growth

The window sync regression tests cover exceptions during swapping, encoding and decoding, deselection during an asynchronous operation and successful capture cleanup. b4 failed four of the original five cases. b5 releases temporary bitmap and object URL resources and lets a rejected swap settle so later work can run. These tests establish cleanup behavior, without measuring retained bytes per preview. Settings observer scope, initialization and workspace rendering changes reduce unnecessary work. The settings batch alone gives no convincing memory improvement.

[Lifecycle trends](../tools/benchmarks/memory/results/measurements.md#lifecycle-batches) use one stress series per build and scenario. Each starts in a new profile. Counts represent completed operations or API calls. The suite does not verify every visual transition. After 50 normal window cycles, b4 ended at 1,735.5 MiB and b5 at 1,222.0 MiB, 29.6% lower. The b5 series still rose from 663.4 MiB. Private windows rose from 666.6 to 841.3 MiB. Split views ended higher in b5 than b4. A separate 50-cycle tab restore rerun replaced a b4 trial that used an unavailable undo API. The short batch settles include delayed destruction, caches, process reuse, code and allocator retention.

The remaining growth needs longer collection intervals, repeated controls and heap attribution. Do not infer a leak-free build. No DMD attribution, extension-by-extension isolation, production crash soak or exhaustive audit of all observer topics was performed. Prioritize private window and split-view retention, session history and process lifetimes in b6.
