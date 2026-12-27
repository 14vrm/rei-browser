"""Compare benchmark files. Only trusted, generated JSONL belongs here."""
import argparse
import collections
import gzip
import html
import json
import statistics as st
from pathlib import Path

MB=1024**2
order=["162.0.2","1.28b","b4","b5"]
labels=["Firefox 162.0.2","Zen 1.28b","Rei b4","Rei b5"]
metrics=["privateWS","commit","peak","cpu","load_ms","switch_frame_ms","startup_ms"]
names=["Private working set (MiB)","Private commit (MiB)","Sampled peak private commit (MiB)",
       "Process CPU (% of one core)","Batch load (ms)","Switch to second animation frame (ms)","Startup to automation (ms)"]


def metric(x,key):
    first,last=x["samples"][0],x["samples"][-1]
    if key=="peak":return max(s["commit"] for s in x["samples"])/MB
    if key=="cpu":
        elapsed=last["t"]-first["t"]
        if elapsed and first["count"]==last["count"] and last["cpu"]>=first["cpu"]:
            return 100*(last["cpu"]-first["cpu"])/elapsed
        return None
    if key=="startup_ms" and x["phase"]!="startup":return None
    if key=="privateWS" and not last.get("rss"):return None
    return last[key]/MB if key in ("privateWS","commit") else x.get(key)


def display(values):
    if not values:return "—"
    return f"{st.median(values):.1f} ({min(values):.1f}–{max(values):.1f})"


def rows(files):
    for f in files:
        with (gzip.open if f.suffix == ".gz" else open)(f,"rt",encoding="utf8") as stream:
            yield from map(json.loads,stream)


def section(title,inputs):
    lines=["## "+title,""]
    data=list(inputs)
    for key,name in zip(metrics,names):
        lines+=["### "+name,"","| Phase | "+" | ".join(labels)+" | b5 reduction vs b4 |",
                "|---|---:|---:|---:|---:|---:|"]
        for phase in dict.fromkeys(x["phase"] for x in data):
            groups=[[v for x in data if x["identity"]["display"]==ver and x["phase"]==phase
                     and (v:=metric(x,key)) is not None] for ver in order]
            if not any(groups): continue
            change="—"
            if groups[2] and groups[3] and (baseline:=st.median(groups[2])):
                change=f"{100*(baseline-st.median(groups[3]))/baseline:+.1f}%"
            lines.append(f"| {phase} | "+" | ".join(map(display,groups))+f" | {change} |")
        lines.append("")
    return lines


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("directory",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    data=list(rows(sorted([*a.directory.glob("*.jsonl"), *a.directory.glob("*.jsonl.gz")])))
    lines=["# Measurements by workload","","Median (min–max). Positive change means lower. A dash indicates unavailable data.",
           "CPU is the observed delta between samples with equal process counts. Process churn may bias it.",""]
    for mode in ("default","matched"):
        group=[d for d in data if d.get("mode")==mode and d.get("series","short")=="short"]
        if group:lines+=section(mode.title()+" settings",group)
    output=['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="1220" viewBox="0 0 960 1220">',
            '<rect width="960" height="1220" fill="#faf8ff"/>',
            '<g font-family="Segoe UI, sans-serif" fill="#302848"><text x="32" y="44" font-size="26">Rei b5 · Desktop memory</text>']
    def label(x,y,text):
        output.append(f'<text x="{x}" y="{y}" font-size="15">{html.escape(text)}</text>')
    y=90
    for key in ("privateWS","commit","peak","cpu"):
        maximum=max([1]+[n for r in data if r.get("mode")=="default" and
                     r.get("series","short")=="short" and r["phase"] in ("idle","10","50","closed")
                     and (n:=metric(r,key)) is not None])
        label(32,y,names[metrics.index(key)]+" · median by phase")
        y+=30
        for j,phase in enumerate(("idle","10","50","closed")):
            x=32+j*231
            label(x,y,phase if not phase.isdigit() else phase+" tabs")
            for i,v in enumerate(order):
                values=[n for r in data if r.get("mode")=="default" and r.get("series","short")=="short"
                        and r["phase"]==phase and r["identity"]["display"]==v and (n:=metric(r,key)) is not None]
                if not values:continue
                n=st.median(values)
                yy=y+21+i*49
                label(x,yy,labels[i]+f"   {n:.1f}")
                color=["#b28263","#577d99","#b69ccd","#674ba2"][i]
                output.append(f'<rect x="{x}" y="{yy+6}" rx="4" width="{202*n/maximum:.2f}" height="10" fill="{color}"/>')
        y+=244
    output.append("</g></svg>")
    a.out.mkdir(exist_ok=True,parents=True)
    (a.out/"comparison.svg").write_text("\n".join(output),encoding="utf8")
    for mode in ("hardware","enhanced"):
        group=[d for d in data if d.get("mode")==mode and d.get("series")=="short"]
        if not group:continue
        lines += ["## "+mode.title()+" overhead relative to b5 defaults","",
                  "| Phase | Commit (MiB) | Change vs default | CPU (% core) | Default CPU |",
                  "|---|---:|---:|---:|---:|"]
        for phase in ("idle","10","20","50","closed"):
            default=[d for d in data if d.get("mode")=="default" and d.get("series","short")=="short"
                     and d["identity"]["display"]=="b5" and d["phase"]==phase]
            selected=[x for x in group if x["phase"]==phase]
            if not selected or not default:continue
            mem=st.median(metric(x,"commit") for x in selected)
            base=st.median(metric(x,"commit") for x in default)
            def cpu(rows):
                return display([v for r in rows if (v:=metric(r,"cpu")) is not None])
            lines.append(f"| {phase} | {mem:.1f} | {100*(mem-base)/base:+.1f}% | {cpu(selected)} | {cpu(default)} |")
        lines.append("")
    long=[d for d in data if d.get("series")=="long"]
    if long:
        lines+=section("Background and recovery",long)
    def comparison(title, entries):
        lines.extend(["## "+title,"","| Metric | "+" | ".join(labels)+" |","|---|---:|---:|---:|---:|"])
        for name,values in entries.items():
            lines.append("| "+name+" | "+" | ".join(display(values[v]) for v in order)+" |")
        lines.append("")

    counts=collections.defaultdict(lambda:collections.defaultdict(list))
    gecko=collections.defaultdict(lambda:collections.defaultdict(list))
    jit=collections.defaultdict(lambda:collections.defaultdict(list))
    multi=collections.defaultdict(lambda:collections.defaultdict(list))
    for d in data:
        if d.get("mode")=="default" and d.get("series","short")=="short":
            build=d["identity"]["display"]
            for key in ("loaded","unloaded"):
                counts[d["phase"]+" · "+key][build].append(d["tabs"][key])
            if d["phase"]=="50":
                for key in ("explicit","heap-allocated","unclassifiedEstimate","window-objects","js-non-window","gfx","images"):
                    if key in d.get("gecko",{}):
                        gecko[key][build].append(d["gecko"][key]/MB)
        if "stats" in d and "steady" in d:
            for key in ("first","steady","frame"):
                jit[key+" (ms)"][d["build"]].append(d[key])
            for stage in d["stats"]:
                for key in ("code/baseline","code/ion","jit-scripts","runtime/jit-lazylink"):
                    if key in stage["bytes"]:
                        jit[stage["phase"]+" · "+key+" (KiB)"][d["build"]].append(stage["bytes"][key]/1024)
        if d.get("task") and "error" not in d["result"] and d["result"].get("supported",True):
            multi[d["task"]+" · commit (MiB)"][d["build"]].append(d["after"]["commit"]/MB)
            if d["task"]=="undo":
                multi["Undo · ms to SSTabRestored"][d["build"]].append(st.median(d["result"]["times"]))
    comparison("Default workload tab counts",counts)
    comparison("Gecko reports at 50 tabs (MiB, overlapping categories)",gecko)
    if multi:comparison("Windows, workspaces and undo",multi)
    if jit:comparison("Dashboard and JIT memory reports",jit)
    lines+=["## Process distribution at 50 tabs","",
        "Groups use the executable arguments available to the operating system. Other includes unrecognized roles and launchers. Content can include extensions.","",
        "| Group · private commit (MiB) | "+" | ".join(labels)+" |","|---|---:|---:|---:|---:|"]
    groups=collections.defaultdict(list)
    for d in data:
        if d.get("mode")=="default" and d.get("series","short")=="short" and d["phase"]=="50":
            for role,entry in d["samples"][-1]["groups"].items():
                groups[(role,d["identity"]["display"])].append(entry["commit"]/MB)
    for role in sorted({k[0] for k in groups}):
        lines.append("| "+role+" | "+" | ".join(display(groups[(role,v)]) for v in order)+" |")
    stress=collections.defaultdict(list)
    for d in data:
        if d.get("scenario") and d.get("sample") and "live" not in d:
            stress[(d["scenario"],d["build"])].append(d)
    lines+=["","## Lifecycle batches","",
        "Endpoints before reclamation. A rise is not proof of a leak. Bars show commit across equal batches within a row.","",
        "| Operation | Build | Cycles | Initial MiB | End MiB | Peak MiB | Trend |","|---|---|---:|---:|---:|---:|---|"]
    for (name,version),items in sorted(stress.items()):
        values=[d["sample"]["commit"]/MB for d in items]
        trend="".join("▁▂▃▄▅▆▇█"[round((v-min(values))*7/max(1,max(values)-min(values)))] for v in values)
        lines.append(f"| {name} | {version} | {items[-1]['cycles']} | {values[0]:.1f} | {values[-1]:.1f} | {max(values):.1f} | {trend} |")
    (a.out/"measurements.md").write_text("\n".join(lines)+"\n",encoding="utf8")
