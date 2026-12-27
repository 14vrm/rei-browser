"""Compare untouched and experimental browser resources in isolated profiles."""
import argparse
import ctypes
import os
import json
import random
import tempfile
import time
from pathlib import Path

import psutil
from browser import Browser
from run import fixture, sample, MEMORY, TABS, M

POINTS = (0, 1, 5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 75, 100)
SHORT = (0, 1, 5, 10, 20, 50)
CHECK = TABS + """
const ids = tabs.map(t => t.linkedBrowser.currentURI.spec.slice(arguments[0].length));
return {loaded:tabs.filter((t,i)=>!t.hasAttribute('pending') &&
    t.linkedBrowser.browsingContext?.currentWindowGlobal &&
    t.linkedBrowser.contentTitle === 'ready-'+ids[i]).length,
    discarded:tabs.filter(t=>t.hasAttribute('pending')).length,ids,total:g.tabs.length};
"""
SWITCH = TABS + """
const done=arguments[arguments.length-1], start=performance.now();
g.selectedTab=tabs.at(-1);
window.requestAnimationFrame(()=>window.requestAnimationFrame(()=>done(performance.now()-start)));
"""
REPORT = MEMORY.replace("const part=path.split('/');", """
const part=path.split('/');
if(units===0 && part[0]==='explicit'){
 for(const k of ['code/ion','code/baseline','code/regexp','code/other','code/unused',
     'jit-scripts','jit-zone','baseline/data','gc-heap','nursery','sessionstore',
     'layout','style-sheets','document','heap-overhead','heap-committed-unused']){
   if(path.toLowerCase().includes('/'+k))out[k]=(out[k]||0)+n;
 }
}
if(['heap-committed','heap-overhead','heap-mapped','resident-unique','heap-allocated',
    'js-main-runtime-gc-heap-committed'].includes(path) && !proc)out['parent-'+path]=n;
""")
SESSION = """
const S=ChromeUtils.importESModule("moz-src:///browser/components/sessionstore/SessionStore.sys.mjs").SessionStore;
const raw=S.getWindowState(window), state=typeof raw=="string"?JSON.parse(raw):raw;
return {sessionBytes:new TextEncoder().encode(JSON.stringify(state)).length,
  closed:state.windows[0]._closedTabs?.length,contexts:window.gBrowser.browsers.length,
  hiddenBrowsers:document.querySelectorAll('browser[hidden]').length};
"""


def commit_headroom():
    if os.name != "nt":
        return psutil.virtual_memory().available + psutil.swap_memory().free
    # PERFORMANCE_INFORMATION starts with a DWORD padded to pointer alignment.
    info = (ctypes.c_size_t*16)()
    if not ctypes.windll.psapi.GetPerformanceInfo(info,ctypes.sizeof(info)):
        raise ctypes.WinError()
    return (info[2]-info[1])*info[10]


def guard():
    vm = psutil.virtual_memory()
    if vm.available < max(1024*M, vm.total*.12):
        raise MemoryError("low physical memory headroom")
    if commit_headroom() < 2048*M:
        raise MemoryError("low commit headroom")


def verify(tabs, n):
    return (tabs["loaded"] == n and not tabs["discarded"] and
            sorted(map(int, tabs["ids"])) == list(range(n)))


def sweep(b, root, args, common, gpu=None):
    previous = 0
    previous_commit = None
    for point in (*(POINTS if args.full else SHORT), "closed", "recovered"):
        guard()
        n = point if isinstance(point, int) else 0
        start = time.monotonic()
        if point == "closed":
            b.js(TABS+"for(const t of tabs)g.removeTab(t,{animate:false,skipPermitUnload:true})", root)
        for lo in range(previous, n, 10):
            guard()
            b.js("""const g=window.gBrowser;
              for(let i=arguments[1];i<arguments[2];i++){
                const t=g.addTrustedTab(arguments[0]+i,{skipAnimation:true});
                if(!i)g.selectedTab=t;
              }""", root, lo, min(n,lo+10))
        while not verify(b.js(CHECK, root), n):
            guard()
            if time.monotonic()-start > 60:
                raise TimeoutError(f"invalid tabs at {point}")
            time.sleep(.2)
        load = 1000*(time.monotonic()-start)
        switch = b.js(SWITCH,root,wait=True) if n else None
        samples = []
        stop = time.monotonic() + (args.recover if point == "recovered" else args.settle)
        while True:
            guard()
            samples.append(sample(b))
            delay = stop-time.monotonic()
            if delay <= 0:
                break
            time.sleep(min(1,delay))
        tabs = b.js(CHECK,root)
        if not verify(tabs,n):
            raise RuntimeError(f"tab mismatch at {point}")
        tabs.pop("ids")
        row = dict(common, point=point, tabs=tabs, sample=samples[-1],
                   peak=max(s['commit'] for s in samples), load=load, switch=switch,
                   elapsed=time.monotonic()-b.started)
        if n and previous_commit is not None:
            row["marginal"] = (samples[-1]["commit"]-previous_commit)/(n-previous)
        previous_commit = samples[-1]["commit"]
        if gpu:
            row["gpu"] = gpu.sample(b.root)
        if args.diagnostic:
            row.update(gecko=b.js(REPORT,wait=True), session=b.js(SESSION))
        with args.out.open("a") as f:
            print(json.dumps(row),file=f)
        print(common["label"],common["run"],point,round(samples[-1]["commit"]/M),flush=True)
        previous = n


def main():
    p = argparse.ArgumentParser()
    p.add_argument("build",nargs="+",help="label=executable")
    p.add_argument("--runs",type=int,default=1)
    p.add_argument("--settle",type=float,default=4)
    p.add_argument("--recover",type=float,default=8)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--full",action="store_true")
    p.add_argument("--diagnostic",action="store_true")
    p.add_argument("--visible",action="store_true")
    p.add_argument("--delay",type=float,default=0,help="quiet seconds before first checkpoint")
    args=p.parse_args()
    server,root=fixture()
    try:
        for run in range(args.runs):
            order=args.build.copy()
            random.Random(124+run//2).shuffle(order)
            if run%2:
                order.reverse()
            for entry in order:
                guard()
                label,exe=entry.split("=",1)
                with tempfile.TemporaryDirectory() as profile:
                    from gpu import GPU
                    b=Browser(exe,profile,headless=not args.visible)
                    gpu=None
                    try:
                        if args.visible:
                            gpu=GPU()
                        b.js("window.resizeTo(1280,840)")
                        time.sleep(args.delay)
                        common=dict(label=label,run=run,identity=b.identity,diagnostic=args.diagnostic,
                                    startup=b.latency,settle=args.settle,full=args.full,
                                    visible=args.visible,delay=args.delay,
                                    viewport=b.js("return [innerWidth,innerHeight,devicePixelRatio]"))
                        sweep(b,root,args,common,gpu)
                    finally:
                        if gpu:
                            gpu.close()
                        b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()
