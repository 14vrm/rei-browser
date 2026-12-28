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
    height = 80 + len(data)*75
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
        maximum = max(float(r[key]) for _, rows in data for r in rows)
        scale = 255/maximum
        svg.append(f'<text x="{x}" y="{y}" font-size="17" font-weight="600">{label} ({unit})</text>')
        for j, (count, rows) in enumerate(data):
            ypos = y + 30 + j*75
            svg.append(f'<text x="{x}" y="{ypos}">{count} spaces</text>')
            for k, (build, color) in enumerate(COLORS.items()):
                values = [float(r[key]) for r in rows if r["build"] == build]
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
