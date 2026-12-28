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
