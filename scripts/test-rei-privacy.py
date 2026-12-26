"""Run with python scripts/test-rei-privacy.py PATH_TO_REI_EXE."""
import json
import queue
import secrets
import subprocess
import sys
import tempfile
import threading
from contextlib import ExitStack
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/frame":
            html = """<script>
            const before = localStorage.marker || "";
            const cookie = document.cookie;
            if (!before) {
              localStorage.marker = "saved";
              document.cookie = "marker=saved; SameSite=None; Secure";
            }
            parent.postMessage([before, cookie, localStorage.marker, document.cookie], "*");
            </script>"""
        elif self.path in ("/0", "/1", "/2"):
            step = int(self.path[1])
            html = """
            <script>
            const step = STEP;
            if (!step) {
              localStorage.login = "active";
              document.cookie = "cart=1";
            }
            onmessage = async e => {
              if (e.origin !== "http://localhost:PORT") return;
              await fetch("/TOKEN", {method:"POST", body:JSON.stringify(
                [step, localStorage.login || "", document.cookie, ...e.data])});
              if (step < 2) location.href = "http://127.0.0." +
                (step ? "1" : "2") + ":PORT/" + (step + 1);
            };
            </script><iframe src="http://localhost:PORT/frame"></iframe>
            """.replace("STEP", str(step)).replace("TOKEN", token).replace("PORT", str(port))
        else:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        self.wfile.write(html.encode())

    def do_POST(self):
        if self.path != "/" + token:
            self.send_error(404)
            return
        data = json.loads(self.rfile.read(min(1024, int(self.headers["Content-Length"]))))
        self.send_response(204)
        self.end_headers()
        results.put(data)


if __name__ == "__main__":
    exe = Path(sys.argv[1]).resolve(strict=True)
    results = queue.Queue()
    token = secrets.token_hex(16)
    with ExitStack() as stack:
        port = 0
        for host in ("127.0.0.1", "127.0.0.2"):
            server = stack.enter_context(ThreadingHTTPServer((host, port), Handler))
            port = server.server_port
            threading.Thread(target=server.serve_forever, daemon=True).start()
            stack.callback(server.shutdown)
        profile = stack.enter_context(tempfile.TemporaryDirectory())
        Path(profile, "user.js").write_text(
            'user_pref("zen.welcome-screen.seen", true);\n'
            'user_pref("browser.shell.checkDefaultBrowser", false);\n'
        )
        proc = subprocess.Popen([exe, "-headless", "-no-remote", "-profile", profile,
                                 f"http://127.0.0.1:{port}/0"])
        try:
            for step in range(3):
                row = results.get(timeout=25)
                print(row, flush=True)
                expected = [step, "active" if step != 1 else "", "cart=1" if step != 1 else "",
                            "saved" if step == 2 else "", "marker=saved" if step == 2 else "",
                            "saved", "marker=saved"]
                if row != expected:
                    raise AssertionError((row, expected))
        finally:
            proc.terminate()
            proc.wait(timeout=10)
            threading.Event().wait(2)  # Allow Windows child processes to close profile handles.
