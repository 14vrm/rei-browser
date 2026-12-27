# Rei b6 resource management

The starting main commit is 7a01fe6a788ce650072516d4c0b718171d013295 (b5).
The comparison uses the archived Windows executable and isolated b5 runtime
resources described in [the b5 report](b5-report.md). No personal profile,
profile history, form contents or account data is part of the benchmark.
A loaded comparison and a reclamation comparison answer different questions.
Keep the verified loaded and pending counts beside every memory figure.

## Builds and host

- Windows 11 Home build 26300, Core i5-1335U, Intel Iris Xe, 1920 × 1080. Windows reported 8,092,728 KiB usable physical RAM (7.72 GiB).
- Optimized Windows Firefox 162.0.2 (20261218144139), Zen 1.28b (20261222114315) and Rei b5 (20261227100928).
- The b6 local candidate uses the optimized b5 native binary and replaced resources. The initial sweeps used the lifecycle logic developed through 186f47a, with the settings loader fix absent from the first mode sweep. Settings were closed in those runs. The later automatic runs used fdd1aa55b08cff3f197bba54a8fdbe5b82ce652c. The resource rename at 620a05cad4d0da88cfec9b440fc49341bea61115 was tested separately with remapped archives. The b5 host reports b5 in application.ini and b6 in the updated About resources. Local results are not measurements of a newly linked executable. CI is needed for the changed C++ filenames, IDL headers, packaging and full build.
- [Tables, charts and sanitized JSON Lines](../tools/benchmarks/memory/results/b6/README.md). Labels b5 and b6 refer to the above source snapshots. Reuse the same machine and build settings for comparisons. All public files contain aggregate measurements or synthetic fixture IDs.

## Protocol

The primary sweep checks document titles, IDs, attached windows and pending counts before and after each sample. It uses headless fresh profiles, a requested 1280 × 840 window, loopback text, DOM, image, script, muted video and form fixtures. A zero point is the starting browser with no fixtures. It opens 1, 5, 10, 20 and 50 progressively, waits four seconds at each point and measures recovery eight seconds after the closed sample. The full run extends to 100 tabs. Peaks are maxima of sampled values. Startup includes automation connection. Switch latency is two animation frames. Headless timing does not establish display responsiveness.

Five trials per short comparison use rotating order within each series. The first three controls and four modes ran in separate blocks. Some samples overlapped lifecycle, validation or network tests on this 8 GB host. A second interleaved b5/off/Balanced series ran with the minimized test still open. The first round overlapped other work and had startup outliers of 7.2–8.5 seconds. Interleaved medians were 1,893, 1,962 and 1,856 ms. At 50 tabs the respective median switches were 3.8, 8.1 and 5.0 ms. The disabled idle median of 682.1 versus 675.1 MiB missed the sub-1% target by about 0.04 percentage points. Disabled at 50 tabs added 1.3%. No general speedup is established.

The accelerated series starts a fresh browser per size, loads all fixtures together and advances only the manager clock by 150 minutes, then one minute per pass. It uses real memory, process topology, actor checks, native discards and a four-second settling period. This measures a common expired endpoint. It cannot establish typical savings after 15 minutes or how quickly each mode reaches it. Per-mode differences at that endpoint are small. All three preset deadlines have expired. The disabled controls demonstrate natural settling. The spread between that all-at-once workload and progressive loading makes a cross-protocol percentage against loaded b5 descriptive only. The 10, 20 and 50 tab Balanced medians finished 7.7%, 12.7% and 25.4% below the b5 progressive loaded figures, short of the aspirational ranges. Relative to the same accelerated workload with Memory Saver off, the differences were 21.4%, 20.7% and 33.2%.

Matched residency is a separate native control. All 20 fixtures stay loaded for 30 seconds before explicitly retaining the same five pages in each browser, including both video fixtures. Measure again after ten seconds. Idle CPU uses the change in process-tree CPU over 125 seconds as a percentage of one logical core. Process exits can distort this measure. The initial run overlapped other work. A quieter repeat after the rename showed b5 at 2.999%, off at 3.336% and Balanced at 3.136%. These single observations support no CPU or battery claim.

The external workload allocates 128 MiB in the Python process after additional headroom checks. Available RAM fell from 2,616 to 2,489 MiB. After expiry and 19 discards, private commit went from 1,121 to 796 MiB and to 728 MiB after release. The pressure state remained moderate after release. This tests contention with expired tabs. It cannot isolate the effect of pressure or prove recovery from a critical state. Hysteresis and severe thresholds use deterministic tests. Normal runs stop below 1 GiB free physical RAM or 2 GiB commit headroom. No deliberate near-OOM run was attempted.

## Reproduction

From tools/benchmarks/memory with the existing Python dependencies, use executable paths in place of the uppercase names. Run each series separately. The report generator expects its input filenames as shown. Results append, so start with an empty directory for each campaign.

```sh
python sweep.py ff=FIREFOX zen=ZEN b5=B5 --runs 5 --out control.jsonl
python sweep.py disabled=B6 conservative=B6 balanced=B6 aggressive=B6 --runs 5 --modes --out modes.jsonl
python sweep.py b5=B5 disabled=B6 balanced=B6 --runs 5 --modes --out paired.jsonl
python sweep.py balanced=B6 --full --modes --out hundred.jsonl
python matched.py ff=FIREFOX zen=ZEN b5=B5 disabled=B6 balanced=B6 --out matched.jsonl
python matched.py balanced=B6 disabled=B6 b5=B5 --out quiet.jsonl
for n in 10 20 50
do
  python adaptive.py B6 --tabs "$n" --mode balanced disabled conservative aggressive --runs 5 --out expired.jsonl
done
python adaptive.py B6 --spaces 5 --tabs 50 --runs 5 --out multispace.jsonl
python adaptive.py B6 --tabs 20 --pressure --out external.jsonl
python adaptive.py B6 --minimize --minutes 60 --out hour.jsonl
python adaptive.py B6 --tabs 2 --cycles 500 --out cycles.jsonl
python adaptive.py B6 --tabs 2 --spaces 2 --cycles 200 --out cycles.jsonl
python adaptive.py B6 --tabs 2 --split --cycles 100 --out cycles.jsonl
python adaptive.py B6 --tabs 2 --cycles 500 --diagnostic --out recovery.jsonl
python lifecycle.py b6=B6 --only windows settings --limit 100 --diagnostic --no-tracking --out lifecycle.jsonl
python verify_adaptive.py B6
python recover_adaptive.py B6
python live.py B6 --extended --runs 1 --out public.jsonl
python b6_results.py . results/b6
```

Only the recovery script intentionally terminates a launched disposable browser. Each cycle test advances inactivity to get past restore grace. Workspace cycles alternate between two one-page workspaces. Split cycles first assert that automatic reclamation leaves a pair intact, then unsplit and restore a single page. Selection time includes command transport and polling for the fixture title. Cycle p95 and p99 use nearest rank. Diagnostics collect memory reporters with automation window tracking disabled. The tests do not trim working sets or force collection.

## Coverage and limits

The public-site sample validated the expected host, title, body, completed navigation and HTTP 200 on nine of twelve pages. Wikipedia, GitHub, MDN, Python documentation, NASA, Hacker News, Mozilla, BBC News and Reddit passed. YouTube and Excalidraw failed the body check. Wikimedia Commons failed the title check. All three returned HTTP 200. The excluded samples are inconclusive. No YouTube playback or network improvement is claimed. Local looping video was separately confirmed playing and protected with paused-media protection disabled.

System memory, private working set, total RSS, process breakdown, handles and CPU are in the raw samples. Shared GPU use, battery, hardware wakeups and compositor-native scroll latency were not measured in this headless comparison. One minimized hour is also the background endurance run, with no separate non-minimized hour. Repeat on native artifacts under controlled foreground load before extrapolating.
