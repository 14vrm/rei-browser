"""Restart, first-party redirect and partitioning controls on loopback only."""
import argparse
import json
import queue
import secrets
import tempfile
import threading
from contextlib import ExitStack
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlsplit
from browser import Browser

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        path=urlsplit(self.path).path
        if path=="/authorize":
            self.send_response(302)
            self.send_header("Location",site(1)+"/return?state="+token+"&code=fixture")
            self.end_headers()
            return
        if path=="/return" and self.path=="/return?state="+token+"&code=fixture":
            self.send_response(302)
            self.send_header("Set-Cookie","login=fixture; Max-Age=3600; HttpOnly; SameSite=Lax; Path=/")
            self.send_header("Location","/write")
            self.end_headers()
            return
        if path=="/frame":
            page="""<script>
            const prior=localStorage.getItem("fixture")==="present";
            const cookie=document.cookie.includes("partition=fixture");
            if(location.search==="?write"){
              localStorage.setItem("fixture","present");
              document.cookie="partition=fixture; Max-Age=3600; Secure; SameSite=None";
            }
            parent.postMessage([prior,cookie],"*");
            </script>"""
        elif path in ("/read","/write"):
            page="""<script>
            onmessage=e=>{
              if(e.source!==frames[0]||e.origin!=="http://localhost:PORT")return;
              fetch("/TOKEN",{method:"POST",body:JSON.stringify(e.data)})
            };</script><iframe src="http://localhost:PORT/frame?MODE"></iframe>""".replace(
                "MODE",path[1:]).replace("PORT",str(port)).replace("TOKEN",token)
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type","text/html")
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(page.encode())

    def do_POST(self):
        if self.path!="/"+token:
            return self.send_error(404)
        frame=json.loads(self.rfile.read(min(128,int(self.headers["Content-Length"]))))
        self.send_response(204)
        self.end_headers()
        results.put(["login=fixture" in self.headers.get("Cookie",""),*frame])


def site(i):
    return f"http://127.0.0.{i}:{port}"


def check(b,phase,url,expected):
    b.call("Marionette:SetContext",{"value":"content"})
    b.call("WebDriver:Navigate",{"url":url})
    row=results.get(timeout=15)
    print(phase,row,flush=True)
    if row!=expected:
        raise AssertionError(phase)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("exe")
    args=p.parse_args()
    port=0
    results=queue.Queue()
    token=secrets.token_hex(16)
    with ExitStack() as stack:
        for host in ["127.0.0.1","127.0.0.2"]:
            server=stack.enter_context(ThreadingHTTPServer((host,port),Handler))
            port=server.server_port
            threading.Thread(target=server.serve_forever,daemon=True).start()
            stack.callback(server.shutdown)
        profile=stack.enter_context(tempfile.TemporaryDirectory())
        for i in range(4):
            b=Browser(args.exe,profile,{"browser.privatebrowsing.autostart":i==2},headless=True)
            try:
                if i==0:
                    check(b,"redirect",site(2)+"/authorize",[True,False,False])
                if i==3:
                    b.js("""
                      const principal=Services.scriptSecurityManager.createContentPrincipal(
                        Services.io.newURI(arguments[0]), {});
                      Services.perms.addFromPrincipal(principal,"cookie",Services.perms.ALLOW_ACTION);
                    """,site(1))
                check(b,["same","restart","private","cookie-allow"][i],site(1)+"/read",[i!=2]*3)
                check(b,"unrelated",site(2)+"/read",[False]*3)
            finally:
                b.close()
        b=Browser(args.exe,profile,{"browser.privatebrowsing.autostart":False},headless=True)
        try:
            if not b.js("""
              const principal=Services.scriptSecurityManager.createContentPrincipal(
                Services.io.newURI(arguments[0]), {});
              return Services.perms.testExactPermissionFromPrincipal(principal,"cookie")
                === Services.perms.ALLOW_ACTION;
            """,site(1)):
                raise AssertionError("Cookie allow exception lost")
            check(b,"cookie-allow-restart",site(1)+"/read",[True]*3)
            check(b,"unrelated",site(2)+"/read",[False]*3)
        finally:
            b.close()
