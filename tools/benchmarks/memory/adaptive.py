"""Rei b6 disposable-profile automatic discard, restoration and endurance tests."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from browser import Browser
from run import fixture, sample, guard, commit_headroom, M
from sweep import CHECK, REPORT, SESSION, verify

BASE = """
const m=ChromeUtils.importESModule("resource:///modules/ReiMemoryManager.sys.mjs").ReiMemoryManager,
  g=gBrowser, s=window.gZenWorkspaces, all=()=>Array.from(s.allStoredTabs),
  done=arguments[arguments.length-1];
"""
COUNT = """
const list=all().filter(t=>!t.closing && t.linkedBrowser.currentURI.spec.startsWith(arguments[0]));
return {total:list.length, pending:list.filter(t=>t.hasAttribute('pending')).length,
  selected:g.selectedTab.hasAttribute('pending'), level:m.level, windows:m.count,
  spaces:m.windows.get(document).spaces.size, timer:!!m.timer};
"""


def call(b, code, *args):
    result = b.js(BASE + "(async()=>{" + code + "})().then(done,e=>done(String(e)))", *args, wait=True)
    if isinstance(result, str):
        raise RuntimeError(result)
    return result


def until(check):
    end = time.monotonic()+30
    while not check():
        guard()
        if time.monotonic()>end:
            raise TimeoutError("fixture or restoration did not complete")
        time.sleep(.05)


def exercise(b, root, a, mode, trial, *, after_aging=None):
    b.js("window.resizeTo(1280,840)")
    if a.diagnostic:
        b.js("""ChromeUtils.importESModule("chrome://remote/content/shared/WindowManager.sys.mjs")
           .windowManager.stopTracking()""")
    n = a.tabs
    start = time.monotonic()
    def record(stage, **extra):
        guard()
        state = b.js(BASE+COUNT, root)
        if state["total"] != n or state["selected"]:
            raise RuntimeError(state)
        row = dict(stage=stage, mode=mode, trial=trial, tabs=n, workspaces=a.spaces,
                   elapsed=time.monotonic()-start, sample=sample(b), state=state,
                   headroom=commit_headroom(), **extra)
        if a.diagnostic:
            row.update(gecko=b.js(REPORT,wait=True),session=b.js(SESSION))
        with a.out.open("a") as f:
            print(json.dumps(row), file=f)
        print(mode, trial, stage, state['pending'], round(row["sample"]["commit"]/M), flush=True)
        return state

    assert b.js(BASE+"return m.enabled") == (mode != "disabled")
    for k in range(a.spaces):
        guard()
        if k:
            call(b, """const w=await s.createAndSaveWorkspace("Study "+arguments[0],undefined,true);
              await s.changeWorkspaceWithID(w.uuid);return true""", k)
        lo, hi = k*n//a.spaces, (k+1)*n//a.spaces
        b.js(BASE+"""for(let i=arguments[1];i<arguments[2];i++){
          const t=g.addTrustedTab(arguments[0]+i,{skipAnimation:true});
          if(i===arguments[1])g.selectedTab=t;
        }""",root,lo,hi)
        until(lambda:b.js(BASE+"""return all().filter(t=>t.linkedBrowser.contentTitle?.startsWith('ready-')).length""")==hi)
    if a.spaces == 1:
        assert verify(b.js(CHECK,root), n)
    time.sleep(4)
    assert not record("loaded")["pending"]
    if a.minutes:
        if a.minimize:
            b.js("window.minimize()")
        t = time.monotonic()
        for i in range(1,a.minutes*2+1):
            time.sleep(max(0,t+30*i-time.monotonic()))
            record("elapsed", seconds=30*i, minimized=b.js("return window.windowState===window.STATE_MINIMIZED"))
        return

    # Advance only the manager clock in this isolated browser. Gecko, real
    # allocations, media, user events and native discard remain untouched.
    b.js(BASE+"window.reiClock=Date.now();m.now=()=>window.reiClock")
    def advance(minutes):
        return call(b,"window.reiClock+=arguments[0]*60000;return m.run()",minutes)

    restore_detail = {}

    def activate():
        start = time.monotonic()
        switched = call(b, """const previous=s.activeWorkspace;
          const t=all().find(t=>t.hasAttribute("pending") &&
            (!arguments[2] || (t.hasAttribute("zen-workspace-id") &&
             t.getAttribute("zen-workspace-id")!==previous)) &&
            t.linkedBrowser.currentURI.spec.startsWith(arguments[0]));
          if(!t)return null;
          const expected=Number(t.linkedBrowser.currentURI.spec.slice(arguments[0].length));
          const id=t.getAttribute("zen-workspace-id");
          const trace=arguments[1], begin=trace && performance.now();
          if(id && id!==s.activeWorkspace)await s.changeWorkspaceWithID(id);
          const after=trace && performance.now();
          g.selectedTab=t;
          return trace ? {expected, switchMs:after-begin, selectMs:performance.now()-after,
            assigned:g.selectedTab===t, active:id===s.activeWorkspace,
            changed:id!==previous} : expected""",root,a.trace_restore,a.cross_workspace)
        if switched is None:
            raise AssertionError("no restorable tab")
        if a.trace_restore:
            if not switched["assigned"] or not switched["active"]:
                raise AssertionError("restore lost its tab or workspace")
            if a.cross_workspace and not switched["changed"]:
                raise AssertionError("expected a change of workspace")
            restore_detail.update(changed_workspace=switched["changed"], switch_ms=switched["switchMs"], select_ms=switched["selectMs"],
                                  command_ms=(time.monotonic()-start)*1000)
            switched = switched["expected"]
        until(lambda:b.js(BASE+"""return !g.selectedTab.hasAttribute("pending") &&
           g.selectedBrowser.contentTitle==="ready-"+arguments[0] &&
           !m.activity.get(g.selectedTab)?.restoring""",switched))
        return round((time.monotonic()-start)*1000,2)

    if a.cycles:
        latencies = []
        for i in range(1,a.cycles+1):
            guard()
            if a.split:
                call(b, """const [x,y]=g.tabs.filter(t=>t.linkedBrowser.contentTitle?.startsWith('ready-'));
                  window.gZenViewSplitter.splitTabs([x,y],"grid");return true""")
                until(lambda:b.js("return !!document.querySelector('[split-view-group]')"))
                assert advance(150)==0
                call(b, "await window.gZenViewSplitter.unsplitCurrentView();return true")
                until(lambda:b.js("return !document.querySelector('[split-view-group]')"))
            if advance(150)!=1:
                raise AssertionError("expected one automatic discard")
            latencies.append(activate())
            if i%25==0 or i==a.cycles:
                record("cycles", cycles=i, latency=latencies, split=a.split)
                latencies=[]
        if a.diagnostic:
            for _ in range(3):
                time.sleep(30)
                record("recovery")
        return
    ballast=None
    if a.pressure:
        if commit_headroom()<3072*M or sample(b)["available"]<1536*M:
            raise MemoryError("insufficient headroom for bounded external load")
        ballast=bytearray(128*M)
        time.sleep(2)
        record("external")
    for i in range(n+1):
        guard()
        if not advance(150 if not i else 1):
            break
    time.sleep(4)
    state=record("aged",hibernated=call(b,"return (await m.overview()).hibernated"))
    if after_aging is not None:
        return after_aging(b, root, state)
    if ballast is not None:
        del ballast
        time.sleep(5)
        record("released")
    if mode=="disabled":
        assert not state["pending"]
    else:
        assert state["pending"]
        latency=activate()
        assert not call(b,"return m.candidate(g.selectedTab,m.policy,{},m.now())!==null")
        record("restored",latency=[latency], **restore_detail)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("exe")
    p.add_argument("--mode",nargs="+",choices=["disabled","balanced","conservative","aggressive"],default=["balanced"])
    p.add_argument("--runs",type=int,default=1)
    p.add_argument("--tabs",type=int,default=10)
    p.add_argument("--spaces",type=int,default=1)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--minutes",type=int,default=0,help="wall time, no clock override")
    p.add_argument("--cycles",type=int,default=0,help="two-tab ping-pong")
    p.add_argument("--minimize",action="store_true")
    p.add_argument("--diagnostic",action="store_true",help="disable driver window tracking and record Gecko reporters")
    p.add_argument("--pressure",action="store_true")
    p.add_argument("--split",action="store_true")
    p.add_argument("--trace-restore", action="store_true",
                   help="Diagnostic run recording in-browser switch and selection separately")
    p.add_argument("--cross-workspace", action="store_true",
                   help="Require an unloaded tab outside the active space and record switch timing")
    a=p.parse_args()
    if a.cross_workspace:
        if a.spaces < 2 or a.cycles or a.minutes or "disabled" in a.mode:
            p.error("cross-workspace requires a restore workload with at least two spaces")
        a.trace_restore = True
    if not 1<=a.spaces<=a.tabs<=100 or (a.cycles and a.tabs!=2):
        p.error("use 1–100 tabs and exactly two for cycles")
    server,root=fixture()
    try:
        for trial in range(a.runs):
            for mode in a.mode[::1 if trial%2==0 else -1]:
                guard()
                with tempfile.TemporaryDirectory() as profile:
                    prefs={"rei.performance.memorySaver.enabled":mode!="disabled",
                           "rei.performance.memorySaver.mode":mode if mode!="disabled" else "balanced"}
                    b=Browser(a.exe,profile,prefs,headless=not a.minimize)
                    try:
                        exercise(b,root,a,mode,trial)
                    finally:
                        b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    main()
