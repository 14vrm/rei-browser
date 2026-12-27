"""Separate diagnostic. Never mix forced collections with comparison samples."""
import argparse
import json
import tempfile
import time
from browser import Browser
from run import sample,MEMORY
from stress import START,END,ACTIONS

p=argparse.ArgumentParser()
p.add_argument("exe")
p.add_argument("--count",type=int,default=10)
p.add_argument("--pause-tracking",action="store_true",
               help="Pause Marionette window tracking only in this throwaway diagnostic")
p.add_argument("--scenario",choices=["windows","private","settings"],default="windows")
args=p.parse_args()

def diagnostic(b,n):
    time.sleep(3)
    b.js("""
      const done=arguments[arguments.length-1];
      const mm=Components.classes["@mozilla.org/memory-reporter-manager;1"].getService(Components.interfaces.nsIMemoryReporterManager);
      mm.minimizeMemoryUsage(()=>done(true));
    """,wait=True)
    time.sleep(2)
    mem=b.js(MEMORY,wait=True)
    live=b.js("""return {windows:Array.from(Services.wm.getEnumerator("navigator:browser")).length,
      tabs:window.gBrowser.tabs.length,
      pendingBlank:window.gBrowser.tabs.filter(t=>t.hasAttribute('pending') &&
        t.linkedBrowser?.currentURI?.spec==='about:blank').length,
      observers:Object.fromEntries(["zen-boosts-update","zen-boosts-active-change","zen-boosts-disable-zap","perm-changed","look-and-feel-changed",
      "workspace-bookmarks-updated","quit-application-requested","zen-integrations-updated",
      "browser-delayed-startup-finished"].map(t=>[t,Array.from(Services.obs.enumerateObservers(t)).length]))}""")
    print(json.dumps(dict(build=b.identity["display"],scenario=args.scenario,cycles=n,
                          tracking=not args.pause_tracking,
                          live=live,gecko=mem,sample=sample(b))),flush=True)

with tempfile.TemporaryDirectory() as tmp:
    b=Browser(args.exe,tmp,headless=True)
    try:
        if args.pause_tracking:
            b.js("""ChromeUtils.importESModule("chrome://remote/content/shared/WindowManager.sys.mjs")
                    .windowManager.stopTracking()""")
        time.sleep(12)
        diagnostic(b,0)
        for i in range(1,args.count+1):
            result=b.js(START+ACTIONS[args.scenario][1]+END,i,wait=True)
            if result is not True:raise RuntimeError(result)
            if i%5==0:diagnostic(b,i)
        # Allow the session restoration timer and delayed destruction to settle.
        time.sleep(16)
        diagnostic(b,args.count)
    finally:b.close()
