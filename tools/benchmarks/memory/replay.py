"""Replay the same public document bytes. No credentials or site scripts allowed."""
import argparse
import hashlib
import http.server
import json
import tempfile
import threading
import time
import urllib.request
from pathlib import Path

from browser import Browser
from live import CHECK, SITES
from run import sample
from sweep import guard


class Replay(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        body=self.server.pages.get(self.path)
        if not body:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type","text/html; charset=utf-8")
        self.send_header("Content-Security-Policy",
                         "sandbox; default-src 'none'; style-src 'unsafe-inline'; base-uri 'none'; form-action 'none'")
        self.send_header("Cache-Control","no-store")
        self.send_header("Content-Length",str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def run(args):
    server=http.server.ThreadingHTTPServer(("127.0.0.1",0),Replay)
    server.pages={}
    server.needles={}
    for name,url,needle in SITES:
        if name not in ("MDN","BBC News","GitHub","Python"):
            continue
        try:
            req=urllib.request.Request(url,headers={"Accept":"text/html"})
            with urllib.request.urlopen(req,timeout=15) as response:
                if response.status != 200 or response.headers.get_content_type()!="text/html":
                    continue
                data=response.read(6*1024**2)
                if response.read(1) or needle.encode() not in data.lower():
                    continue
                path="/"+name.replace(" ","-")
                server.pages[path]=data
                server.needles[path]=needle
        except OSError as exc:
            print(name,type(exc).__name__,flush=True)
    if not server.pages:
        raise RuntimeError("no fixtures captured")
    threading.Thread(target=server.serve_forever,daemon=True).start()
    try:
        for trial in range(args.runs):
            for entry in args.build[::(-1)**trial]:
                guard()
                label,exe=entry.split("=",1)
                with tempfile.TemporaryDirectory() as tmp:
                    b=Browser(exe,tmp,headless=True)
                    try:
                        b.js("window.resizeTo(1280,840)")
                        b.call("Marionette:SetContext",{"value":"content"})
                        b.call("WebDriver:SetTimeouts",{"pageLoad":25000,"script":8000})
                        time.sleep(3)
                        for name in list(server.pages)[::(-1)**trial]:
                            guard()
                            url=f"http://127.0.0.1:{server.server_port}"+name
                            start=time.monotonic()
                            b.call("WebDriver:Navigate",{"url":url})
                            elapsed=1000*(time.monotonic()-start)
                            time.sleep(.3)
                            stats=b.js(CHECK.replace('location.protocol==="https:"','location.protocol==="http:"'),
                                       "127.0.0.1",server.needles[name])
                            ok=b.js("""return location.href===arguments[0] && document.readyState=="complete" &&
                                document.body.innerText.trim().length>400""",url)
                            if not ok:
                                raise RuntimeError("unexpected document")
                            row=dict(label=label,trial=trial,name=name,elapsed=elapsed,
                                     digest=hashlib.sha256(server.pages[name]).hexdigest(),
                                     commit=sample(b)["commit"],timings=stats)
                            with args.out.open("a") as f:
                                print(json.dumps(row),file=f)
                            print(label,name,trial,round(elapsed),flush=True)
                    finally:
                        b.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("build",nargs="+")
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--runs",type=int,default=5)
    run(parser.parse_args())
