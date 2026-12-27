"""Measure idle CPU, then keep the same five fixture tabs live in each browser."""
import argparse
import json
import tempfile
import time
from pathlib import Path

from browser import Browser
from run import fixture, sample, guard, TABS
from sweep import CHECK, verify


def compare(b, root, label, out):
    b.js("window.resizeTo(1280,840)")
    t0 = time.monotonic()

    def record(stage):
        guard()
        row = dict(label=label, stage=stage, elapsed=time.monotonic()-t0, sample=sample(b),
                   tabs=b.js(CHECK,root))
        with out.open("a") as f:
            print(json.dumps(row), file=f)
        print(label, stage, row["tabs"]["loaded"], row["tabs"]["discarded"],flush=True)
        return row["tabs"]

    time.sleep(10)
    record("idle")
    time.sleep(125)
    record("idle-end")
    b.js("""const g=gBrowser;
        for(let i=0;i<20;i++) {
          const tab=g.addTrustedTab(arguments[0]+i,{skipAnimation:true});
          if(!i)g.selectedTab=tab;
        }""", root)
    end=time.monotonic()+60
    while not verify(b.js(CHECK,root),20):
        guard()
        if time.monotonic()>=end:
            raise TimeoutError("missing fixture")
        time.sleep(.25)
    time.sleep(5)
    record("loaded")
    time.sleep(30)
    assert verify(record("default"),20)
    # Keep the same page set, including both video fixtures. Never override
    # permitUnload or discard a user page. This is a manual control.
    assert b.js(TABS+"""
      const done=arguments[arguments.length-1];
      (async()=>{
        for(const t of tabs){
          if([0,5,6,14,15].includes(Number(t.linkedBrowser.currentURI.spec.slice(arguments[0].length))))continue;
          await g.prepareDiscardBrowser(t);
          if(!g.discardBrowser(t))return false;
        }
        return true;
      })().then(done,e=>done(false))""",root,wait=True)
    time.sleep(10)
    state=record("matched")
    assert state["loaded"]==5 and state["discarded"]==15


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("build",nargs="+")
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    server,root=fixture()
    try:
        for entry in a.build:
            guard()
            label,exe=entry.split("=",1)
            prefs={"rei.performance.memorySaver.enabled":False} if label=="disabled" else {}
            with tempfile.TemporaryDirectory() as tmp:
                b=Browser(exe,tmp,prefs,headless=True)
                try:
                    compare(b,root,label,a.out)
                finally:
                    b.close()
    finally:
        server.shutdown()
        server.server_close()
