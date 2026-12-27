"""Rei A–N memory workloads. See README.md for methods and limitations."""
import argparse
import collections
import ctypes
import http.server
import json
import os
import platform
import random
import subprocess
import tempfile
import threading
import time
from pathlib import Path

import psutil
from browser import Browser

M = 1024**2
PAGE = """<!doctype html><title>fixture</title><style>article{padding:4px}</style>
<main></main><script>
const n=Number(location.pathname.slice(1)), k=n%9;
const text=['Encyclopedia','Repository','Reference','Photo','Feed','Application','Video','Tree','Spreadsheet'][k];
document.querySelector('main').innerHTML=Array.from({length:[80,300,120,18,400,300,12,2500,500][k]},(_,i)=>
 '<article>'+text+' '+i+' '+(k===3?'<img width=480 src="/image?'+n+'-'+i+'">':k===8?'<input value="'+i+'">':k===1?'<code>function test(){return 2}</code>':'Reference material for local testing.')+'</article>').join('');
if(k===6)document.body.insertAdjacentHTML('afterbegin','<video autoplay muted loop width=480 src="/video"></video>');
if(k===5){window.state=Array.from({length:20000},(_,i)=>({i,value:Math.sin(i)}));setInterval(()=>state.reverse(),500)}
if(k===4)setInterval(()=>scrollBy(0,60),500);
onload=()=>{document.title='ready-'+n};
</script>"""


class Fixture(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        kind,body = "text/html",PAGE.encode()
        if self.path.startswith("/image"):
            kind,body = "image/svg+xml",IMAGE
        elif self.path == "/video":
            kind,body = "video/webm",VIDEO
        elif not self.path[1:].isdigit():
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type",kind)
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def sample(b):
    groups = collections.defaultdict(collections.Counter)
    for p in [b.root,*b.root.children(recursive=True)]:
        try:
            with p.oneshot():
                m = p.memory_full_info()
                cpu = p.cpu_times()
                cmd = p.cmdline()
                role = "browser" if p.pid == b.pid else "other"
                if "-contentproc" in cmd:
                    role = cmd[-1] if cmd[-1] in ("tab","gpu","socket","utility","rdd","extension") else "child"
                groups[role].update(privateWS=m.uss,commit=getattr(m,"private",0),
                    pss=getattr(m,"pss",0),rss=m.rss,threads=p.num_threads(),
                    handles=p.num_handles() if os.name=="nt" else p.num_fds(),
                    cpu=cpu.user+cpu.system,faults=getattr(m,"num_page_faults",0),count=1)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    # Counter addition drops zeros, including empty resident sets after trimming.
    totals = collections.Counter()
    for counters in groups.values():
        totals.update(counters)
    row = dict(totals)
    row.update(groups=dict(groups),available=psutil.virtual_memory().available)
    if os.name=="nt":
        info = (ctypes.c_size_t*16)()
        if ctypes.windll.psapi.GetPerformanceInfo(info,ctypes.sizeof(info)):
            row["systemCommit"] = info[1]*info[10]
    return row


MEMORY = """
const done=arguments[arguments.length-1], out={};
const m=Components.classes["@mozilla.org/memory-reporter-manager;1"].getService(Components.interfaces.nsIMemoryReporterManager);
const buckets=[["dom","/dom/"],["detached","/detached/"],["jsHeap","/gc-heap/"],
       ["extensionWindows","moz-extension:"],["history","session-history"],["chromeWindows","chrome://browser/"]];
m.getReports((proc,path,kind,units,n)=>{
 if(n<0)return;
 const part=path.split('/');
 if(part[0]=='explicit' && units==0){
   out.explicit=(out.explicit||0)+n;
   if(kind===Components.interfaces.nsIMemoryReporter.KIND_HEAP)
     out.classifiedHeap=(out.classifiedHeap||0)+n;
   for(const [key,pattern] of buckets){
     if(path.includes(pattern))out[key]=(out[key]||0)+n;
   }
   const key=['js-non-window','window-objects','images','gfx','heap-unclassified','extensions','session-history'].includes(part[1])?part[1]:'other';
   out[key]=(out[key]||0)+n;
 }
 if(['ghost-windows','heap-allocated','js-main-runtime-gc-heap-committed','window-objects/dom/other'].includes(path))out[path]=(out[path]||0)+n;
},null,()=>{
 if(out.classifiedHeap && out["heap-allocated"]>=out.classifiedHeap){
   out.unclassifiedEstimate=out["heap-allocated"]-out.classifiedHeap;
   out.explicitEstimate=out.explicit+out.unclassifiedEstimate;
 }
 done(out);
},null,true);
"""
TABS = """const g=window.gBrowser, tabs=Array.from(g.tabs).filter(t=>!t.closing && t.linkedBrowser?.currentURI?.spec.startsWith(arguments[0]));"""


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


def record(b,phase,seconds,extra=None):
    data = []
    start=time.monotonic()
    while True:
        guard()
        r=sample(b)
        r["t"]=round(time.monotonic()-b.started,3)
        data.append(r)
        if time.monotonic()-start>=seconds:break
        time.sleep(min(2,seconds))
    tabs=b.js(TABS+"""return {loaded:tabs.filter(t=>!t.hasAttribute('pending')).length,
      unloaded:tabs.filter(t=>t.hasAttribute('pending')).length,total:g.tabs.length};""",root)
    result=dict(identity=b.identity,run=run,warm=args.warm,series="long" if args.long else "short",phase=phase,mode=mode,headless=args.headless,
                startup_ms=b.latency,samples=data,tabs=tabs,**(extra or {}))
    if args.internal:
        result["gecko"]=b.js(MEMORY,wait=True)
    with args.out.open("a") as f:f.write(json.dumps(result)+"\n")
    print(b.identity["display"],phase,round(data[-1]["privateWS"]/M),tabs,flush=True)


def workload(b):
    record(b,"startup",0)
    record(b,"idle",args.settle)
    previous=0
    for size in (1,5,10,20,50):
        if size>args.tabs:break
        guard()
        start=time.monotonic()
        b.js("""const g=window.gBrowser;
          for(let i=arguments[1];i<arguments[2];i++){
            const tab=g.addTrustedTab(arguments[0]+i,{skipAnimation:true});
            if(i===0)g.selectedTab=tab;
          }""",root,previous,size)
        while b.js(TABS+"return tabs.filter(t=>t.linkedBrowser.contentTitle?.startsWith('ready-')).length",root)<size:
            if time.monotonic()-start>90:raise TimeoutError("fixture readiness")
            time.sleep(.2)
        load=round(1000*(time.monotonic()-start))
        switch=b.js(TABS+"""const done=arguments[arguments.length-1],t=performance.now();
          g.selectedTab=tabs.at(-1);
          window.requestAnimationFrame(()=>window.requestAnimationFrame(()=>done(performance.now()-t)))""",root,wait=True)
        record(b,str(size),args.settle,dict(load_ms=load,switch_frame_ms=switch))
        previous=size
    if args.long:
        b.js("window.minimize()")
        record(b,"background",1800)
        b.js("window.restore()")
    b.js(TABS+"for(const t of tabs)g.removeTab(t,{animate:false,skipPermitUnload:true})",root)
    record(b,"closed",args.settle)
    if args.long:record(b,"recovery",300)


def fixture():
    global IMAGE, VIDEO
    IMAGE=('<svg xmlns="http://www.w3.org/2000/svg" width="800" height="500">'+''.join(
        f'<circle cx="{i*19%800}" cy="{i*17%500}" r="22" fill="rgb(100,{i%256},200)"/>' for i in range(300))+'</svg>').encode()
    import imageio_ffmpeg
    VIDEO=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-loglevel","error","-f","lavfi","-i",
        "testsrc2=size=480x270:rate=24","-t","2","-c:v","libvpx","-f","webm","pipe:1"])
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Fixture)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    root=f"http://127.0.0.1:{server.server_port}/"
    return server, root


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exe",type=Path,nargs="+")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--protection",choices=["normal","hardware","enhanced"],default="normal")
    parser.add_argument("--runs",type=int,default=3)
    parser.add_argument("--tabs",type=int,default=50)
    parser.add_argument("--settle",type=int,default=5)
    for flag in ("long","internal","matched","headless","warm"):
        parser.add_argument("--"+flag,action="store_true")
    args=parser.parse_args()
    mode="matched" if args.matched else "default"
    prefs={"privacy.trackingprotection.enabled":True,"browser.cache.disk.enable":False} if args.matched else {}
    if args.protection=="hardware":
        prefs["privacy.fingerprintingProtection.overrides"]="+DiskStorageLimit,+WebGLRendererConstant,+WebGLVendorSanitize,+AudioContext,+NavigatorHWConcurrency"
        mode="hardware"
    elif args.protection=="enhanced":
        prefs["privacy.resistFingerprinting"]=True
        mode="enhanced"
    server,root=fixture()
    print(platform.system(),platform.release(),psutil.virtual_memory().total,flush=True)
    for run in range(args.runs):
        random.Random(run).shuffle(args.exe)
        for exe in args.exe:
            with tempfile.TemporaryDirectory() as profile:
                if args.warm:Browser(exe,profile,prefs,args.headless).close()
                b=Browser(exe,profile,prefs,args.headless)
                try:workload(b)
                finally:b.close()
