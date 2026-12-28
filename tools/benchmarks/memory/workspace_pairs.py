"""Alternate short balanced workspace trials. Use a new data directory for each build pair."""
import argparse
import csv
import json
from pathlib import Path
import statistics
import subprocess
import sys
import time

import psutil
from run import M, commit_headroom

SCENARIOS = {2: 10, 5: 50, 10: 100, 20: 100}
BUILDS = ("control", "candidate")


def measure(args):
    args.out.mkdir(parents=True, exist_ok=False)
    for groups in args.spaces:
        n = SCENARIOS[groups]
        for trial in range(5):
            for build in BUILDS[::1 if trial % 2 == 0 else -1]:
                commit, ram = {10: (3400, 2200), 50: (3900, 2650), 100: (4800, 3200)}[n]
                deadline = time.monotonic() + 120
                while commit_headroom() < commit*M or psutil.virtual_memory().available < ram*M:
                    if time.monotonic() >= deadline:
                        raise MemoryError("Insufficient reserve. Keep partial trials separate.")
                    time.sleep(5)
                subprocess.run([
                    sys.executable, str(Path(__file__).with_name("adaptive.py")), getattr(args, build),
                    "--tabs", str(n), "--spaces", str(groups),
                    *(["--cross-workspace"] if args.cross_workspace else []),
                    *(["--trace-restore"] if args.trace_restore else []),
                    "--out", str(args.out / f"{build}-{groups}-{trial}.jsonl"),
                ], check=True)


def summarize(path, groups, cross=False):
    rows = []
    for trial in range(5):
        for build in BUILDS:
            data = [json.loads(line) for line in (path / f"{build}-{groups}-{trial}.jsonl").read_text().splitlines()]
            if [r["stage"] for r in data] != ["loaded", "aged", "restored"]:
                raise ValueError("Incomplete run")
            loaded, aged, restored = data
            if cross and restored.get("changed_workspace") is not True:
                raise ValueError("Missing cross-workspace evidence")
            if any(r["state"]["total"] != SCENARIOS[groups] or r["state"]["selected"] or
                   r["workspaces"] != groups or r["mode"] != "balanced" for r in data):
                raise ValueError("Non-equivalent fixture")
            pending = aged["state"]["pending"]
            if loaded["state"]["pending"] or not pending or restored["state"]["pending"] >= pending:
                raise ValueError("Invalid tab lifecycle")
            rows.append([build, trial+1, pending, *[round(r["sample"]["commit"]/M, 2) for r in data],
                         restored["latency"][0], *[round(loaded["sample"]["groups"][k]["commit"]/M, 2)
                                                   for k in ("browser", "tab")]])
            if cross:
                rows[-1].extend(round(restored[k], 3) for k in ("switch_ms", "select_ms", "command_ms"))
    keys = ["build", "pair", "aged_pending", "loaded_MiB", "aged_MiB", "restored_MiB",
            "restore_ms", "loaded_parent_MiB", "loaded_content_MiB"]
    if cross:
        keys.extend(["switch_ms", "select_ms", "command_ms"])
    with (path / f"spaces-{groups}.csv").open("w", newline="") as output:
        csv.writer(output, lineterminator="\n").writerows([keys, *rows])
    for i, key in enumerate(keys[2:], 2):
        series = [[r[i] for r in rows if r[0] == b] for b in BUILDS]
        med = list(map(statistics.median, series))
        print(key, [(min(s), statistics.median(s), max(s)) for s in series],
              f"{100*(med[1]/med[0]-1):+.2f}%" if med[0] else "n/a")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out", type=Path)
    cli.add_argument("--cross-workspace", action="store_true")
    cli.add_argument("--trace-restore", action="store_true")
    cli.add_argument("--control")
    cli.add_argument("--candidate")
    cli.add_argument("--spaces", type=int, nargs="+", choices=SCENARIOS, default=[2, 5, 10, 20])
    options = cli.parse_args()
    if options.control or options.candidate:
        if not options.control or not options.candidate:
            cli.error("Supply both executables or neither to summarize existing files")
        measure(options)
    for count in options.spaces:
        summarize(options.out, count, options.cross_workspace)
