"""Generate public tables and SVG plots from disposable-profile b6 runs."""
import argparse
from collections import defaultdict
import json
from math import ceil
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

M=1024**2
COLORS=["#7561c3","#b84b75","#257b87","#99712e","#4566b0","#578041","#583659"]
LABELS=["ff","zen","b5","disabled","conservative","balanced","aggressive"]
NAMES=["Firefox","Zen","Rei b5","b6 off","Conservative","Balanced","Aggressive"]
NAME=dict(zip(LABELS,NAMES))


def quantile(values,p):
    return sorted(values)[ceil(len(values)*p)-1]


def chart(folder,stem,title,labels,series):
    """Grouped bars. Labels always map to the observations in the CSV-like tables."""
    h=157+40*len(labels)
    top=93
    high=max(1,max(max(values) for values in series.values()))
    svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="880" height="{h}" viewBox="0 0 880 {h}" role="img">',
         f'<title>{escape(title)}</title><rect width="100%" height="100%" rx="14" fill="#faf8ff"/>',
         '<g font-family="system-ui,sans-serif" fill="#29203e">']
    def text(x,y,value,size=13):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{escape(str(value))}</text>')
    text(24,34,title,19)
    for i,key in enumerate(series):
        x=24+i*180
        svg.append(f'<rect x="{x}" y="55" width="12" height="12" rx="3" fill="{COLORS[i]}"/>')
        text(x+19,66,key)
    for j,label in enumerate(labels):
        y=top+j*40
        text(24,y+16,label)
        for i,values in enumerate(series.values()):
            v=values[j]
            dy=28/len(series)
            width=580*v/high
            svg.append(f'<rect x="162" y="{y+i*dy}" width="{width:.2f}" height="{dy-2}" rx="2" fill="{COLORS[i]}"/>')
            text(169+width,y+i*dy+min(16,dy-2),round(v,2),12)
    text(24,h-20,"Rei Browser b6   /   Windows x64   /   disposable profiles",12)
    svg.append("</g></svg>")
    (folder/(stem+".svg")).write_text("\n".join(svg),encoding="utf8")


def summarize(folder,out):
    out.mkdir(exist_ok=True,parents=True)
    def read(name):
        return [json.loads(line) for line in (folder/(name+".jsonl")).read_text().splitlines()]
    def dump(name,rows):
        (out/(name+".jsonl")).write_text("".join(json.dumps(r,separators=(",",":"))+"\n" for r in rows))
    def memory(row):
        return round(row["sample"]["commit"]/M,2)
    report=["# Windows measurements","", "All memory values are private commit in MiB unless stated. See [method](../../../../../docs/b6-memory-benchmarks.md).",""]
    def table(header,rows):
        report.extend([" | ".join(header.split())," | ".join(["---"]*len(header.split()))])
        for row in rows:
            report.append(" | ".join(map(str,row)))
        report.append("")
    def graph(*args):
        chart(out,*args)
        report.extend([f"![{args[1]}]({args[0]}.svg)",""])
    rows=read("control")+read("modes")
    dump("loaded",rows)
    points=[0,1,5,10,20,50,"closed","recovered"]
    by=defaultdict(list)
    for r in rows:
        by[r["label"],r["point"]].append(r)
    def med(label,p):
        batch=by[label,p]
        assert len(batch)==5
        return round(median(map(memory,batch)),1)
    report.append("## Loaded controls, five runs per label\n")
    table("Browser Idle 1 5 10 20 50 Closed Recovered",
          [[NAME[k],*[med(k,p) for p in points]] for k in LABELS])
    table("Browser Startup-ms Switch-50-ms Low-50 High-50 Sampled-peak-50",
          [[NAME[k],median(r["startup"] for r in by[k,0]),
            round(median(r["switch"] for r in by[k,50]),1),
            min(map(memory,by[k,50])),max(map(memory,by[k,50])),
            round(max(r["peak"] for r in by[k,50])/M,1)] for k in LABELS])
    graph("loaded","Private commit by loaded tab count · MiB",NAMES,
          {str(p)+" tabs":[med(k,p) for k in LABELS] for p in [0,20,50]})
    graph("overhead","Absolute distance from b5 · MiB (direction in table)",["Idle","1","5","10","20","50"],
          {NAME[k]:[abs(med(k,p)-med("b5",p)) for p in points[:6]] for k in ["disabled","balanced"]})
    paired = read("paired")
    dump("paired",paired)
    report.append("## Interleaved repeat, five runs per label\n")
    repeat=[]
    for k in ["b5","disabled","balanced"]:
        group=[r for r in paired if r["label"]==k]
        fifty=[r for r in group if r["point"]==50]
        repeat.append([NAME[k],*[round(median(memory(r) for r in group if r["point"]==p),1) for p in points],
                       median(r["startup"] for r in fifty),round(median(r["switch"] for r in fifty),1)])
    table("Browser Idle 1 5 10 20 50 Closed Recovered Startup-ms Switch-50-ms",repeat)
    saved=read("expired")
    dump("expired",saved)
    report.append("## Accelerated inactivity, five runs per cell\n")
    table_rows=[]
    for n in [10,20,50]:
        for k in LABELS[3:]:
            batch=[r for r in saved if r["tabs"]==n and r["mode"]==k]
            stages=[[r for r in batch if r["stage"]==s] for s in ["loaded","aged"]]
            assert all(len(group)==5 for group in stages)
            a,b=[median(map(memory,g)) for g in stages]
            table_rows.append([n,NAME[k],a,b,median(n-r["state"]["pending"] for r in stages[1]),
                               round(100*(1-b/a),1),round(100*(1-b/med("b5",n)),1)])
    table("Tabs Mode Loaded Aged Resident Drop-% Below-loaded-b5-%",table_rows)
    graph("modes","After simulated inactivity · MiB",NAMES[3:],
          {str(n)+" tabs":[r[3] for r in table_rows if r[0]==n] for n in [10,20,50]})
    for name in ["external","multispace","hundred","cycles","recovery","lifecycle","hour","matched"]:
        dump(name,read(name))
    spaces=read("multispace")
    graph("workspaces","Five workspaces with ten fixtures each · MiB",["Fully loaded","After expiry","After return"],
          {"Median":[median(memory(r) for r in spaces if r["stage"]==s) for s in ["loaded","aged","restored"]]})
    pressure=read("external")
    graph("external","Bounded external allocation · MiB",[r["stage"] for r in pressure],
          {"Browser commit":list(map(memory,pressure)),"System available":[r["sample"]["available"]/M for r in pressure]})
    cycles=read("cycles")
    latency=defaultdict(list)
    for r in cycles:
        key="Split" if r.get("split") else "Workspace" if r["workspaces"]==2 else "Tab"
        latency[key].extend(r.get("latency",[]))
    report.append("## Selection to fixture title, milliseconds\n")
    table("Action Count Median p95 p99 Max",[[k,len(v),round(median(v),2),quantile(v,.95),quantile(v,.99),max(v)] for k,v in latency.items()])
    graph("latency","Selection to restored title · ms",list(latency),
          {"Median":[median(v) for v in latency.values()],"p95":[quantile(v,.95) for v in latency.values()]})
    hour=read("hour")
    series=[hour[0]]+[r for r in hour if r.get("seconds",1)%300==0]
    graph("hour","Minimized browser · private commit over time",[str(r.get("seconds",0)//60)+" minutes" for r in series],
          {"MiB":list(map(memory,series))})
    report.append("## Idle and matched residency, one run\n")
    cpu={}
    values=[]
    for k in LABELS[:4]+["balanced"]:
        a,b,c,d,e=[r for r in read("matched") if r["label"]==k]
        pct=100*(b["sample"]["cpu"]-a["sample"]["cpu"])/(b["elapsed"]-a["elapsed"])
        cpu[NAME[k]]=pct
        values.append([NAME[k],round(pct,3),memory(d),memory(e),e["tabs"]["loaded"]])
    table("Browser Idle-CPU-% Default-20 Matched-5 Resident",values)
    graph("cpu","Idle CPU · percent of one core",list(cpu),{"CPU":[*cpu.values()]})
    quiet=read("quiet")
    dump("quiet",quiet)
    report.append("## Matched repeat after source rename, one run\n")
    comparison=[]
    for k in ["b5","disabled","balanced"]:
        a,b,c,d,e=[r for r in quiet if r["label"]==k]
        pct=100*(b["sample"]["cpu"]-a["sample"]["cpu"])/(b["elapsed"]-a["elapsed"])
        comparison.append([NAME[k],round(pct,3),memory(d),memory(e),e["tabs"]["loaded"]])
    table("Browser Idle-CPU-% Default-20 Matched-5 Resident",comparison)
    web=read("public")[0]["pages"]
    dump("sites",web)
    report.append("## Public sites, one run. A failed check invalidates the timing.\n")
    table("Site Valid HTTP Navigation-ms FCP-ms",[[r["site"],r.get("valid",False),r.get("status"),
          r.get("elapsed") if r.get("valid") else "—",r.get("fcp") if r.get("valid") else "—"] for r in web])
    (out/"README.md").write_text("\n".join(report),encoding="utf8")


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("raw",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    summarize(a.raw,a.out)
