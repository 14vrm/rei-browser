"""Measure fresh-profile automation readiness and quiet browser tree costs on Windows."""
import argparse
import csv
import statistics
import tempfile
import time

import psutil
from browser import Browser
from run import guard, sample, M


def counters(browser):
    processes = [browser.root, *browser.root.children(recursive=True)]
    result = {}
    for process in processes:
        cpu = process.cpu_times()
        result[process.pid, process.create_time()] = cpu.user + cpu.system
    return result


def trial(exe):
    guard()
    with tempfile.TemporaryDirectory() as profile:
        browser = Browser(exe, profile, headless=True)
        try:
            time.sleep(10)
            guard()
            start = time.monotonic()
            initial = counters(browser)
            time.sleep(15)
            final = counters(browser)
            elapsed = time.monotonic() - start
            guard()
            memory = sample(browser)
            if not memory["commit"]:
                raise RuntimeError("Windows private commit unavailable")
            # Missing processes would bias the CPU delta. Keep the other metrics.
            cpu = None
            if initial.keys() == final.keys():
                cpu = round(100 * sum(final[k] - v for k, v in initial.items()) / elapsed, 3)
            return dict(display=browser.identity["display"], ready_ms=browser.latency,
                        private_MiB=round(memory["commit"]/M, 2), processes=memory["count"],
                        cpu_percent_core=cpu)
        finally:
            browser.close()


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out")
    cli.add_argument("--control", required=True)
    cli.add_argument("--candidate", required=True)
    args = cli.parse_args()
    results = []
    with open(args.out, "x", newline="", encoding="utf8") as stream:
        for i in range(5):
            for build in ("control", "candidate")[::1 if i % 2 == 0 else -1]:
                row = dict(pair=i+1, build=build, **trial(getattr(args, build)))
                if not results:
                    writer = csv.DictWriter(stream, fieldnames=list(row), lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                stream.flush()
                results.append(row)
        for key in ("ready_ms", "private_MiB", "cpu_percent_core"):
            for build in ("control", "candidate"):
                series = [r[key] for r in results if r["build"] == build and r[key] is not None]
                print(key, build, len(series), statistics.median(series) if series else None)


if __name__ == "__main__":
    main()
