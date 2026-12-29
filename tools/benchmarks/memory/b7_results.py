"""Generate b7 workspace charts from sanitized paired observations."""
import csv
import statistics
from pathlib import Path

HERE = Path(__file__).resolve().parent
COLORS = {"control": "#355575", "candidate": "#8052be"}


def draw(source, output, names):
    data = []
    for path in sorted(source.glob("spaces-*.csv"), key=lambda p: int(p.stem.split("-")[1])):
        with path.open() as stream:
            groups = list(csv.DictReader(stream))
        for build in COLORS:
            rows = [r for r in groups if r["build"] == build]
            if sorted(int(r["pair"]) for r in rows) != list(range(1, 6)):
                raise ValueError(f"Expected five observations for {build}")
        data.append((int(path.stem.split("-")[1]), groups))
    if not data:
        raise ValueError("No results")
    metrics = [
        ("Loaded private memory", "loaded_MiB", "MiB"),
        ("After inactivity", "aged_MiB", "MiB"),
        ("After one restore", "restored_MiB", "MiB"),
        ("Time to restore", "restore_ms", "ms"),
        ("Loaded parent", "loaded_parent_MiB", "MiB"),
        ("Loaded content", "loaded_content_MiB", "MiB"),
    ]
    render(data, metrics, output, names)


def diagnostics(source, output, names, suffix):
    data = {}
    for prefix in ("idle", "cross"):
        path = source/f"{prefix}-{suffix}.csv"
        if prefix == "cross" and suffix == "compiled":
            path = source/"compiled/spaces-2.csv"
        with path.open() as stream:
            rows = list(csv.DictReader(stream))
        for build in COLORS:
            if sorted(int(r["pair"]) for r in rows if r["build"] == build) != list(range(1, 6)):
                raise ValueError(f"Incomplete {prefix} trials for {build}")
        data[prefix] = rows
    # The two fixtures have different startup states. Do not join them by pair.
    metrics = [
        ("Fresh profile to automation ready", "ready_ms", "ms"),
        ("Fresh profile private memory", "private_MiB", "MiB"),
        ("Background CPU", "cpu_percent_core", "% of a core"),
        ("Cross-workspace document ready", "restore_ms", "ms"),
        ("Workspace switch", "switch_ms", "ms"),
        ("Tab selection", "select_ms", "ms"),
    ]
    render([("idle", data["idle"]), ("2 spaces", data["cross"])], metrics, output, names)


def render(data, metrics, output, names):
    height = 80 + max(sum(key in rows[0] for _, rows in data) for _, key, _ in metrics)*75
    svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 900 {125+3*height}">',
           '<title>Workspace trials. Bars show medians and dots show each observation.</title>',
           '<rect width="100%" height="100%" fill="#faf8ff"/>',
           '<g font-family="Segoe UI, sans-serif" fill="#292239" font-size="14">',
           '<text x="28" y="35" font-size="22" font-weight="600">Workspace trials on Windows</text>',
           '<text x="28" y="60">Five pairs per workload. Bars show medians. Dots show all trials. Each chart starts at zero.</text>']
    for i, (build, color) in enumerate(COLORS.items()):
        x = 28 + i*340
        svg.append(f'<rect x="{x}" y="80" width="14" height="14" rx="3" fill="{color}"/>')
        svg.append(f'<text x="{x+22}" y="92">{names[i]}</text>')
    for index, (label, key, unit) in enumerate(metrics):
        x = 28 + (index % 2)*440
        y = 133 + (index // 2)*height
        maximum = max((float(r[key]) for _, rows in data for r in rows if r.get(key)), default=0)
        scale = 255/(maximum or 1)
        svg.append(f'<text x="{x}" y="{y}" font-size="17" font-weight="600">{label} ({unit})</text>')
        for j, (count, rows) in enumerate((c, r) for c, r in data if key in r[0]):
            ypos = y + 30 + j*75
            caption = f"{count} spaces" if isinstance(count, int) else count
            svg.append(f'<text x="{x}" y="{ypos}">{caption}</text>')
            for k, (build, color) in enumerate(COLORS.items()):
                values = [float(r[key]) for r in rows if r["build"] == build and r[key]]
                if not values:
                    continue
                median = statistics.median(values)
                h = ypos + k*22
                svg.append(f'<rect x="{x+81}" y="{h-10}" height="12" width="{scale*median:.1f}" fill="{color}" rx="3"/>')
                svg.append(f'<text x="{x+349}" y="{h+1}">{median:.1f}</text>')
                for v in values:
                    svg.append(f'<circle cx="{x+81+v*scale:.1f}" cy="{h-4}" r="3" fill="{color}" stroke="#fff"><title>{v} {unit}</title></circle>')
    output.write_text("\n".join(svg+["</g></svg>"])+"\n", encoding="utf8")


if __name__ == "__main__":
    draw(HERE/"results/b7", HERE.parents[2]/"docs/b7-images/workspaces.svg",
         ["b6 ThinLTO", "b7 resource overlay on b6"])
    draw(HERE/"results/b7/compiled", HERE.parents[2]/"docs/b7-images/compiled-workspaces.svg",
         ["b6 ThinLTO", "b7 ThinLTO"])
    for suffix, label in [("overlay", "b7 resource overlay on b6"), ("compiled", "b7 ThinLTO")]:
        if (HERE/f"results/b7/idle-{suffix}.csv").exists():
            diagnostics(HERE/"results/b7", HERE.parents[2]/f"docs/b7-images/{suffix}.svg",
                        ["b6 ThinLTO", label], suffix)
