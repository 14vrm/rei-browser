"""Visible, fresh-profile public web comparison. Never load a personal profile."""
import argparse
import json
from pathlib import Path
import tempfile
import time
from urllib.parse import urlsplit

from browser import Browser
from run import sample

SITES = [
    ("Wikipedia", "https://en.wikipedia.org/wiki/Mount_Fuji", "fuji"),
    ("GitHub", "https://github.com/14vrm/rei-browser", "rei-browser"),
    ("MDN", "https://developer.mozilla.org/en-US/docs/Web/JavaScript", "javascript"),
    ("Python", "https://docs.python.org/3/tutorial/", "python"),
    ("NASA", "https://www.nasa.gov/", "nasa"),
    ("Hacker News", "https://news.ycombinator.com/", "hacker news"),
    ("Mozilla", "https://www.mozilla.org/en-US/", "mozilla"),
    ("BBC News", "https://www.bbc.com/news", "bbc"),
]

CHECK = """
const nav=performance.getEntriesByType("navigation")[0];
const resources=performance.getEntriesByType("resource");
const paints=performance.getEntriesByType("largest-contentful-paint");
const longTasks=performance.getEntriesByType("longtask");
return {
  expectedHost:location.hostname===arguments[0] && location.protocol==="https:",
  expectedTitle:document.title.toLowerCase().includes(arguments[1]),
  complete:document.readyState==="complete",
  status:nav?.responseStatus??null,
  body:document.body.innerText.trim().length>400,
  resources:resources.length,
  dns:nav.domainLookupEnd-nav.domainLookupStart,
  connect:nav.connectEnd-nav.connectStart,
  ttfb:nav.responseStart-nav.requestStart,
  transfer:[nav,...resources].reduce((total,e)=>total+e.transferSize,0),
  lcp:paints.at(-1)?.startTime??null,
  blocking:longTasks.length?longTasks.reduce((total,e)=>total+Math.max(0,e.duration-50),0):null,
  images:[...document.images].filter(i=>i.naturalWidth>0).length,
  height:document.documentElement.scrollHeight,
  width:window.innerWidth,
  fcp:performance.getEntriesByName("first-contentful-paint")[0]?.startTime??null,
  loadEvent:nav?.loadEventEnd??null
};
"""
SCROLL = """
const done=arguments[arguments.length-1],start=scrollY;
let prev=performance.now(),frames=[];
function frame(){
 let now=performance.now();
 frames.push(now-prev);prev=now;
 scrollBy({top:60,behavior:"instant"});
 if(frames.length<20)requestAnimationFrame(frame);
 else done({distance:scrollY-start,median:frames.sort((a,b)=>a-b)[10],worst:Math.max(...frames)});
}
requestAnimationFrame(frame);
"""
def switch(b,handle):
    b.call("WebDriver:SwitchToWindow",{"handle":handle,"focus":True})


def run_one(exe,trial):
    with tempfile.TemporaryDirectory() as tmp:
        b=Browser(exe,tmp,headless=False)
        try:
            b.js("window.resizeTo(1280,840)")
            b.call("Marionette:SetContext",{"value":"content"})
            b.call("WebDriver:SetTimeouts",{"pageLoad":30000,"script":8000})
            time.sleep(3)
            initial=b.call("WebDriver:GetWindowHandle")["value"]
            results=[]
            handles=[]
            start=sample(b)
            started=time.monotonic()
            for name,url,needle in (SITES if trial%2==0 else SITES[::-1]):
                item={"site":name}
                results.append(item)
                handle=b.call("WebDriver:NewWindow",{"type":"tab","focus":True})["handle"]
                handles.append(handle)
                switch(b,handle)
                t=time.monotonic()
                try:
                    b.call("WebDriver:Navigate",{"url":url})
                    item["elapsed"]=round((time.monotonic()-t)*1000)
                    time.sleep(1)
                    item.update(b.js(CHECK,urlsplit(url).hostname,needle))
                    item["valid"]=all(item[k] for k in ["expectedHost","expectedTitle","body","complete"]) and item["status"] == 200
                    if item["valid"]:
                        item["scroll"]=b.js(SCROLL,wait=True)
                except RuntimeError as exc:
                    item["error"]="timeout" if "timeout" in str(exc).lower() else "navigation or script error"
                    item["valid"]=False
                print(b.identity["display"],trial,name,item.get("valid"),item.get("elapsed"),
                      item.get("status"),item.get("scroll",{}).get("distance"),flush=True)
            elapsed=time.monotonic()-started
            loaded=sample(b)
            for handle,item in zip(handles,results):
                t=time.monotonic()
                switch(b,handle)
                if item.get("valid"):
                    b.js("const done=arguments[arguments.length-1];requestAnimationFrame(()=>requestAnimationFrame(()=>done(true)))",wait=True)
                    item["switch"]=round(1000*(time.monotonic()-t),1)
            time.sleep(5)
            active=sample(b)
            time.sleep(10)
            settled=sample(b)
            b.call("Marionette:SetContext",{"value":"chrome"})
            tabs=b.js("return {total:window.gBrowser.tabs.length,pending:window.gBrowser.tabs.filter(t=>t.hasAttribute('pending')).length}")
            b.call("Marionette:SetContext",{"value":"content"})
            for handle in handles[::-1]:
                switch(b,handle)
                b.call("WebDriver:CloseWindow")
            switch(b,initial)
            time.sleep(10)
            return dict(build=b.identity["display"],trial=trial,pages=results,tabs=tabs,
                        startup=b.latency,initial=start,loaded=loaded,elapsed=elapsed,
                        active=active,settled=settled,closed=sample(b))
        finally:
            b.close()


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe",nargs="+")
    p.add_argument("--runs",type=int,default=3)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--extended",action="store_true")
    args=p.parse_args()
    if args.extended:
        SITES.extend([
            ("Reddit", "https://www.reddit.com/r/firefox/", "firefox"),
            ("YouTube", "https://www.youtube.com/", "youtube"),
            ("Excalidraw", "https://excalidraw.com/", "excalidraw"),
            ("Wikimedia Commons", "https://commons.wikimedia.org/wiki/Mount_Fuji", "fuji"),
        ])
    for trial in range(args.runs):
        for exe in args.exe[::1 if trial%2==0 else -1]:
            result=run_one(exe,trial)
            with args.out.open("a",encoding="utf8") as out:
                print(json.dumps(result),file=out)
