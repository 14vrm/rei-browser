"""Windows loopback subset of PrivacyTests. See docs/privacytests.md."""
import hashlib
import json
import queue
import re
import secrets
import subprocess
import sys
import tempfile
import threading
import time
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit, parse_qs, urlencode

REV = "63508f7869d5e7da902e356a8b664405a900eab8"
IDB = "e3100196df6b326884c9742613732e5a590868b06dc3fb9b64c41ee78fc125bc"
NAMES = ["cookie (JS)", "cookie (HTTP)", "localStorage", "indexedDB", "CacheStorage",
         "CookieStore", "getDirectory", "fetch cache", "XMLHttpRequest cache"]
FRAME = """
<script type=module>
import {tests} from "/definitions.js";
const suite = await tests(), out = {};
const mode = location.search.slice(1);
for (const name of NAMES) {
  try {
    out[name] = (await suite[name][mode]("SECRET")) ?? null;
  } catch (e) { out[name] = "error:" + e.name; }
}
await new Promise(resolve => setTimeout(resolve, 400));
parent.postMessage(out, "*");
</script>
"""
PAGE = """
<script>
let step = STEP;
let query = {};
function postDataAndCarryOn(data) { query = data; }
onmessage = async e => {
  if (e.origin !== "http://localhost:PORT" || e.source !== frames[0]) return;
  await fetch("/SECRET", {method:"POST", body:JSON.stringify({step,query,out:e.data})});
  if (step === 0) location.href = "/same";
  if (step === 1) location.href = "http://127.0.0.1:PORT/cross?PARAMS#fragment";
};
</script>
<script src="/query.js"></script>
<iframe src="http://localhost:PORT/frame?MODE"></iframe>
"""


def source(path):
    return subprocess.check_output(["git", "-C", root, "show", REV + ":" + path]).decode()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        path = url.path
        params = parse_qs(url.query)
        mime, cache, cookie = "text/html", "no-store", None
        if path in ("/", "/same", "/cross"):
            step = ["/", "/same", "/cross"].index(path)
            body = (PAGE.replace("STEP", str(step)).replace("PORT", str(port))
                    .replace("SECRET", callback).replace("PARAMS", query)
                    .replace("MODE", "read" if step else "write"))
        elif path == "/frame":
            body = FRAME.replace("NAMES", json.dumps(NAMES)).replace("SECRET", marker)
        elif path in scripts:
            body, mime = scripts[path], "application/javascript"
        elif path == "/live/cookie":
            cookie = f"secret={marker}_http; Path=/live; SameSite=None; Secure; HttpOnly"
            body = "ok"
        elif path == "/live/headers":
            body = json.dumps({"cookie": self.headers.get("Cookie", "")})
        elif path == "/test.css":
            body, mime = "body {}", "text/css"
        elif path in ("/live/resource", "/live/ctr"):
            kind = params["type"][0]
            if path == "/live/resource":
                counts[kind] += 1
                cache = "public, max-age=3600"
            body = str(counts[kind])
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Cache-Control", cache)
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body.encode())

    def do_POST(self):
        if self.path != "/" + callback:
            return self.send_error(404)
        data = json.loads(self.rfile.read(min(16384, int(self.headers["Content-Length"]))))
        self.send_response(204)
        self.end_headers()
        results.put(data)


def run(exe):
    with tempfile.TemporaryDirectory() as profile:
        url = f"http://localhost:{port}/"
        Path(profile, "user.js").write_text(
            'user_pref("zen.welcome-screen.seen", true);\n'
            'user_pref("browser.shell.checkDefaultBrowser", false);\n')
        args = ["-headless", "-no-remote", "-profile", profile]
        proc = subprocess.Popen([exe, *args, url], cwd=exe.parent,
                                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for step in range(3):
                row = results.get(timeout=60)
                if row["step"] != step:
                    raise RuntimeError("Unexpected navigation")
                yield row
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            time.sleep(2)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    idb = (root / "idb.mjs").read_bytes()
    if hashlib.sha256(idb).hexdigest() != IDB:
        raise ValueError("Unexpected idb-keyval dependency")
    defs = source("static/test_definitions.js").replace(
        "https://cdn.jsdelivr.net/npm/idb-keyval@3/dist/idb-keyval.mjs", "/idb.js")
    # Omit external IP and Tor lookups, which none of these tests use.
    defs = defs[:defs.index("  const { ipAddress, usingTor }")] + defs[defs.index("  return {\n    'cookie (JS)'"):]
    scripts = {"/definitions.js": defs, "/idb.js": idb.decode(),
               "/query.js": source("static/query.js")}
    block = source("live/results.js").split("const TRACKING_QUERY_PARAMETERS = {")[1].split("};")[0]
    keys = re.findall(r"^  (\w+):", block, re.M)
    if len(sys.argv) == 3:
        arg = sys.argv[2]
        exe = Path(arg).resolve(strict=True)
        marker = "rei_partition_fixture"
        callback = secrets.token_hex(16)
        controls = dict(controlParam="controlValue", state="return_to_cart", code="sample_code", item="2")
        query = urlencode({**controls, **dict.fromkeys(keys, str(secrets.randbits(50)))})
        counts, results = Counter(), queue.Queue()
        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            port = server.server_port
            threading.Thread(target=server.serve_forever, daemon=True).start()
            try:
                write, same, cross = run(exe)
            finally:
                server.shutdown()
        print(exe.name, flush=True)
        for name in NAMES:
            a, b = same["out"][name], cross["out"][name]
            expected = "1" if name.endswith("cache") else marker
            if name.startswith("cookie"):
                expected += "_js" if name.endswith("(JS)") else "_http"
            if str(write["out"][name]).startswith("error:") or a != expected:
                status = "inconclusive"
            elif b == a:
                status = "shared"
            elif b in (None, "2") or (name, b) in [
                ("CacheStorage", "error:TypeError"), ("getDirectory", "error:Error")
            ]:
                status = "isolated or unavailable"
            else:
                status = "inconclusive"
            print(name, status, str(a).replace(marker, "*"), str(b).replace(marker, "*"))
        received = cross["query"]
        if any(received.get(k) != v for k, v in controls.items()):
            raise RuntimeError("Functional query parameter lost")
        kept = [k for k in keys if k in received]
        print("Removed", len(keys)-len(kept), "of", len(keys), "retained", kept, flush=True)
