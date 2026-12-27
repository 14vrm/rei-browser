"""Natural settling only. Independent profiles and bounded resource checks."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from browser import Browser
from run import M, sample
from stress import ACTIONS, START, END
from sweep import REPORT, SESSION, guard

CHECK = """
return {tabs:gBrowser.tabs.length, pending:gBrowser.tabs.filter(t=>t.hasAttribute("pending")).length,
  windows:Array.from(Services.wm.getEnumerator("navigator:browser")).length,
  splits:window.gZenViewSplitter?._data?.length,
  splitters:window.gZenViewSplitter?._splitNodeToSplitters?.size,
  groups:document.querySelectorAll("[split-view-group]").length,
  observers:Object.fromEntries(["zen-integrations-updated","zen-boosts-update","browser-delayed-startup-finished"]
    .map(k=>[k,Array.from(Services.obs.enumerateObservers(k)).length]))};
"""


def batch(b, args, label, action):
    script = ACTIONS[action][1]
    if args.no_tracking:
        b.js("""ChromeUtils.importESModule("chrome://remote/content/shared/WindowManager.sys.mjs")
              .windowManager.stopTracking()""")
    if action == "switches":
        result = b.js(START+"""
          window.reiInitial=spaces.activeWorkspace;
          window.reiSecond=await spaces.createAndSaveWorkspace("Test",undefined,true);
        """+END,wait=True)
        if result is not True:
            raise RuntimeError(result)
        script = """await spaces.changeWorkspaceWithID(arguments[0]%2 ? window.reiSecond.uuid : window.reiInitial);"""
    if args.delay:
        time.sleep(args.delay)
    times = []
    for n in range(args.limit+1):
        guard()
        if n:
            start=time.monotonic()
            result=b.js(START+script+END,n,wait=True)
            if n%5 == 0 and sample(b)["commit"] > 2400*M:
                raise MemoryError("batch exceeded the process-tree budget")
            if result is not True:
                raise RuntimeError(result)
            times.append(round(1000*(time.monotonic()-start),1))
        if n in (0,10,25,50,100,200,args.limit):
            time.sleep(args.settle)
            s=sample(b)
            row=dict(label=label, action=action, cycles=n, elapsed=time.monotonic()-b.started,
                     tracking=not args.no_tracking, sample=s, state=b.js(CHECK),
                     times=times, settle=args.settle, delay=args.delay)
            times=[]
            if args.diagnostic:
                row.update(gecko=b.js(REPORT,wait=True),session=b.js(SESSION))
            with args.out.open("a") as f:
                print(json.dumps(row),file=f)
            print(label,action,n,round(s["commit"]/M),row["state"],flush=True)
    if args.recovery:
        # A fresh stream keeps late samples out of the endpoint medians.
        start = time.monotonic()
        for seconds in (5, 15, 30, 60):
            time.sleep(max(0, start + seconds - time.monotonic()))
            guard()
            row = dict(label=label, action=action, cycles=args.limit, delay=args.delay,
                       idle=time.monotonic()-start, sample=sample(b), state=b.js(CHECK))
            if args.diagnostic:
                row.update(gecko=b.js(REPORT,wait=True),session=b.js(SESSION))
            with args.recovery.open("a") as f:
                print(json.dumps(row), file=f)



if __name__ == "__main__":
    p=argparse.ArgumentParser()
    p.add_argument("build",nargs="+")
    p.add_argument("--only",nargs="+",choices=list(ACTIONS),required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--limit",type=int,default=200)
    p.add_argument("--delay",type=float,default=0,help="idle before starting cycles")
    p.add_argument("--recovery",type=Path,help="separate output for one minute of natural recovery")
    p.add_argument("--settle",type=float,default=3)
    p.add_argument("--no-tracking",action="store_true")
    p.add_argument("--diagnostic",action="store_true")
    args=p.parse_args()
    if args.recovery and args.out.resolve() == args.recovery.resolve():
        p.error("use separate paths for recovery and cycle measurements")
    for action in args.only:
        for entry in args.build:
            label,exe=entry.split("=",1)
            guard()
            with tempfile.TemporaryDirectory() as profile:
                b=Browser(exe,profile,headless=True)
                try:
                    batch(b,args,label,action)
                finally:
                    b.close()
