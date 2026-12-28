"""Sample only the Arti Rust test process. No Gecko or network bootstrap."""
import json
from pathlib import Path
import subprocess
import time

import psutil

ROOT = Path(__file__).resolve().parents[3]


def run():
    build = subprocess.check_output([
        "cargo", "test", "--locked", "--manifest-path", str(ROOT / "src/ipc/rei_arti/Cargo.toml"),
        "--features", "test-sqlite", "--lib", "--no-run", "--message-format=json",
    ], cwd=ROOT, text=True)
    binary, = [m["executable"] for m in map(json.loads, build.splitlines())
               if m.get("executable") and m["target"]["name"] == "rei_arti"]
    rows = []
    with subprocess.Popen([binary, "--ignored", "--exact", "tests::measure_offline", "--nocapture"],
                          stdout=subprocess.PIPE, text=True) as test:
        proc = psutil.Process(test.pid)
        for line in test.stdout:
            if not line.startswith("ARTI "):
                continue
            _, phase, *elapsed = line.split()
            time.sleep(.25)
            proc.cpu_percent()
            time.sleep(2)
            cpu = proc.cpu_percent()
            mem = proc.memory_info()
            rows.append(dict(phase=phase, transition_us=int(elapsed[0]) if elapsed else None,
                             cpu_one_core_pct=cpu, rss=mem.rss, private=getattr(mem, "private", None),
                             threads=proc.num_threads()))
        if test.wait() or [r["phase"] for r in rows] != ["baseline"] + ["idle", "closed"] * 5:
            raise RuntimeError("Incomplete Arti test run")
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    run()
