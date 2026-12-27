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

The remaining growth needs longer collection intervals, repeated controls and heap attribution. Do not infer a leak-free build. No DMD attribution, extension-by-extension isolation, production crash soak or exhaustive audit of all observer topics was performed. Prioritize private window and split-view retention, session history and process lifetimes in the continuing b5 investigation.

## Follow-up on restored windows

The original startup measurement in [StartupPerformance](https://github.com/mozilla-firefox/firefox/blob/240969af5975604545e2a230c17bcb3868808f45/browser/components/sessionstore/StartupPerformance.sys.mjs) registered a promise reaction per restored browser. That closure captured win and subsequently read its tab container. Every restore pushed the shared timer back ten seconds. A loop creating windows faster than the deadline could hold every closed window until the loop stopped. This has a completion condition and is distinct from permanent loss of all references to allocated storage.

The [persistent Gecko patch](../src/browser/components/sessionstore/StartupPerformance-sys-mjs.patch) first used a weak target. In one paired diagnostic this brought 50-window commit from 1,277 to 968 MiB. At 200 it still reached 2,851 MiB. A collector graph with all traces enabled included a WeakRef target edge through XULElement and the window global to nsGlobalWindowInner. Weak edges alone do not demonstrate strong ownership. Unloading is a more precise lifetime boundary.

The final patch keeps a set of active cleanup callbacks, removing each on window unload or measurement completion. It removes the original listener even if gBrowser was already cleared. An instrumented 12-cycle run showed one callback left for the still-open browser after each closure, 13 restored windows counted and the deadline still pending. A separate GC/CC diagnostic initially reported 89 MiB detached. After the graph dump that bucket was absent. A reverse walk of one closed inner window found no ordinary path to a marked or known CC root. That walk excludes weak-map semantics. This is a liveness diagnostic only. [The regression test](../scripts/check-gecko-memory.mjs) dispatches events both before and after teardown and checks the remaining live target and completion notification.

The first unforced 50-cycle explicit-cleanup run ended at 1,192 MiB, including 323 MiB detached. The corresponding original reported 352 MiB detached. This does not demonstrate an immediate return to the OS. One earlier private-window test was stopped to avoid system pressure, and the subsequent guard halted a high-commit normal-window run after the 100 checkpoint. Prior full 200-point runs preceded the stricter guard.

### Other owners

* Split view returned to zero groups, splitters and split mappings, with a 25-entry closed-tab history. Original b5 rose to 1,022 MiB at 100 cycles and fell to 837 at 200. The first patch went from 822 to 746. No continuing split-object accumulation was demonstrated. The 100th operation can intersect background work. The historical 4.1% difference remains unattributed.
* The first patch reached 2,186 MiB at 200 private cycles. The detached bucket was only 15 MiB there. Aggregate GC heap paths, allocator slack, DOM and unclassified storage need separate attribution. These overlapping reporters cannot be summed. No evidence supports treating private history as releasable normal session data.
* At 200 operations, first-patch settings, workspace switching and restore ended at 869, 587 and 682 MiB respectively. Restore retained up to 25 closed entries. Settings showed a falling detached bucket between 100 and 200. The lifecycle harness checks observer counts, open windows, tab state and split bookkeeping. It cannot certify native GPU object destruction.

See [the trajectories and raw samples](../tools/benchmarks/memory/results/measurements.md#repeated-lifecycle-diagnostics). No periodic collection, working-set trimming, history truncation, hibernation or forced process restart was added. DMD, BloatView, full refcount tracing, allocator stacks and native heap snapshots require additional instrumentation. Full GC/CC edge logs remain local.

### Confirmation and delayed-start control

The [five-pair confirmation](../tools/benchmarks/memory/results/measurements.md#validation-of-window-recovery) showed lower three-second private commit in five of five pairs and lower one-minute commit in four. Median operations took longer. The earlier 1,215 to 767 MiB one-minute result was a single exploratory observation. Delaying the first window until the initial timer had elapsed removed that advantage in a separate pair, 748 versus 790 MiB. This is consistent with a startup-specific owner. Timing, collection and allocator behavior are still sources of variability.

The final extended run reached 838 MiB after 200 split cycles, 910 after 200 settings cycles, 587 after 200 workspace switches and 702 after 200 restorations. A further minute of natural settling reduced these to 609, 752, 583 and 628 MiB. The 100-private-window sequence decreased from 1,263 to 868 MiB. The 200-normal-window budget guard stopped the final attempt after its 100-cycle checkpoint. No final 200-private-window result is available. The first-patch 200-window figures above remain diagnostics of that variant.
