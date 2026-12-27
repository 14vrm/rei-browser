"""Measure aggregate Gecko JIT buckets and a deterministic page workload.

This is not a JIT compilation timer. All production tiers stay enabled.
"""
import argparse
import http.server
import json
import statistics
import tempfile
import threading
import time
from browser import Browser
from run import sample

BUCKETS = """
const done=arguments[arguments.length-1], out={};
const m=Components.classes["@mozilla.org/memory-reporter-manager;1"].getService(Components.interfaces.nsIMemoryReporterManager);
const keys=["code/ion","code/baseline","code/regexp","code/other","code/unused",
            "jit-codes-gc-heap","jit-scripts","jit-zone","baseline/data","runtime/jit-lazylink"];
m.getReports((process,path,kind,units,n)=>{
 if(units!==0 || n<0 || !path.startsWith("explicit/"))return;
 for(const k of keys)if(path.endsWith("/"+k))out[k]=(out[k]||0)+n;
},null,()=>done(out),null,true);
"""
PAGE="""<!doctype html><title>Local dashboard</title>
<style>article{height:24px}</style><main></main><script>
const rows=Array.from({length:2048},(_,i)=>({key:i,group:i%7,value:i%113}));
const main=document.querySelector('main');
main.innerHTML=rows.map(x=>'<article>'+x.key+'</article>').join('');
function refresh(){
  let checksum=0;
  for(let n=0;n<200;n++){
    const totals=new Int32Array(7);
    for(const r of rows)totals[r.group]+=r.value+n;
    checksum+=totals[n%7];
  }
  for(let i=0;i<40;i++)main.children[i].textContent=String(checksum+i);
  return checksum;
}
window.measure=async()=>{
  const times=[],frames=[];
  let check;
  for(let i=0;i<40;i++){
    let t=performance.now();
    check=refresh();
    times.push(performance.now()-t);
    scrollTo(0,100*i);
    t=performance.now();
    await new Promise(requestAnimationFrame);
    frames.push(performance.now()-t);
  }
  return {check,times,frames};
};
document.addEventListener("start",async()=>{
  document.documentElement.dataset.output=JSON.stringify(await window.measure());
},{once:true});
</script>"""


class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type","text/html")
        self.end_headers()
        self.wfile.write(PAGE.encode())


def record(browser,phase):
    return {"phase":phase,"bytes":browser.js(BUCKETS,wait=True),
            "privateCommit":sample(browser).get("commit")}


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exe",nargs="+")
    parser.add_argument("--runs",type=int,default=3)
    args=parser.parse_args()
    expected=sum(i%113+n for n in range(200) for i in range(n%7,2048,7))
    with http.server.ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        threading.Thread(target=server.serve_forever,daemon=True).start()
        for run in range(args.runs):
            for exe in args.exe[::1 if run%2==0 else -1]:
                with tempfile.TemporaryDirectory() as profile:
                    b=Browser(exe,profile,headless=True)
                    try:
                        time.sleep(3)
                        stats=[record(b,"idle")]
                        b.call("Marionette:SetContext",{"value":"content"})
                        b.call("WebDriver:Navigate",{"url":f"http://127.0.0.1:{server.server_port}/"})
                        result=b.js("const done=arguments[arguments.length-1]; const root=document.documentElement; const obs=new MutationObserver(()=>{obs.disconnect();done(root.dataset.output)});obs.observe(root,{attributes:true,attributeFilter:['data-output']}); document.dispatchEvent(new Event('start'));",wait=True)
                        data=json.loads(result)
                        if data["check"]!=expected:raise AssertionError("Computation mismatch")
                        b.call("Marionette:SetContext",{"value":"chrome"})
                        stats.append(record(b,"active"))
                        b.call("Marionette:SetContext",{"value":"content"})
                        b.call("WebDriver:Navigate",{"url":"about:blank"})
                        time.sleep(5)
                        b.call("Marionette:SetContext",{"value":"chrome"})
                        stats.append(record(b,"navigated"))
                        print(json.dumps(dict(build=b.identity["display"],run=run,stats=stats,
                              first=data["times"][0],steady=statistics.median(data["times"][10:]),
                              frame=statistics.median(data["frames"][1:]),**data)),flush=True)
                    finally:
                        b.close()
        server.shutdown()
