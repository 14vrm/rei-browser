"""MPL-2.0. Run against fresh GitHub packages in an isolated lab directory."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks/memory"))
import base64, configparser, hashlib, http.server, json, os, shutil, socket, ssl, subprocess, threading, time
import profile_fixture as pf

D = Path(sys.argv[3]).resolve(strict=True)
case = sys.argv[1]
mode = sys.argv[2]
if not case.isalnum() or mode not in (
    "good",
    "bad",
    "interrupt",
    "stale",
    "digest",
    "timer",
    "workspace",
    "multi",
    "truncated",
    "endpoint",
    "migration",
    "ui",
    "uierror",
    "offline",
):
    raise ValueError("Invalid test case")
R = D / case
R.mkdir()
exe = R / "rei/rei.exe"
shutil.copytree(D / "base/rei", exe.parent)
pf.PROFILE = R / "profile"
pf.ROOT = R
pf.PROFILE.mkdir()


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def tree(folder):
    return {
        p.relative_to(folder).as_posix(): sha(p)
        for p in folder.rglob("*")
        if p.is_file()
    }


def appid(folder):
    ini = configparser.ConfigParser(interpolation=None)
    ini.read(folder / "application.ini")
    return ini["App"]["BuildID"]


old = appid(exe.parent)
new = appid(D / "target/rei")
before = tree(exe.parent)
target = tree(D / "target/rei")
assert old < new
mar = D / ("bad.mar" if mode == "bad" else "signed.mar")
blobhash = hashlib.file_digest(mar.open("rb"), "sha512").hexdigest()
size = mar.stat().st_size
xml = (D / ("bad.json" if mode == "bad" else "manifest.json")).read_bytes()
if mode == "stale":
    xml = xml.replace(b"reimar", b"reixxx")
if mode == "digest":
    mar = D / "bad.mar"
(R / "metadata.json").write_bytes(xml)


class Handler(http.server.BaseHTTPRequestHandler):
    requests = []
    checks = 0
    interrupted = False

    def do_GET(self):
        path = self.path.split("?")[0]
        if path.startswith("/updates/browser/") and path.endswith("/reimar/update.xml"):
            Handler.checks += 1
            if mode in ("ui", "uierror"):
                time.sleep(2)
            if mode in ("offline", "uierror") or (
                mode == "endpoint" and Handler.checks == 1
            ):
                self.send_error(503)
                return
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(xml)))
            self.end_headers()
            self.wfile.write(xml)
        elif path == "/complete.mar":
            start = 0
            if self.headers.get("Range"):
                start = int(self.headers["Range"].split("=")[1].split("-")[0])
            Handler.requests.append(start)
            print("Download", start, size, flush=True)
            self.send_response(206 if start else 200)
            if start:
                self.send_header("Content-Range", f"bytes {start}-{size - 1}/{size}")
            self.send_header("Content-Type", "application/octet-stream")
            self.send_header("Accept-Ranges", "bytes")
            self.send_header("ETag", '"' + blobhash + '"')
            length = 1048576 if mode == "truncated" else size - start
            self.send_header("Content-Length", str(length))
            self.end_headers()
            with mar.open("rb") as f:
                f.seek(start)
                if mode == "truncated":
                    self.wfile.write(f.read(length))
                elif mode == "interrupt" and not Handler.interrupted:
                    Handler.interrupted = True
                    self.wfile.write(f.read(1048576))
                    self.close_connection = True
                else:
                    if mode == "ui":
                        while block := f.read(1024 * 1024):
                            self.wfile.write(block)
                            time.sleep(0.05)
                    else:
                        shutil.copyfileobj(f, self.wfile)
        else:
            self.send_error(404)


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False


server = Server(("127.0.0.1", 48973), Handler)
ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
pem = D / "keys/https-temp.pem"
try:
    ctx.load_cert_chain(D / "fixture.pem", pem)
finally:
    pem.unlink(missing_ok=True)
server.socket = ctx.wrap_socket(server.socket, server_side=True)
threading.Thread(target=server.serve_forever, daemon=True).start()
pages = pf.pages()
with socket.socket() as sock:
    sock.bind(("127.0.0.1", 0))
    pf.PORT = sock.getsockname()[1]
prefs = {
    "marionette.port": pf.PORT,
    "browser.shell.checkDefaultBrowser": False,
    "zen.welcome-screen.seen": True,
    "browser.aboutwelcome.enabled": False,
    "startup.homepage_welcome_url": "",
    "startup.homepage_welcome_url.additional": "",
    "browser.startup.page": 3,
    "browser.sessionstore.interval": 1000,
    "app.update.BITS.enabled": False,
    "app.update.log": True,
    "app.update.staging.enabled": True,
    "app.update.service.enabled": False,
    "app.update.disabledForTesting": False,
}
if mode == "timer":
    prefs.update(
        {
            "app.update.lastUpdateTime.background-update-timer": int(time.time())
            - 172800,
            "app.update.timerFirstInterval": 30000,
        }
    )
(pf.PROFILE / "user.js").write_text(
    "".join(f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items())
)


def start(program=exe):
    proc = subprocess.Popen(
        [
            program,
            "-no-remote",
            "-profile",
            pf.PROFILE,
            "-headless",
            "--marionette",
            "--remote-allow-system-access",
        ],
        env=dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"),
        stdout=log,
        stderr=subprocess.STDOUT,
    )
    b = pf.wait(pf.connect)
    print(
        "Running",
        b.pid,
        b.js(
            "return [Services.appinfo.appBuildID,Services.appinfo.version,Services.appinfo.platformVersion,Services.appinfo.updateURL]"
        ),
        flush=True,
    )
    return proc, b


PRE = """
const aus=Cc["@mozilla.org/updates/update-service;1"].getService(Ci.nsIApplicationUpdateService);
const um=Cc["@mozilla.org/updates/update-manager;1"].getService(Ci.nsIUpdateManager);
"""


def capture(name, b):
    time.sleep(2)
    data = pf.inspect(b)
    print(name, json.dumps(data), flush=True)
    (R / (name + ".json")).write_text(json.dumps(data, indent=2))
    b.snapshot(name)
    return data


def observe():
    state = b.js(
        PRE
        + """return [aus.currentState,um.internal.readyUpdate?.state,um.internal.readyUpdate?.buildID,window.reiEvents];"""
    )
    return state


def save_logs(step):
    for f in (up / "updates").rglob("*"):
        if f.is_file() and f.suffix in (".log", ".status", ".version"):
            shutil.copyfile(f, R / (step + "-" + f.name))


log = (R / "gecko.log").open("wb")
b = None
try:
    assets = D / "addons"
    if mode == "migration":
        previous = R / "previous"
        shutil.copytree(D / "b7" / "rei", previous)
        proc, b = start(previous / "rei.exe")
        if b.js("return Services.appinfo.version") != "1.28b7":
            raise RuntimeError("Expected b7 source profile")
        pf.seed(b, assets / "dictionary.xpi", assets / "extension.xpi")
        legacy = capture("legacy", b)
        b.disconnect()
        b = None
        proc.wait(60)
    proc, b = start()
    assert b.js("return Services.appinfo.appBuildID") == old
    up = Path(b.js('return Services.dirsvc.get("UpdRootD",Ci.nsIFile).path'))
    print("Update directory", up, flush=True)
    b.js(
        """Cc["@mozilla.org/security/x509certdb;1"].getService(Ci.nsIX509CertDB)
   .addCertFromBase64(arguments[0],"C,,","Rei loopback CA");""",
        (D / "fixture-ca.b64").read_text(),
    )
    if mode != "migration":
        pf.seed(b, assets / "dictionary.xpi", assets / "extension.xpi")
    if mode == "workspace":
        pf.dormant_workspace(b)
    data = capture("before", b)
    if mode == "migration" and any(
        legacy[k] != data.get(k) for k in legacy if k != "app"
    ):
        raise RuntimeError("b7 profile migration mismatch")
    print(
        "Eligibility",
        b.js(
            PRE
            + """return [aus.disabled,aus.canCheckForUpdates,aus.canApplyUpdates,aus.canStageUpdates,aus.isAppBaseDirWritable];"""
        ),
        flush=True,
    )
    if mode == "multi":
        b.js("window.reiSecond=OpenBrowserWindow()")
        pf.wait(
            lambda: b.js(
                "return window.reiSecond?.gBrowserInit?.delayedStartupFinished"
            ),
            20,
        )
    print(
        "Check started",
        b.js(
            PRE
            + """
 window.reiEvents=[];
 for (const topic of ["update-available","update-error","update-staged","update-downloaded","update-swap","update-check-start","update-check-stop"]) {
  Services.obs.addObserver((sub,t,d)=>window.reiEvents.push([t,d]),topic);
 }
 if (arguments[0]) {
  arguments[1]("observing timer");
 } else {
  aus.checkForBackgroundUpdates().then(arguments[1],e=>arguments[1](String(e)));
 }
 """,
            mode in ("timer", "ui", "uierror"),
            wait=True,
        ),
        flush=True,
    )
    if mode.startswith("ui"):
        import ui_fixture as ui

        ui.begin(b, R, mode, Handler)
    last = None
    started = time.monotonic()
    telemetry = []
    import psutil

    parent = psutil.Process(b.pid)
    for i in range(240):
        state = observe()
        if mode == "endpoint" and Handler.checks == 1 and i == 12:
            b.js(PRE + "aus.checkForBackgroundUpdates()")
        private = cpu = 0
        for child in [parent, *parent.children(recursive=True)]:
            try:
                private += child.memory_info().private
                times = child.cpu_times()
                cpu += times.user + times.system
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        telemetry.append(
            dict(t=time.monotonic() - started, state=state[0], private=private, cpu=cpu)
        )
        if mode.startswith("ui") and ui.watch(b, R, mode, Handler):
            break
        if last != state:
            print("State", state, flush=True)
            last = state
        if state[0] == 5 or (
            mode != "endpoint" and any(x[0] == "update-error" for x in state[-1])
        ):
            break
        if mode == "bad" and state[0] == 1 and i > 20:
            break
        if i == (180 if mode == "timer" else 70) and state[0] == 1:
            break
        time.sleep(0.5)
    time.sleep(2)
    (R / "measurements.json").write_text(json.dumps(telemetry, indent=2))
    print("Before quit", observe(), flush=True)
    if mode == "multi":
        if not b.js("return !window.reiSecond.closed"):
            raise RuntimeError("Second window closed prematurely")
        b.js("window.reiSecond.close()")
    if mode.startswith("ui"):
        ui.finish(b, R)
    save_logs("before")
    restart_start = time.monotonic()
    b.disconnect()
    b = None
    proc.wait(60)
    time.sleep(1)
    save_logs("quit")
    proc, b = start()
    print(
        "Restart seconds with one second harness delay",
        time.monotonic() - restart_start,
        flush=True,
    )
    after = capture("after", b)
    print("After", observe(), flush=True)
    if mode == "ui":
        ui.history(b, R)
    time.sleep(2)
    save_logs("after")
    b.disconnect()
    b = None
    time.sleep(3)
    save_logs("exit")
    result = tree(exe.parent)
    reject = mode in ("bad", "stale", "digest", "offline", "uierror", "truncated")
    ref = before if reject else target
    diffs = [
        name
        for name in sorted(result.keys() | ref.keys())
        if ref.get(name) != result.get(name)
    ]
    print("File differences", diffs, flush=True)
    print(
        "Profile match",
        {k: data[k] == after.get(k) for k in data if k != "app"},
        flush=True,
    )
    print("Build", appid(exe.parent), old, new, flush=True)
    if (
        not data.get("login")
        or data.get("permission") != 2
        or not data["cookie"]
        or not data["history"]
        or not data["bookmark"]
    ):
        raise RuntimeError("Incomplete initial profile")
    if any(after.get(k) != v for k, v in data.items() if k != "app"):
        raise RuntimeError("Profile mismatch")
    if (
        after["app"][1] != (old if reject else new)
        or any(result.get(k) != v for k, v in ref.items())
        or (reject and diffs)
    ):
        raise RuntimeError("Installed package mismatch")
    if mode == "bad" and "failed: 19" not in (R / "after-last-update.log").read_text():
        raise RuntimeError("Expected native signature rejection")
    if mode == "truncated" and not Handler.requests:
        raise RuntimeError("No truncated package requested")
    if not Handler.checks:
        raise RuntimeError("No metadata request observed")
    if mode.startswith("ui"):
        needed = ["checking", "settings-light", "settings-dark", "about"]
        needed += (
            ["available", "available-about", "downloading", "downloading-about",
             "ready", "history"]
            if mode == "ui"
            else ["failure"]
        )
        for image in needed:
            if not (R / (image + ".png")).is_file():
                raise RuntimeError("Missing observed state: " + image)
    if mode in ("offline", "uierror", "stale") and Handler.requests:
        raise RuntimeError("Unexpected download from an unverified manifest")
    if mode == "digest" and (not Handler.requests or "update-staged" in str(state)):
        raise RuntimeError("Unexpected staging or missing download for digest mismatch")
    if mode == "interrupt" and 1048576 not in Handler.requests:
        raise RuntimeError("Download was not interrupted")
finally:
    if b:
        try:
            b.disconnect()
        except Exception:
            pass
    server.shutdown()
    server.server_close()
    pages.shutdown()
    pages.server_close()
    log.close()
