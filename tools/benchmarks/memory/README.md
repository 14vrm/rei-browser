# Running Rei memory benchmarks

These are developer diagnostics. Run only against a trusted local binary.
Use Python 3.11 or newer, psutil and imageio-ffmpeg. The recorded Windows
environment used Python 3.15, psutil 7.2.2 and imageio-ffmpeg 0.8.2. Each
launch creates a temporary test profile and enables privileged Marionette
on a random loopback port only for that child process. Run on an isolated
test machine with no untrusted local processes. Never supply a user profile.

Run from this directory, substituting full executable paths for the names.

```sh
python -m pip install psutil imageio-ffmpeg
python run.py FIREFOX ZEN B4 B5 --out data/cold.jsonl --internal --runs 3 --headless --settle 4
python run.py FIREFOX ZEN B4 B5 --warm --matched --out data/warm.jsonl --internal --runs 3 --headless --settle 4
python run.py B5 --long --out data/endurance.jsonl --internal --runs 3 --headless --settle 4
python run.py B5 --protection hardware --out data/hardware.jsonl --internal --headless --settle 4
python run.py B5 --protection enhanced --out data/enhanced.jsonl --internal --headless --settle 4
python stress.py B5 --out data/stress.jsonl
python sessions.py B5
python diagnose.py B5 --count 15 --scenario windows
python capture.py B5 private-screenshots
python report.py data results
```

Create the data directory first. Use a clean output directory per experiment.
Output files append so a retry can be inspected before inclusion. Run a
single browser at a time. Inspect the logs for incomplete scenarios.
Check the executable SHA-256, application version, display version and build
ID on every run. For CI packages also verify application.ini SourceStamp.
Cold means new profile, with the system file cache left alone. Warm primes
the same disposable profile once before measuring. Matched mode sets tracking
protection on and disk HTTP caching off. Other policies remain native. The
recorded cold/default and warm/matched series confound these two factors.
Omit --matched or --warm separately to isolate them.

## Interpretation

Sampling starts when automation is ready. Timing includes connection polling.
Each phase has a first sample and a sample about every two seconds until
settled. Peak is the maximum observed during the phase. Loading time runs
until every fixture reports its load event, including all images. The test
opens workload tabs alongside one initial tab. The loopback fixture is one
origin with multiple page shapes. It does not approximate a cross-site process
count. Hidden video may be throttled. Two chrome animation frames approximate
a tab switch, without measuring display presentation or input latency.

Windows uses private committed bytes and unique resident bytes from psutil.
Working sets summed across processes double-count shared pages. Only use
summed RSS for diagnosis. Linux uses USS and PSS. Windows-specific commit and
fault fields are unavailable on Linux. Process groups use command-line role
tokens, without storing command lines. Access-denied or exited processes
can cause undercounts. Group medians need not sum to the total median.
CPU deltas apply only within samples with equal process counts.

The memory reporter collects anonymized totals after phase samples. Explicit
is the sum of reported explicit paths. Where available the separate estimate
adds the difference between heap allocation and classified heap bytes.
DOM and JS path totals can overlap other groups. The stress script uses
three-second batch settles. Only diagnose.py requests forced minimization.
It is separate from the comparison. Do not commit full Gecko report paths,
profile files, raw browser screenshots containing user data or network logs.

## Additional diagnostic runs

```sh
python jit.py FIREFOX ZEN B4 B5 > jit.jsonl
python multi.py FIREFOX ZEN B4 B5 > multi.jsonl
python media.py B5 > media.jsonl
python diagnose.py B5 --count 15 --pause-tracking > paused.jsonl
```

Place JIT and multi-window results beside the other JSONL files. Keep
media checks separate from the performance data. JIT captures anonymized memory paths, elapsed
times in ms and a synthetic checksum. Multi opens two additional windows,
creates three empty workspaces when supported and times five undo operations
to SSTabRestored. These are independent profiles. Media exercises a local
WebM, an offline audio buffer and an offer without ICE servers, without
requesting screen or device access. Check the individual booleans.

The paired window diagnostic pauses the test driver's context map in one
process to separate automation retention from actual extra tabs. It uses no
driver window-selection commands after pausing. Run the default diagnostic
as well. Both collect memory after forced minimization and wait beyond the
startup restoration timer for a final sample.
## Visible real-site runs

Run with no personal profile open in these test processes. Both scripts
create separate temporary profiles with first-run prompts suppressed.
They navigate to real public websites and consume network bandwidth.
The YouTube probe mutes the HTML video and selects Reject all for
optional cookies when that choice is available. It cannot sign in or
continue through an interactive challenge.

```sh
python live.py B5 B4 --runs 3 --out results/live/web.jsonl
python youtube.py B4 B5 --clip splashdown --runs 4 --out results/live/youtube.jsonl
python youtube.py B4 B5 --clip apollo --runs 4 --out results/live/youtube.jsonl
python live_report.py results/live
```

Choose an empty output directory for new measurements. The JSONL writers
append to existing files. A failed video attempt with the correct destination
is retained. The development runs that targeted the wrong URL and incomplete
driver trials were excluded. Automatic video quality changed during the tests.
These scripts leave system volume unchanged. They only measure video playback,
without judging audio quality or DRM compatibility.

## Incremental memory and lifecycle checks

Run these separately on an otherwise idle machine. Labels identify binaries
or resource overlays even when their display versions match. Keep each output
path unique because the runners append completed checkpoints.

```sh
python test_sweep.py
python sweep.py ff=FIREFOX zen=ZEN b4=B4 original=B5 revised=NEW --full --diagnostic --out full.jsonl
python sweep.py ff=FIREFOX zen=ZEN b4=B4 original=B5 revised=NEW --runs 5 --out short.jsonl
python lifecycle.py original=B5 revised=NEW --only windows private settings splits switches restore tabs pins --no-tracking --diagnostic --out cycles.jsonl
python replay.py b4=B4 original=B5 revised=NEW --runs 5 --out replay.jsonl
```

The sweep verifies every numbered fixture document, live window global, title
and pending state, both before and after settling. The initial blank tab is
outside the workload. Marginal commit is the change between adjacent endpoints
divided by the number of added tabs. Peak is sampled during settling. The
full run adds intermediate milestones and changes time since startup, so
compare at equal cadence. Diagnostic rows add anonymized memory reporters
and session-state byte counts after the OS samples. Serialized length is a
proxy, not the heap cost of session history. Reporter paths overlap, including
JIT code, DOM and window objects. Do not add these to private commit.
The lifecycle runner uses a single pair of workspaces for switch tests.
Stopping driver tracking is a diagnostic control for retained windows.
Neither sweep nor lifecycle forces collection, minimizes a window or trims a working set.

Replay captures the public HTML once per invocation and serves it locally
without site scripts, images, external styles or credentials. Only timings
and digests are recorded. A replay helps isolate document loading and
layout, but cannot explain third-party execution or regional live responses.

Use distinct output files. All runners append, and two b5 resource overlays can
share the same executable hash. Record the source commit and unique label.

    python records.py original=OLD final=NEW > worker.jsonl
    python sweep.py original=OLD final=NEW --delay 45 --out delayed.jsonl
    python sweep.py original=OLD final=NEW --visible --diagnostic --out visible.jsonl
    python playback.py original=OLD final=NEW --height 720 --clip splashdown --out video.jsonl

The record probe requires exact agreement with CanonicalJSON, including the
last update and tombstones. It reports five timed calls after a warmup.
The visible tests may take focus. Windows PDH reports shared GPU storage
separately. A missing decoder counter is unknown. The video probe requires
four ready background documents and 120 seconds of elapsed and played time at
the requested height. Repeat with 1080 and 1440 where offered. A valid interval
alone does not establish matched codec, hardware decoding or audio sync.
Compare only confirmed matching formats, rates, acceleration and viewports.

For post-window measurements, use a distinct recovery file. The delay option
starts cycles after the startup deadline for a separate timing control.

    python lifecycle.py final=NEW --only windows --diagnostic --no-tracking --limit 50 --out cycles.jsonl --recovery late.jsonl
    python lifecycle.py final=NEW --only windows --diagnostic --no-tracking --delay 15 --limit 50 --out delayed-cycles.jsonl --recovery delayed-late.jsonl
