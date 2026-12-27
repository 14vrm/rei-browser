"""Batch local chrome lifecycle diagnostics, run only on disposable Rei profiles."""
import argparse
import json
import tempfile
import time
from pathlib import Path
from browser import Browser
from run import sample, MEMORY

ACTIONS={
 "tabs": (100, "const t=add(); remove(t);"),
 "pins": (100, "const t=add();g.pinTab(t);g.unpinTab(t);remove(t);"),
 "settings": (50, """
 const {ZenSettings}=ChromeUtils.importESModule('resource:///modules/zen/settings/ZenSettings.sys.mjs');
 const w=ZenSettings.open('advanced');
 await until(()=>w.gZenSettingsWindow);
 await tick(120);
 w.close();await until(()=>w.closed);
 """),
 "windows": (50, """
 const w=window.OpenBrowserWindow({private:false});
 await until(()=>w.gBrowserInit?.delayedStartupFinished);await tick(250);
 w.close();await until(()=>w.closed);
 """),
 "workspaces": (50, """
 const ws=await spaces.createAndSaveWorkspace("Test",undefined,true);
 if(!ws)throw Error("workspace creation unavailable");
 await spaces.removeWorkspace(ws.uuid);
 """),
 "switches": (200, """
 const before=spaces.activeWorkspace;
 const ws=await spaces.createAndSaveWorkspace("Test",undefined,true);
 for(let i=0;i<10;i++)await spaces.changeWorkspaceWithID(i%2?before:ws.uuid);
 await spaces.removeWorkspace(ws.uuid);
 """),
 "splits": (100, """
 const a=add(),b=add();g.selectedTab=a;
 window.gZenViewSplitter.splitTabs([a,b],"grid");
 await until(()=>a.group?.hasAttribute("split-view-group"));
 remove(b);remove(a);await tick(150);
 """),
 "glance": (50, """
 const a=add();g.selectedTab=a;await tick(200);
 const gm=window.gZenGlanceManager;
 await gm.openGlance({url:'about:blank',clientX:0,clientY:0,width:0,height:0,
 triggeringPrincipal:Services.scriptSecurityManager.getSystemPrincipal()});
 await tick(300);await gm.closeGlance({skipPermitUnload:true});remove(a);
 """),
 "themes": (100, """
 const {AddonManager}=ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
 const addon=await AddonManager.getAddonByID(arguments[0]%2?
 "firefox-compact-light@mozilla.org":"firefox-compact-dark@mozilla.org");
 await addon.enable();
 """),
 "restore": (50, """
 const t=add();g.selectedTab=t;await tick(120);
 remove(t);await tick(200);const restored=ChromeUtils.importESModule("moz-src:///browser/components/sessionstore/SessionStore.sys.mjs").SessionStore.undoCloseTab(window,0);
 if(!restored)throw Error("no restore");await tick(250);remove(restored);
 """),
}
ACTIONS["private"]=(50,ACTIONS["windows"][1].replace("private:false","private:true"))
START="""
const done=arguments[arguments.length-1],g=window.gBrowser,spaces=window.gZenWorkspaces;
const tick=ms=>new Promise(r=>window.setTimeout(r,ms));
const until=async f=>{for(let i=0;i<100;i++){if(f())return;await tick(70)}throw Error("timeout")};
const add=()=>g.addTrustedTab('about:robots',{skipAnimation:true});
const remove=t=>g.removeTab(t,{animate:false,skipPermitUnload:true});
(async()=>{
"""
END="""
})().then(()=>done(true),e=>done(String(e).slice(0,120)));
"""

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe",type=Path)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--only",nargs="+",choices=list(ACTIONS),default=list(ACTIONS))
    p.add_argument("--limit",type=int)
    args=p.parse_args()
    for name in args.only:
        with tempfile.TemporaryDirectory() as profile:
            b=Browser(args.exe,profile,headless=True)
            count,script=ACTIONS[name]
            try:
                unit=10 if name=="switches" else 1
                total=min(args.limit or count,count)
                for index in range(0,total+1,unit):
                    if index:
                        ok=b.js(START+script+END,index,wait=True)
                        if ok is not True:raise RuntimeError(ok)
                    if index%10==0 or index==total:
                        time.sleep(3)
                        row=dict(build=b.identity["display"],scenario=name,cycles=index,
                                 sample=sample(b),gecko=b.js(MEMORY,wait=True))
                        with args.out.open("a") as f:f.write(json.dumps(row)+"\n")
                        print(name,index,row["sample"]["privateWS"],flush=True)
            except Exception as exc:
                print(name,"incomplete",str(exc)[:150],flush=True)
            finally:b.close()
