"""Run pinned PrivacyTests device probes and tracker cookie fixtures in disposable Rei profiles."""
import argparse
import hashlib
import json
import queue
import secrets
import shutil
import ssl
import subprocess
import tempfile
import time
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

REV = "63508f7869d5e7da902e356a8b664405a900eab8"
SITES = ["one.test", "two.test", "three.test"]


def source(name):
    return subprocess.check_output(["git", "-C", args.checkout, "show", REV + ":static/" + name]).decode()


def prepare_tls(profile, hosts, port):
    # Only this profile, this ephemeral key, these hosts and this local port.
    openssl = shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe"
    cert, key = profile / "loop.crt", profile / "loop.key"
    subprocess.run([openssl, "req", "-new", "-newkey", "rsa:2048", "-nodes", "-x509",
                    "-days", "1", "-subj", "/CN=one.test", "-addext",
                    "subjectAltName=" + ",".join("DNS:" + h for h in hosts),
                    "-keyout", key, "-out", cert], check=True, stderr=subprocess.PIPE)
    der = ssl.PEM_cert_to_DER_cert(cert.read_text())
    digest = hashlib.sha256(der).digest().hex(":").upper()
    (profile / "cert_override.txt").write_text("".join(
        f"{h}:{port}:\tOID.2.16.840.1.101.3.4.2.1\t{digest}\t\n" for h in hosts))
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.minimum_version = ssl.TLSVersion.TLSv1_2
    ctx.load_cert_chain(cert, key)
    return ctx


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        host = self.headers.get("Host", "").split(":")[0]
        if host in SITES and self.path == "/" + token:
            i = SITES.index(host)
            # Verify that the cookie survives under the same top site before
            # interpreting its absence on the second site as isolation.
            phases = [["write", "same"], ["cross"], []][i]
            html = """<div id="test_results"></div><script>
            function context() {
              return [new Intl.DateTimeFormat().resolvedOptions().timeZone,
                new Date(2026,0,15).getTimezoneOffset(),new Date(2026,6,15).getTimezoneOffset(),
                navigator.language,navigator.hardwareConcurrency];
            }
            async function postDataAndCarryOn(data) {
              const url=URL.createObjectURL(new Blob(["postMessage(("+context.toString()+")())"],
                {type:"text/javascript"}));
              const worker=new Worker(url);
              const other=await new Promise(resolve=>worker.onmessage=e=>resolve(e.data));
              worker.terminate();
              URL.revokeObjectURL(url);
              const frame=document.createElement('iframe');
              document.body.appendChild(frame);
              const child=frame.contentWindow.eval("("+context.toString()+")()");
              frame.remove();
              const local=context();
              data.consistency={
                worker:JSON.stringify(local)===JSON.stringify(other),
                iframe:JSON.stringify(local)===JSON.stringify(child),
                // Firefox 162 nsRFPService::GetSpoofedJSTimeZone uses Reykjavik.
                utc:local[0]==="Atlantic/Reykjavik" && local[1]===0 && local[2]===0,
                language:local[3], cores:local[4]
              };
              for (const phase of PHASES) {
                await Promise.all(URLS.map(url => fetch(url, {
                  credentials:'include',mode:'no-cors',cache:'no-store',
                  signal:AbortSignal.timeout(7000),headers:{'Accept':phase}
                }).catch(()=>{})));
              }
              await fetch(location.pathname,{method:'POST',body:JSON.stringify(data)});
              if (NEXT) location.href=NEXT;
            }</script><script src="/device.js"></script>"""
            body = html.replace("PHASES", json.dumps(phases)).replace("URLS", json.dumps(urls))
            body = body.replace("NEXT", json.dumps(pages[i+1] if i < 2 else None))
            mime = "text/html"
        elif host in SITES and self.path == "/device.js":
            body, mime = device, "text/javascript"
        elif host in trackers and self.path == trackers[host][1]:
            phase = self.headers.get("Accept")
            if phase not in ("write", "same", "cross"):
                return self.send_error(400)
            self.send_response(200)
            if phase == "write":
                self.send_header("Set-Cookie", "pto_cookie=fixture; SameSite=None; Secure; Path=/")
            seen[host][phase] = "pto_cookie=fixture" in self.headers.get("Cookie", "").split("; ")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            return
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_POST(self):
        host = self.headers.get("Host", "").split(":")[0]
        if self.path != "/" + token or host not in SITES:
            return self.send_error(404)
        data = json.loads(self.rfile.read(min(65536, int(self.headers["Content-Length"]))))
        probe = data.pop("consistency")
        probe["header"] = self.headers.get("Accept-Language","").split(",")[0].lower() == probe.pop("language").lower()
        # RuntimeService::ClampedHardwareConcurrency in the pinned engine.
        probe["standardCPU"] = probe.pop("cores") == (8 if sys.platform == "darwin" else 4)
        contexts[host] = probe
        self.send_response(204)
        self.end_headers()
        results.put((host, data))


def launch(profile, url, prefs, **kw):
    prefs.update({"zen.welcome-screen.seen": True, "browser.shell.checkDefaultBrowser": False,
                  "browser.aboutwelcome.enabled": False, "browser.startup.page": 0,
                  "startup.homepage_welcome_url": "", "startup.homepage_welcome_url.additional": ""})
    (profile / "user.js").write_text("".join(
        f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items()))
    return subprocess.Popen([args.exe, "-headless", "-no-remote", "-profile", profile, url],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **kw)


def stop(proc):
    proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("checkout", type=Path)
parser.add_argument("exe", type=Path)
parser.add_argument("--enhanced",action="store_true",help="Test optional native resistFingerprinting")
parser.add_argument("--hardware",action="store_true",help="Test b5 hardware option with factory targets")
args = parser.parse_args()
contexts = {}
device = source("deviceFingerprinting.js").replace("https://results.privacytests.org/post", "/timeout")
trackers = {}
for item in json.loads(source("trackers.json")):
    # Reserved aliases avoid contacting real trackers or relaxing their TLS policy.
    u = urlsplit(item["url"])
    trackers[u.hostname + ".test"] = (item["name"], u.path + ("?" + u.query if u.query else ""))
if len(trackers) != 19:
    raise RuntimeError("Tracker list changed")
token = secrets.token_hex(16)
seen = {h: {} for h in trackers}
results = queue.Queue()
with tempfile.TemporaryDirectory() as tmp, ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
    profile = Path(tmp)
    port = server.server_port
    hosts = SITES + list(trackers)
    urls = [f"https://{h}:{port}{path}" for h, (_, path) in trackers.items()]
    pages = [f"https://{h}:{port}/{token}" for h in SITES]
    tls = prepare_tls(profile, hosts, port)
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    prefs = {"network.dns.localDomains": ",".join(hosts), "network.proxy.type": 0, "network.trr.mode": 5}
    if args.enhanced:
        prefs["privacy.resistFingerprinting"] = True
    if args.hardware:
        prefs["privacy.fingerprintingProtection.overrides"] = (
            "+DiskStorageLimit,+WebGLRendererConstant,+WebGLVendorSanitize,+AudioContext,+NavigatorHWConcurrency")
    proc = launch(profile, pages[0], prefs)
    try:
        data = dict(results.get(timeout=50) for _ in SITES)
    finally:
        stop(proc)
        server.shutdown()
        if sys.platform == "win32":
            time.sleep(3)
    if set(data) != set(SITES) or any(len(d) != 12 for d in data.values()):
        raise RuntimeError("Incomplete device coverage")
    report = {"device": {}, "trackerCookies": {}}
    for name in data[SITES[0]]:
        items = [data[h][name] for h in SITES]
        report["device"][name] = (
            "inconclusive" if any("value" not in x or x.get("error") for x in items)
            else "varies by site" if len({json.dumps(x["value"]) for x in items}) > 1
            else "stable here; compare hardware")
    for h, events in seen.items():
        report["trackerCookies"][trackers[h][0]] = (
            "shared" if events.get("cross") else "isolated"
            if events.get("same") and "cross" in events else "inconclusive")
    report["context"] = {key:all(contexts[h][key] for h in SITES) for key in contexts[SITES[0]]}
    print(json.dumps(report, indent=2))
    required = ["worker","iframe","header"]
    if args.enhanced:
        required.append("utc")
    if args.hardware:
        required.append("standardCPU")
    if not all(report["context"][key] for key in required):
        raise SystemExit(1)
    if "shared" in report["trackerCookies"].values() or any(
            "inconclusive" in d.values() for d in report.values()):
        raise SystemExit(1)
