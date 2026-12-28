# b7 Tor verification

Production availability is false. The [release criteria](tor-window.md) still apply on every target.

| Gate | Evidence | Status |
| --- | --- | --- |
| No helper or background daemon | rlib only. No bin target, public listener, runtime constructor at load or bootstrap command. | Source review only |
| Ownership and lifecycle | Windows Rust test with five owners. Zero, invalid action, second start, stale stop and repeated stop refused. Temporary directories removed after normal stop. | Passed outside Gecko |
| Profile and controller | 14 Node cases including cancellation, bootstrap failure, crash, invalid listener, boundary loss and failed preference writes | Simulated |
| IPC and process isolation | Patch check on pinned archive. Independent process test and session state checks included. | Native execution pending |
| Component verification | Locked Cargo checksums and archive digest. No signed integrated package. | Blocked |
| OS isolation and network traces | No live bootstrap, relay, destination, DNS or external browsing. No OS egress policy verified. | Untested on all targets |
| Profile separation, crashes and operator review | No crash-safe directory broker, live cross-window traces or independent sign-off | Blocked |

## Reproduction

On a clean checkout with Rust 1.95 and Python with psutil installed, run

    cargo test --locked --features test-sqlite --manifest-path src/ipc/rei_arti/Cargo.toml -- --nocapture
    python tools/benchmarks/memory/arti.py
    node --test scripts/test-rei-tor.mjs
    python scripts/arti_gecko.py engine

The last command checks the patch against an imported, unmodified engine. Only in a disposable source tree, add --stage to apply the experimental integration and run mach vendor rust. Treat any error as a failed build gate. Discard the disposable tree on failure. Review the complete Cargo.lock, license changes, Gecko native SQLite version, enabled features and platform sources before a diagnostic build. Never enable test-sqlite in Gecko. After a successful diagnostic build run mach gtest TestUtilityProcess.ReiArtiIndependentLifecycle and the complete utility suite. A storage denial must be investigated without granting broad file access.

## Windows offline resource series

Rust 1.95, unoptimized test profile, debug information disabled. Each phase sleeps three seconds, with one two-second CPU sample starting after 250 ms. Times exclude the quiet interval. Values below are for the Rust test process only. No browser, IPC, relay traffic or network bootstrap is included.

| Cycle | Initialize ms | Close ms | Idle private bytes | Closed private bytes | Idle CPU % of a core |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 62.126 | 9.903 | 2830336 | 2514944 | 0.0 |
| 2 | 42.592 | 6.281 | 2945024 | 2600960 | 0.0 |
| 3 | 52.281 | 6.559 | 3182592 | 2928640 | 0.0 |
| 4 | 37.618 | 13.393 | 3170304 | 2850816 | 0.0 |
| 5 | 46.536 | 7.419 | 3289088 | 2965504 | 0.0 |

Baseline 1748992 private bytes. Median open 46.536 ms, close 7.419 ms, idle private 3170304 bytes. The fifth close left 1216512 bytes above baseline. Sampling precision limits CPU results. This short series cannot establish leak freedom. A preliminary run with the earlier test SQLite under memory pressure had a 559.231 ms outlier and two invalid zero RSS samples. Exclude it from comparisons. No prior standalone binary was benchmarked. Startup with Tor unused, package size, integrated compilation cost, process RAM and network readiness have no verified measurements yet.
