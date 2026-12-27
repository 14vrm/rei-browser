"""Summarize the live.py and youtube.py numeric captures."""
import argparse
import json
from pathlib import Path
from statistics import median

MB=1024**2
builds=("b4","b5")


def table(title,rows,metrics):
    lines=["## "+title,"","| Metric | b4 | b5 | b5 change |","|---|---:|---:|---:|"]
    for name,fn in metrics:
        medians=[]
        cells=[]
        for version in builds:
            values=[v for row in rows if row["build"]==version and (v:=fn(row)) is not None]
            medians.append(median(values) if values else None)
            cells.append(f"{median(values):,.1f} ({min(values):,.1f}–{max(values):,.1f})" if values else "—")
        a,b=medians
        delta=f"{100*(b-a)/a:+.1f}%" if a and b is not None else "—"
        lines.append("| "+" | ".join([name,*cells,delta])+" |")
    return lines+[""]


def summarize(folder):
    rows=[json.loads(s) for s in (folder/"web.jsonl").read_text().splitlines()]
    pages=[dict(p,build=r["build"]) for r in rows for p in r["pages"]]
    good=[r for r in rows if len(r["pages"])==8 and all(p.get("valid") and p.get("scroll",{}).get("distance",0)>0 and
        p.get("status")==200 for p in r["pages"]) and r["tabs"]==dict(total=9,pending=0)]
    lines=["# Live Windows comparison","",
      f"{len(good)} of {len(rows)} complete runs met all page, scroll and tab checks. {sum(p.get('status')==200 for p in pages)} of {len(pages)} requests returned HTTP 200.",
      "Each cell shows the median and range. Negative change means a smaller value. Times include browser automation overhead. The comparisons use complete runs.",""]
    def per_page(r,key):
        v=[p[key] for p in r["pages"] if p.get(key) is not None]
        return median(v) if v else None
    lines+=table("Eight public pages",good,[
        ("Startup to automation (ms)",lambda r:r["startup"]),
        ("Total navigation time (ms)",lambda r:sum(p["elapsed"] for p in r["pages"])),
        ("First contentful paint (ms)",lambda r:per_page(r,"fcp")),
        ("Switch through two frames (ms)",lambda r:per_page(r,"switch")),
        ("Scroll frame interval (ms)",lambda r:median(p["scroll"]["median"] for p in r["pages"])),
        ("Median of worst scroll intervals (ms)",lambda r:median(p["scroll"]["worst"] for p in r["pages"])),
        ("Process CPU seconds during loading and scrolling",lambda r:r["loaded"]["cpu"]-r["initial"]["cpu"]),
        ("Settled CPU (% of one core)",lambda r:10*(r["settled"]["cpu"]-r["active"]["cpu"])
            if r["active"]["count"]==r["settled"]["count"] and r["settled"]["cpu"]>=r["active"]["cpu"] else None),
        ("Commit after loads (MiB)",lambda r:r["loaded"]["commit"]/MB),
        ("Settled commit (MiB)",lambda r:r["settled"]["commit"]/MB),
        ("Settled private working set (MiB)",lambda r:r["settled"]["privateWS"]/MB if r["settled"]["rss"] else None),
        ("Commit 10 s after closing (MiB)",lambda r:r["closed"]["commit"]/MB)])
    lines+=table("Navigation by site (ms)",good,[(site,lambda r,k=site:next(p["elapsed"] for p in r["pages"] if p["site"]==k))
        for site in dict.fromkeys(p["site"] for p in pages)])
    if (folder/"youtube.jsonl").exists():
        yt=[json.loads(s) for s in (folder/"youtube.jsonl").read_text().splitlines()]
        valid=[r for r in yt if r["valid"]]
        lines+=[f"{len(valid)} of {len(yt)} video runs passed. Observed dimensions are listed in the raw data. Automatic quality may vary.",""]
        def cpu(r):
            a,b=r["samples"][0],r["samples"][-1]
            if b["count"]==a["count"] and b["cpu"]>=a["cpu"]:
                return 100*(b["cpu"]-a["cpu"])/(b["t"]-a["t"])
        metrics=[
            ("First observed playback (ms)",lambda r:r["firstObservedMs"]),
            ("Video time advanced (s)",lambda r:r["played"]),
            ("Total video frames",lambda r:r["frames"]),
            ("Dropped frames",lambda r:r["drops"]),
            ("Waiting events",lambda r:r["samples"][-1]["state"]["waiting"]),
            ("Median commit (MiB)",lambda r:median(s["commit"] for s in r["samples"])/MB),
            ("Peak sampled commit (MiB)",lambda r:max(s["commit"] for s in r["samples"])/MB),
            ("Process CPU (% of one core)",cpu)]
        for clip,label in [("splashdown","SpaceX splashdown"),("apollo","Apollo 11")]:
            matches=[r for r in yt if r["clip"]==clip]
            if not matches:continue
            passed=[r for r in matches if r["valid"]]
            rates=[v+" passed "+str(sum(r["build"]==v for r in passed))+"/"+str(sum(r["build"]==v for r in matches)) for v in builds]
            lines+=table("YouTube · "+label,passed,metrics)
            lines+=[". ".join(rates)+". Only completed playback intervals enter the timing table.",""]
            for r in matches:
                if not r["valid"]:
                    reason=(f"Video advanced {r['played']:.2f} s in {r['samples'][-1]['t']:.1f} s. "
                            f"Paused at final sample: {r['samples'][-1]['state'].get('paused')}."
                            if r.get("samples") else
                            f"Last observed frame count {r['start'].get('frames',0)} after {r['firstObservedMs']/1000:.1f} seconds.")
                    lines+=[f"Unsuccessful attempt on {r['build']}, trial {r['trial']+1}. {reason}",""]
    lines+=["## Interpretation","",
        "These are live public pages in visible 1280 × 840 windows on one PC. Each launch used a fresh temporary profile. The site order reverses on alternate trials, as does browser order. Timing includes network and server delays. The pages and media quality can change between requests. A scroll interval includes the display refresh wait. Process CPU totals can miss exited children. The settled CPU interval is approximately ten seconds. One fully occupied logical CPU corresponds to 100%.",
        "", "Video runs use [NASA's splashdown video](https://www.youtube.com/watch?v=PLc3_vxTNmM) and [Apollo 11 launch footage](https://www.youtube.com/watch?v=XSLRMdYSA9M) with Wikipedia, GitHub, MDN and Python documentation in other tabs. The playback timer includes page navigation and polling. The first 30 seconds after playback starts are sampled every two seconds. A waiting event is a browser signal and may not indicate a visible stall.",""]
    (folder/"comparison.md").write_text("\n".join(lines),encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("folder",type=Path)
    summarize(parser.parse_args().folder)
