"""Export only aggregate two-workspace stress and post-workload metrics."""
import argparse
import csv
import json
from pathlib import Path
import statistics

M = 1024**2
BUILDS = ("control", "candidate")


def aggregate(folder):
    for mode, cycles in (("stress", 100), ("recovery", 200)):
        for build in BUILDS:
            lines = (folder / f"{mode}-{build}.jsonl").read_text().splitlines()
            rows = [json.loads(line) for line in lines]
            expected = ["loaded"] + ["cycles"] * (cycles//25)
            if mode == "recovery":
                expected += ["recovery"] * 3
            if [r["stage"] for r in rows] != expected:
                raise ValueError("Incomplete series")
            for i, r in enumerate(rows):
                if (r["workspaces"] != 2 or r["state"]["total"] != 2 or r["state"]["selected"]
                        or r["mode"] != "balanced" or r["state"]["pending"] or r.get("split")):
                    raise ValueError("Unexpected workload")
                if r["stage"] == "cycles" and (r["cycles"] != 25*i or len(r["latency"]) != 25):
                    raise ValueError("Missing activation")
                gecko = r.get("gecko", {})
                session = r.get("session", {})
                if mode == "recovery" and not (gecko and session):
                    raise ValueError("Diagnostic measurements required")
                yield dict(mode=mode, build=build, checkpoint=min(i*25, cycles),
                           rest_s=max(0, i-cycles//25)*30, elapsed_s=round(r["elapsed"], 2),
                           commit_MiB=round(r["sample"]["commit"]/M, 2),
                           parent_MiB=round(r["sample"]["groups"]["browser"]["commit"]/M, 2),
                           restore_ms=statistics.median(r["latency"]) if r.get("latency") else None,
                           heap_MiB=round(gecko["heap-allocated"]/M, 2) if gecko else None,
                           ghost=gecko.get("ghost-windows"), contexts=session.get("contexts"),
                           closed=session.get("closed"), session_bytes=session.get("sessionBytes"))


def plot(source, output):
    with source.open() as stream:
        records = list(csv.DictReader(stream))
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 540">',
           '<rect width="900" height="540" fill="#faf8ff"/>',
           '<g font-family="Segoe UI, sans-serif" fill="#292239" font-size="14">',
           '<text x="28" y="33" font-size="21">Two workspaces · private commit (MiB)</text>',
           '<text x="28" y="60" fill="#355575">b6 ThinLTO</text>',
           '<text x="180" y="60" fill="#8052be">b7 resource overlay on b6</text>']
    for index, (mode, label) in enumerate([("stress", "Normal run · completed cycles"),
                                          ("recovery", "Diagnostic · completed cycles, then quiet intervals")]):
        rows = [r for r in records if r["mode"] == mode]
        top = 112 + index*222
        sizes = [float(r["commit_MiB"]) for r in rows]
        low, high = int(min(sizes)//100)*100, int(max(sizes)//100+1)*100
        svg.append(f'<text x="28" y="{top-13}" font-weight="bold">{label}</text>')
        for step in range(3):
            y = top+70*step
            svg.append(f'<text x="21" y="{y+5}">{high-(high-low)*step//2}</text>')
            svg.append(f'<path d="M70 {y}H852" stroke="#dad6e4"/>')
        for build, color in zip(BUILDS, ("#355575", "#8052be")):
            values = [r for r in rows if r["build"] == build]
            points = []
            for j, row in enumerate(values):
                v = float(row["commit_MiB"])
                x, y = 70+j*782/(len(values)-1), top+140*(high-v)/(high-low)
                if build == "control":
                    tick = "+"+row["rest_s"]+"s" if int(row["rest_s"]) else row["checkpoint"]
                    svg.append(f'<text x="{x:.1f}" y="{top+163}" text-anchor="middle">{tick}</text>')
                points.append(f"{x:.1f},{y:.1f}")
                svg.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4" fill="{color}"><title>{v} MiB</title></circle>')
            svg.append(f'<polyline points="{" ".join(points)}" stroke="{color}" stroke-width="2" fill="none"/>')
    output.write_text("\n".join(svg+["</g></svg>"])+"\n", encoding="utf8")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--raw", type=Path)
    folder = cli.parse_args().raw
    here = Path(__file__).resolve().parent
    source = here / "results/b7/cycles.csv"
    if folder:
        rows = list(aggregate(folder))
        with source.open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    plot(source, here.parents[2]/"docs/b7-images/cycles.svg")
