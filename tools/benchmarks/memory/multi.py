"""Measure simultaneous windows, spaces and tab restoration with fresh profiles."""
import argparse
import json
import tempfile
import time
from browser import Browser
from run import sample
from stress import START

STEPS={
    "windows": """
        for(let i=0;i<2;i++){
          const w=window.OpenBrowserWindow({private:false});
          await until(()=>w.gBrowserInit?.delayedStartupFinished);
          await tick(450);
        }
        const windows=Array.from(Services.wm.getEnumerator("navigator:browser"));
        if(windows.length!==3)throw Error('window count');
        return {count:windows.length,tabs:windows.map(w=>w.gBrowser.tabs.length)};
    """,
    "spaces":"""
        if(!spaces?.createAndSaveWorkspace)return {supported:false};
        const ids=[];
        for(let i=0;i<3;i++){
          const w=await spaces.createAndSaveWorkspace('fixture '+i,undefined,true);
          if(!w?.uuid)throw Error('space missing');
          ids.push(w.uuid);
        }
        for(const id of ids){
          await spaces.changeWorkspaceWithID(id);
          if(spaces.activeWorkspace!==id)throw Error('wrong space');
        }
        return {created:new Set(ids).size,tabs:g.tabs.length};
    """,
    "undo":"""
        const store=ChromeUtils.importESModule('moz-src:///browser/components/sessionstore/SessionStore.sys.mjs').SessionStore;
        const times=[];
        for(let i=0;i<5;i++){
          const t=add();g.selectedTab=t;
          await until(()=>t.linkedBrowser.currentURI.spec==='about:robots'&&!t.linkedBrowser.webProgress.isLoadingDocument);
          await tick(200);remove(t);await tick(250);
          const started=performance.now();
          const restored=await new Promise((resolve,reject)=>{
            const timeout=window.setTimeout(()=>reject(Error('restore timeout')),4500);
            g.tabContainer.addEventListener('SSTabRestored',e=>{
              window.clearTimeout(timeout);resolve(e.target);
            },{once:true});
            if(!store.undoCloseTab(window,0))reject(Error('missing tab'));
          });
          times.push(performance.now()-started);
          if(restored.linkedBrowser.currentURI.spec!=='about:robots')throw Error('wrong tab');
          remove(restored);await tick(100);
        }
        return {times,restored:times.length};
    """,
}
END="""})().then(done,e=>done({error:String(e).slice(0,70)}));"""

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe",nargs="+")
    p.add_argument("--runs",type=int,default=3)
    args=p.parse_args()
    failed=False
    for run in range(args.runs):
        for exe in args.exe[::1 if run%2==0 else -1]:
            for scenario,script in STEPS.items():
                with tempfile.TemporaryDirectory() as tmp:
                    b=Browser(exe,tmp,headless=True)
                    try:
                        time.sleep(4)
                        before=sample(b)
                        result=b.js(START+script+END,wait=True)
                        failed |= "error" in result
                        time.sleep(4)
                        print(json.dumps(dict(build=b.identity["display"],run=run,task=scenario,
                            result=result,before=before,after=sample(b))),flush=True)
                    finally:
                        b.close()
    raise SystemExit(int(failed))
