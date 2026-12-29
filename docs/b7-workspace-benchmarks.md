# b7 workspace measurements

Baseline source is [bab7bfd5f1b131bbd4262b7d38457913110c4b30](https://github.com/14vrm/rei-browser/commit/bab7bfd5f1b131bbd4262b7d38457913110c4b30). Preserve that tree with git archive. The earlier [compiled Windows ThinLTO control](https://github.com/14vrm/rei-browser/actions/runs/52285106429) uses 42560a6 and identical browser sources. The intervening commit changes compiler defaults, automation, packaging and documentation only. Use release, cross-language ThinLTO and no PGO on both sides. Keep mounted development overlays distinct from compiled comparisons.

## Windows resource overlay, first pass

These measurements use the b6 ThinLTO host above with b7 browser resources through ed38e22. No Gecko or Arti code changed in the test binary. These figures do not measure an integrated b7 build. Subsequent observer changes at 1ba0b69 are excluded.

Run tools/benchmarks/memory/workspace_pairs.py with a new output directory and --control and --candidate executable paths. Each pair alternates order. Use five fresh profiles per browser per workload, balanced mode, 1280 by 840 requested headless window, local HTTP fixtures and a synthetic advance of only the Memory Saver clock. Each trial checks every fixture title during loading, counts all expected tabs, requires zero pending tabs at the loaded checkpoint, then validates the selected tab's restored title. Aged memory follows four seconds of settling. Timing covers driver round trips, switching, restoration and a readiness poll every 50 ms. These are end-to-end timings with polling noise. They cannot isolate rendering or JS latency. The initial low-memory attempt stopped before sampling and was excluded.

Each cell gives b6 followed by b7. Memory is median total private commit across the process tree in MiB. The percentage is the relative change in median restoration time.

| Tabs / spaces | Loaded | After inactivity | Pending in both | After restoring one | Restore ms | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 10 / 2 | 923.17 / 926.89 | 705.12 / 702.08 | 9 | 699.06 / 691.55 | 131.07 / 145.54 | +11.04% |
| 50 / 5 | 1295.94 / 1308.36 | 726.48 / 732.81 | 49 | 727.02 / 733.85 | 167.02 / 158.08 | -5.35% |
| 100 / 10 | 1800.48 / 1806.79 | 958.38 / 945.25 | 98 | 960.58 / 938.03 | 127.10 / 121.59 | -4.34% |
| 100 / 20 | 1541.72 / 1557.12 | 926.86 / 957.20 | 97 | 934.12 / 950.88 | 258.30 / 474.37 | +83.65% |

![Memory by phase, process distribution and restore times](b7-images/workspaces.svg)

[Sanitized trial data](../tools/benchmarks/memory/results/b7/) includes each pair. Regenerate the graph with python tools/benchmarks/memory/b7_results.py. Loaded memory rose 0.35% to 1.00% across these scenarios. No demonstrated memory improvement. The fifth 50-tab comparison includes a candidate parent spike to 569.42 MiB against 478.23 MiB in the control. Process counts matched at 14 for that checkpoint. At 20 workspaces the time ranges were 126.91 to 404.07 ms and 132.95 to 517.04 ms. Do not discard slow runs or attribute the difference solely to observers. System load varied. Compare within each matched workload only. In particular, ten and twenty workspaces have different numbers of tabs per workspace and different pending counts.

## Follow-up trials

The [observer comparison](../tools/benchmarks/memory/results/b7/observer-refinement.csv) alternated the previous overlay and 1ba0b69 for five additional pairs. Both use the same native b6 binary and ten fixtures in two spaces. Median loaded commit changed from 830.18 to 826.13 MiB, after aging from 653.21 to 650.61 MiB and after one restoration from 649.80 to 645.10 MiB. Median latency changed from 354.19 to 392.12 ms. Three individual pairs were faster, two slower. Both sides ran substantially slower than the first series. No reliable performance win has been established. The refinement avoids observers on strips that fit, verified separately by a 100-cycle unit test.

Two retries of 100 tabs and 20 workspaces could not satisfy the 3200 MiB available RAM and 4800 MiB commit reserve together. The [diagnostic sample](../tools/benchmarks/memory/results/b7/switch-traces.csv) uses **20 tabs in 20 workspaces**, alternating b6 and the 1ba0b69 overlay for five pairs. Reproduce each run with a fresh output path using

    python tools/benchmarks/memory/adaptive.py EXE --tabs 20 --spaces 20 --trace-restore --out trial.jsonl

Both sides unloaded 17 tabs. Median total restoration was 451.55 and 462.86 ms. Within the command, changing workspace took 339.18 and 350.21 ms. Setting selectedTab took 0.04 and 0.015 ms. The switch includes a configured 250 ms animation and can overlap page loading. The command also covers finding the target, IPC and driver scheduling. Treat these timings as overlapping measurements. The switch dominates the smaller workload. The original 100-tab slowdown remains unresolved.

5bb1cbd subsequently cancels expired animation guards when an animation finishes and avoids timers on paths without animations. It preserves the 300 ms fallback. The updated overlay passed selective and full restoration. The timeout change has unit coverage, with no speed attribution. Remaining comparisons include a newly linked b7, Firefox and Zen controls, longer endurance, CPU, startup and repeated multi-window and recovery tests.

## Separating restores from switches

The original fixture chooses the first pending tab. That can be a tab in the current space. In a 100-tab, 20-space retry with 5bb1cbd, the workspace part took under 0.03 ms on all four runs. Total times were 398.67 / 430.30 and 495.24 / 490.30 ms (b6 / overlay). The memory guard stopped the series after two pairs. Those timings cannot establish the cost of changing workspaces or whether the original slowdown persists.

Use a fresh output directory for the stricter diagnostic. Both sides must change workspace, select the intended tab and reach the expected document. The summary rejects older records without proof of a transition. Keep these results separate from the original series.

    python tools/benchmarks/memory/workspace_pairs.py NEW_DIR --control B6 --candidate B7 --spaces 20 --cross-workspace

In five alternating pairs at ten tabs and two spaces, b6 and 5bb1cbd each went from nine pending tabs to seven on every run. Returning to a workspace and selecting a specific tab can activate two documents. The [cross-workspace series](../tools/benchmarks/memory/results/b7/cross-overlay.csv) therefore measures the combined interaction. End-to-end medians were 854.92 and 838.69 ms (−1.90%), with ranges of 578.13–1164.95 and 804.66–915.64 ms. The in-browser switch itself took 347.877 and 371.909 ms (+6.91%). Median loaded memory was 824.11 and 827.96 MiB (+0.47%). This small diagnostic shows neither a general speedup nor a resolution of the 20-space question.

## Fresh profiles

Run the following independently of loaded-tab trials on Windows. Allow ten seconds after Marionette connects, then sample user and kernel CPU over 15 seconds. Exclude CPU values if the process membership changes between endpoints. Read private commit after the sample. Readiness includes the driver handshake. This measures headless automation with first-run pages suppressed. It does not time first paint, startup with restored workspaces or long-term idle.

    python tools/benchmarks/memory/workspace_idle.py NEW.csv --control B6 --candidate B7

In [five pairs](../tools/benchmarks/memory/results/b7/idle-overlay.csv), median automation readiness was 6050 / 6104 ms, median private memory 565.73 / 566.58 MiB and CPU 12.578 / 12.575 percent of one logical core. All samples had ten processes. Both hosts display b6 because only resources differ. No Arti code was present. These measurements do not establish an idle saving or the overhead of linking Arti.

![Fresh profile and separate two-workspace trials](b7-images/overlay.svg)

## Repeated two-workspace restoration

One run per side used two loopback tabs, one per space, and advanced only the memory manager clock. Each cycle required one automatic discard and a successful return to the requested document. Normal runs used 100 cycles in control-first order. Separate diagnostics reversed the order, disabled driver window tracking, recorded Gecko and session measurements and added three quiet samples after 200 cycles. No forced GC, trimming or process restart during a run.

| Private commit in MiB | b6 | b7 overlay |
| --- | ---: | ---: |
| Normal start | 698.86 | 687.31 |
| 100 cycles | 785.05 | 839.00 |
| Diagnostic start | 715.89 | 686.04 |
| 200 cycles | 898.21 | 876.23 |
| 30 seconds later | 830.36 | 832.24 |
| 60 seconds later | 830.65 | 834.26 |
| 90 seconds later | 830.80 | 831.84 |

Across all 24 diagnostic checkpoints each browser reported two contexts, zero closed tabs and zero ghost windows. Final allocations exceeded the starting values by 114.91 and 145.80 MiB. Parent private commit increased by 147.63 and 174.42 MiB. Total reported heap allocation settled at 422.20 and 423.27 MiB. The final levels are close despite different baselines. There is insufficient evidence to assign the retained memory to one object, rule out leaks or claim a memory saving.

![Normal and diagnostic cycle series](b7-images/cycles.svg)

[Sanitized data](../tools/benchmarks/memory/results/b7/cycles.csv) includes median latency per group of 25 activations. Replace BUILD with control or candidate. Use a new directory. The last command exports aggregate measurements and redraws the chart. Omit --raw to redraw from committed data.

    python tools/benchmarks/memory/adaptive.py EXE --spaces 2 --tabs 2 --cycles 100 --trace-restore --out DIR/stress-BUILD.jsonl
    python tools/benchmarks/memory/adaptive.py EXE --spaces 2 --tabs 2 --cycles 200 --diagnostic --out DIR/recovery-BUILD.jsonl
    python tools/benchmarks/memory/workspace_cycles.py --raw DIR

## Compiled release comparison

Control 42560a6 and candidate [da81aae](https://github.com/14vrm/rei-browser/actions/runs/52375715718) are Windows x64 release ThinLTO builds. The candidate reported display b7 and build ID 20261228202047. No overlay was used. Alternate order across five pairs per row, starting with b6. The first invocation ran 2, 5 and 20 spaces. A separate invocation repeated 20 before testing 10. Compare within each row because system conditions varied. The clock advance simulates inactivity. It does not measure actual elapsed background browsing.

Each cell is b6 / b7. The first three measurements are median process-tree private commit in MiB. Restore ends at the requested document and requires changing workspaces. Two pending tabs became loaded in these transitions. Directly resuming a workspace without requesting a different tab is a separate operation, verified in the screenshots.

| Tabs / spaces | Loaded | Inactive | Restored | Switch ms | Document ready ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| 10 / 2 | 928.42 / 929.20 | 707.30 / 708.80 | 713.63 / 714.70 | 259.18 / 260.84 | 420.84 / 423.62 |
| 50 / 5 | 1353.79 / 1344.17 | 810.88 / 794.63 | 818.14 / 723.70 | 257.93 / 259.40 | 421.69 / 424.74 |
| 100 / 20 | 1582.59 / 1597.35 | 1014.29 / 877.95 | 928.24 / 906.10 | 263.52 / 269.13 | 435.64 / 442.70 |
| 100 / 20 repeat | 1500.66 / 1546.92 | 990.30 / 953.54 | 920.69 / 948.70 | 307.10 / 271.98 | 569.52 / 468.80 |
| 100 / 10 | 1804.75 / 1782.66 | 991.96 / 998.96 | 999.11 / 950.98 | 260.15 / 262.62 | 436.62 / 422.21 |

Pooling both 20-space series, loaded commit rose 1.13% (1576.87 / 1594.65). With 97 pending tabs, b7 used less in nine of ten pairs. Median inactive commit fell 7.67% (996.12 / 919.74). That reduction shrank from 13.44% to 3.71% between series. Restore medians were 461.38 / 445.12 ms pooled, but b7 was faster in only four pairs. The first series varied from 421.77–515.60 / 394.43–453.16 ms and the second from 454.00–750.48 / 432.65–620.86 ms. The first overlay's large regression did not repeat under this different fixture. The 250 ms target was missed, with the workspace animation occupying most of the path. No causal allocation attribution or general speedup follows.

[All compiled pairs](../tools/benchmarks/memory/results/b7/compiled/) include the second 20-space series as repeat-20.csv. The chart plots the first five pairs per workload.

![Compiled workspace results](b7-images/compiled-workspaces.svg)

[Five independent fresh-profile pairs](../tools/benchmarks/memory/results/b7/idle-compiled.csv) gave median automation readiness of 1812 / 1795 ms and private commit of 570.44 / 571.79 MiB. Background CPU was 6.245 / 6.037% of a logical core. Neither executable initializes Arti. No integrated-backend overhead can be inferred.

![Compiled idle and two-space diagnostics](b7-images/compiled.svg)

## Which UI actions activate an extra tab?

The [event log](../tools/benchmarks/memory/results/b7/ui-activations.csv) compares the stock Windows b7 ThinLTO package (da81aae), a disposable service overlay (b7a4406) and the [rebuilt Windows x64 ThinLTO package](https://github.com/14vrm/rei-browser/actions/runs/52533178593) (e71c41c, BuildID 20261229135323). The installed profile was never used. The trace observes top-level loopback pages, selection stacks and SessionStore events through two seconds after each action. It does not measure full browser startup or prove a latency distribution. Fixture and workspace numbers start at zero. The starting tab count excludes the incoming Little Window and any additional media fixture.

**Little Window → Open in Space** was the only confirmed extra workspace-tab restoration. The test populated the saved spaces, opened an actual Little Window on fixture 101 and dispatched the destination menu item's command. The regular window held 100 tabs across 20 spaces. It started on fixture 95 in space 19. Space 0 remembered fixture 0. All three runs started with 97 pending tabs.

| Observation from command trace | Stock b7 | Service overlay | Compiled b7 |
| --- | ---: | ---: | ---: |
| Tab 0 selected | 45 ms | never | never |
| Tab 0 visible pageshow | 289 ms | never | never |
| Incoming live document visible | 439 ms | 111 ms | 89 ms |
| Incoming tab selected | 456 ms | 116 ms | 93 ms |
| Pending after transfer | 96 | 97 | 97 |

The rebuilt package ran without an overlay. In `menu-package`, adoption inserted a placeholder at +32 ms. Only fixture 101 was selected. TabSwitchDone arrived at +229 ms. No document load or SessionStore restoration occurred. Times start just before popup dispatch, 8 ms before the command in this run.

Run `python tools/benchmarks/memory/verify_open_in_space.py path/to/rei.exe --full` on Windows for the [browser regression test](../tools/benchmarks/memory/verify_open_in_space.py). It locks the destination after menu creation, then tests a nonexistent ID. Both commands returned null and preserved the source and selection. The valid command closed the Little Window and retained the same inner window ID. All 97 pending tabs stayed pending. The smaller 10-tab valid-command control on stock b7 failed as expected with two selections and one restore. The test exercises the lock check without invoking OS authentication.

The unmodified service awaited the switch first. ReiSpaceManager.#animateTabs selected 0, triggering a real restoration. Tabbrowser.adoptTab then selected 101. The latter retained its original document. This was one needless reload followed by a live transfer. The same sequence occurred via the service handler and a smaller menu trial. Individual times reflect event order only.

The fix adopts without selecting on cross-space transfers and gives the existing selector the incoming tab as the remembered choice before switching. It checks the destination lock and tab ownership after flushing. Missing or locked destinations leave the source open. A same-space transfer still selected 101. The benchmark, common selector, memory policies and protections were unchanged.

| Other action or entry point | Stock b7 trace |
| --- | --- |
| URL bar Switch to Tab controller and URI helper | Each selected and restored 4 only. |
| Library → Spaces tab click | The copied row selected and restored 4 only. |
| Picture-in-Picture Back to Tab | A real player closed and the source video became visible. No remembered tab restored. |
| Sharing card | A media card with a local peer connection focused 4 without a reload. No camera or microphone used. |
| Direct selection and frame-focus handlers | Each selected 4 only. These are shared paths, not independent tests of every caller. |
| Pinned integration item | A local provider fixture selected the live anchor 4, then navigated that same tab to item 104. No other tab or pending document was restored. Provider authentication was not tested. |
| Move Tab to Workspace | The selected tab moved with no additional selection. |
| Ctrl+Tab | The pending tab from the other space was absent from the list even with pending tabs enabled. No cross-space selection reproduced. |
| Playback card | Silent media produced no active playback card in headless mode. The separate frame-focus handler was tested, not the full playback card. |

The earlier benchmark intentionally switches to a remembered tab and then requests another one. That sequence remains useful as a two-selection workload. It cannot stand in for a single UI action. The workspace-only and native selective-resume controls restored one tab.
