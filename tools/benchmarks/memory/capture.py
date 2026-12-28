"""Capture only the disposable browser chrome, never the user's screen."""
import argparse
import base64
import tempfile
import time
from pathlib import Path
from browser import Browser

p=argparse.ArgumentParser()
p.add_argument("exe")
p.add_argument("out",type=Path)
p.add_argument("--workspaces", action="store_true", help="Capture native workspace controls and restoration")
args=p.parse_args()
args.out.mkdir(exist_ok=True,parents=True)
settings='ChromeUtils.importESModule("resource:///modules/rei/settings/ReiSettings.sys.mjs").ZenSettings'
take="""
const done=arguments[arguments.length-1];
(async()=>{
 const w=TARGET;
 const width=w.innerWidth,height=w.innerHeight;
 const bitmap=await w.browsingContext.currentWindowGlobal.drawSnapshot(new w.DOMRect(0,0,width,height),1,"white");
 const canvas=w.document.createElementNS("http://www.w3.org/1999/xhtml","canvas");
 canvas.width=width;canvas.height=height;
 canvas.getContext("2d").drawImage(bitmap,0,0);
 bitmap.close();return canvas.toDataURL();
})().then(done,e=>done("error "+e));
"""
def capture(name,expr):
    time.sleep(2)
    image=b.js(take.replace("TARGET",expr),wait=True)
    if not image.startswith("data:image/png"):raise RuntimeError(image[:100])
    (args.out/(name+".png")).write_bytes(base64.b64decode(image.split(",")[1]))
    print(name,flush=True)

def workspace_shots():
    from adaptive import until
    from run import fixture
    from verify_workspace import check
    win = settings + ".window"
    def observe(stage, workspace):
        b.js(settings + ".open('performance')")
        until(lambda: b.js("return !!" + win + "?.document.getElementById('rei-space-choice')?.options.length"))
        b.js("const w=" + win + """;
          const choice=w.document.getElementById('rei-space-choice');
          choice.value=arguments[0];
          if (!choice.value) throw Error("Workspace unavailable");
          choice.dispatchEvent(new w.Event('change'));
          choice.scrollIntoView({block:'center',behavior:'instant'});
        """, workspace)
        capture(stage, win)
        b.js(win + ".close()")
        until(lambda: b.js("return !" + win + " || " + win + ".closed"))
    server, root = fixture()
    try:
        check(b, root, observe)
    finally:
        server.shutdown()
        server.server_close()
    b.js(settings + ".open('performance')")
    capture("performance-light", win)
    b.js('Services.prefs.setIntPref("ui.systemUsesDarkTheme",1)')
    capture("performance-dark", win)
    b.js(win + ".gZenSettingsWindow.showPane('advanced')")
    time.sleep(1)
    b.js(win + ".document.querySelector('[data-action=open-about]').click()")
    capture("about", 'Services.wm.getMostRecentWindow("Browser:About")')


with tempfile.TemporaryDirectory() as tmp:
    b=Browser(args.exe,tmp,{"ui.systemUsesDarkTheme":0},headless=True)
    try:
        print(b.identity,flush=True)
        b.js("window.resizeTo(1280,840)")
        if args.workspaces:
            workspace_shots()
            raise SystemExit(0)
        capture("browser","window")
        b.js(settings+".open('advanced')")
        win=settings+".window"
        capture("advanced",win)
        b.js(win+".document.querySelector('[data-action=open-about]').click()")
        about='Services.wm.getMostRecentWindow("Browser:About")'
        capture("about",about)
        b.js(about+".close()")
        for pane in ["panePrivacy","paneDnsOverHttps"]:
            b.js(win+".gZenSettingsWindow.showPane('all',arguments[0])",pane)
            capture(pane,win)
        b.js(win+".gZenSettingsWindow.showPane('advanced')")
        b.js('Services.prefs.setIntPref("ui.systemUsesDarkTheme",1)')
        capture("advanced-dark",win)
        b.js(win+".gZenSettingsWindow.showPane('all','paneDnsOverHttps')")
        time.sleep(2)
        b.js("const root="+win+""".document.getElementById('mainPrefPane');
          function find(r) {
            for (const el of r.querySelectorAll('*')) {
              if (el.id==='dohExceptionsButton') return el;
              if (el.shadowRoot) {
                const inner=find(el.shadowRoot);
                if (inner) return inner;
              }
            }
            return null;
          }
          const button=find(root);
          button.scrollIntoView({block:"center"});
          button.click();
        """)
        capture("exceptions",win)
        b.js(win+".close()")
        b.js("""
          Services.prefs.setIntPref("network.trr.mode",3);
          Services.prefs.setStringPref("network.trr.uri","https://127.0.0.1:1/dns-query");
          window.gBrowser.selectedTab=window.gBrowser.addTrustedTab("https://resolver-check.invalid/");
        """)
        time.sleep(8)
        capture("dns-failure","window")
    finally:b.close()
