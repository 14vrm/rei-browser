"""Windows only. Drive real compiled applications and inspect live Gecko state."""
import base64
import hashlib
import json
import os
import socket
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "benchmarks/memory"))
from browser import Browser

ROOT = Path(sys.argv[1]).resolve()
if ROOT.parent != Path(os.environ["LOCALAPPDATA"]) / "ReiB8Lab" or not ROOT.name.startswith("run-"):
    raise ValueError("Only disposable lab installations may be tested")
PROFILE = ROOT / "profile"
PROFILE.mkdir(exist_ok=True)
ORIGINAL = (ROOT / "current").read_text()
TARGET = (ROOT / "target").read_text()
PORT = None


def wait(check, timeout=90):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(.25)
    raise TimeoutError(check)


class Live(Browser):
    def __init__(self):
        self.seq = 0
        self.sock = socket.create_connection(("127.0.0.1", PORT), 1)
        self.sock.settimeout(60)
        self.stream = self.sock.makefile("rb")
        self.read()
        caps = self.call("WebDriver:NewSession", {"capabilities": {"alwaysMatch": {}}})
        self.pid = caps["capabilities"]["moz:processID"]
        self.call("Marionette:SetContext", {"value": "chrome"})
        actual = self.js('return PathUtils.profileDir')
        if Path(actual).resolve() != PROFILE:
            raise ValueError("Unexpected profile")
        self.js("window.resizeTo(1140,760)")

    def snapshot(self, name):
        image = self.call("WebDriver:TakeScreenshot", {"full": False})["value"]
        (ROOT / (name + ".png")).write_bytes(base64.b64decode(image))

    def disconnect(self, restart=False):
        if restart:
            try:
                self.js("document.querySelector('#rei-lab button').doCommand()")
            except (EOFError, ConnectionError):
                pass
        else:
            self.call("Marionette:Quit", {"flags": ["eAttemptQuit"]})
        self.stream.close()
        self.sock.close()


def connect():
    try:
        return Live()
    except (OSError, EOFError):
        return None


def start(scenario):
    global PORT
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        PORT = sock.getsockname()[1]
    prefs = {"marionette.port": PORT, "browser.shell.checkDefaultBrowser": False,
             "zen.welcome-screen.seen": True, "browser.aboutwelcome.enabled": False,
             "startup.homepage_welcome_url": "", "startup.homepage_welcome_url.additional": "",
             "browser.startup.page": 3, "browser.sessionstore.interval": 1000}
    (PROFILE / "user.js").write_text("".join(
        f'user_pref("{key}", {json.dumps(value)});\n' for key, value in prefs.items()))
    (ROOT / "scenario").write_text(scenario)
    current = (ROOT / "current").read_text()
    proc = subprocess.Popen([ROOT / current / "ReiB8.exe"], cwd=ROOT,
                            env=dict(os.environ, REI_LAB_TEST="1", MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"))
    return proc, wait(connect)


def status(b):
    return b.js("return document.querySelector('#rei-lab label')?.value || ''")


def run_js(b, script, *args):
    value = b.js("""
      const done = arguments[arguments.length-1];
      const {PlacesUtils:P} = ChromeUtils.importESModule("resource://gre/modules/PlacesUtils.sys.mjs");
      const {AddonManager:A} = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
      const s = gZenWorkspaces, g = gBrowser, url = arguments[0];
      (async () => {""" + script + """})().then(done, e => done({error:String(e), stack:e.stack}));
    """, URL, *args, wait=True)
    if isinstance(value, dict) and "error" in value:
        raise RuntimeError(value)
    return value


def seed(b, addon, extension):
    if hashlib.sha256(addon.read_bytes()).hexdigest() != "5ed3c0e399a132a1e3b360ad62d2ffe001a6f12a2a53f862e7edb79760746e55":
        raise ValueError("Expected AMO British English Dictionary 4.0.9")
    b.call("Addon:Install", {"path": str(addon), "temporary": False})
    if hashlib.sha256(extension.read_bytes()).hexdigest() != "448c63fbd4036ed913b85a93ea57480fd7a8f8dbcaa7d8a24f99b34443a9fad1":
        raise ValueError("Expected AMO Offline QR Code Generator 1.9")
    b.call("Addon:Install", {"path": str(extension), "temporary": False})
    run_js(b, """
      await P.history.insert({url:url+"archive", title:"Archive",
        visits:[{date:new Date(Date.now()-60000), transition:P.history.TRANSITIONS.LINK}]});
      await P.bookmarks.insert({parentGuid:P.bookmarks.toolbarGuid,
        url:url+"reading", title:"Rei reading list"});
      Services.prefs.setStringPref("rei.test.update.marker", "Fuji");
      Services.prefs.setIntPref("browser.tabs.tabMinWidth", 96);
      Services.prefs.setBoolPref("zen.workspaces.continue-where-left-off", true);
      const work = await s.createAndSaveWorkspace("Research", undefined, true);
      await s.changeWorkspaceWithID(work.uuid);
      const pinned = g.addTrustedTab(url+"pinned", {skipAnimation:true});
      g.selectedTab = pinned;
      g.pinTab(pinned);
      g.selectedTab = g.addTrustedTab(url+"notes", {skipAnimation:true});
      return true;
    """)
    wait(lambda: b.js("return gBrowser.selectedBrowser.contentTitle === 'Research notes'"))
    time.sleep(4)


def inspect(b):
    return run_js(b, """
      const addon = await A.getAddonByID("offline-qr-code@rugk.github.io");
      const dict = await A.getAddonByID("marcoagpinto@mail.telepac.pt");
      const bookmark = await P.bookmarks.fetch({url:url+"reading"});
      const history = await P.history.fetch(url+"archive", {includeVisits:true});
      const tabs = Array.from(s.allStoredTabs).filter(t => t.linkedBrowser.currentURI.spec.startsWith(url));
      const cookies = Array.from(Services.cookies.cookies);
      const app = Services.appinfo;
      return {
        app:[app.version, app.appBuildID, app.platformVersion, app.platformBuildID,
          ChromeUtils.importESModule("resource://gre/modules/AppConstants.sys.mjs").AppConstants.MOZ_APP_VERSION_DISPLAY],
        bookmark:bookmark && [bookmark.title, bookmark.guid],
        history:history?.visits?.map(v => v.date.getTime()),
        cookie:cookies.filter(c => c.host==="127.0.0.1" && c.name==="rei").map(c=>[c.value,c.expiry]),
        extension:addon && [addon.id,addon.version,addon.isActive,addon.signedState],
        dictionary:dict && [dict.id,dict.version,dict.isActive,dict.signedState],
        preferences:[Services.prefs.getStringPref("rei.test.update.marker",""),Services.prefs.getIntPref("browser.tabs.tabMinWidth")],
        workspaces:s.getWorkspaces().map(w=>[w.name,w.uuid]),
        active:s.activeWorkspace,
        tabs:tabs.map(t=>[t.linkedBrowser.currentURI.spec.slice(url.length), t.pinned,
          t.getAttribute("zen-workspace-id"),t===g.selectedTab])
      };
    """)


def pages():
    import http.server
    import threading

    class Pages(http.server.BaseHTTPRequestHandler):
        seeded = False
        def do_GET(self):
            title = "Research notes" if self.path == "/notes" else "Field guide"
            html = f"""<!doctype html><title>{title}</title>
              <style>body{{background:#f6f2fb;color:#302346;padding:10%;font:18px system-ui}}
              h1{{font:48px Georgia}} small{{letter-spacing:3px;color:#754f95}}</style>
              <small>REI &nbsp; / &nbsp; PROFILE FIXTURE</small>
              <h1>{title}</h1><p>Local session page &middot; Research workspace</p>"""
            self.send_response(200)
            self.send_header("Content-Type", "text/html")
            if self.path == "/notes" and not Pages.seeded:
                self.send_header("Set-Cookie", "rei=fuji; Max-Age=86400; Path=/; SameSite=Lax")
                Pages.seeded = True
            self.end_headers()
            self.wfile.write(html.encode())

    global URL
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    URL = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def tree(name):
    folder = ROOT / name
    result = {}
    for file in sorted(folder.rglob("*")):
        if file.is_file():
            with file.open("rb") as stream:
                result[file.relative_to(folder).as_posix()] = hashlib.file_digest(stream, "sha256").hexdigest()
    return result


def capture(b, name, expected, build):
    wait(lambda: expected in status(b))
    time.sleep(2)
    data = inspect(b)
    print(name, b.pid, status(b), data, flush=True)
    b.snapshot(name)
    (ROOT / (name + ".json")).write_text(json.dumps(dict(
        pid=b.pid, status=status(b), **data), indent=2))
    if data.pop("app") != ["1.28b8", build, "162.0.2", "20261229135323", "b8"]:
        raise ValueError("Wrong application or engine build")
    if not (data["bookmark"][0] == "Rei reading list" and data["history"]
            and data["cookie"] and data["cookie"][0][0] == "fuji"
            and data["extension"][2] and data["extension"][3] > 0
            and data["dictionary"][2] and data["dictionary"][3] > 0
            and data["preferences"] == ["Fuji", 96] and len(data["workspaces"]) == 2
            and data["workspaces"][1] == ["Research", data["active"]]
            and data["tabs"] == [["pinned", True, data["active"], False],
                                 ["notes", False, data["active"], True]]):
        raise ValueError("Incomplete profile fixture")
    return data


def check(ok, why):
    if not ok:
        raise ValueError(why)


def restart(b):
    old = b.pid
    b.disconnect(True)
    def reconnected():
        candidate = connect()
        if candidate and candidate.pid == old:
            raise RuntimeError("Connected to old browser")
        return candidate
    time.sleep(2)
    return wait(reconnected)


def exercise(addon, extension):
    old = tree(ORIGINAL)
    expected = tree("reference")
    check(TARGET > ORIGINAL, "Build order")
    proc, b = start("postpone")
    try:
        seed(b, addon, extension)
        baseline = capture(b, "01-postponed", "Ready to restart", ORIGINAL)
    finally:
        b.disconnect()
        proc.wait(45)
    check((ROOT / "current").read_text() == ORIGINAL, "Unrequested update")
    proc, b = start("metadata")
    try:
        check(capture(b, "01-signature", "Metadata signature rejected", ORIGINAL) == baseline,
              "Profile changed after bad metadata")
    finally:
        b.disconnect()
        proc.wait(45)
    proc, b = start("tamper")
    try:
        check(capture(b, "02-rejected", "Package signature rejected", ORIGINAL) == baseline,
              "Profile changed after tampering")
        check(not (ROOT / "staged.zip").exists() and not (ROOT / TARGET).exists(),
              "Invalid payload staged")
    finally:
        b.disconnect()
        proc.wait(45)
    check(tree(ORIGINAL) == old, "Original application changed")
    proc, b = start("locked")
    try:
        check(capture(b, "03-before-lock", "Ready to restart", ORIGINAL) == baseline, "Reopen")
        # On Windows this denies delete sharing and forces the atomic replace to fail.
        with (ROOT / "current").open("rb"):
            b = restart(b)
            check(capture(b, "04-recovered", "Installation failed", ORIGINAL) == baseline,
                  "Recovery failed")
    finally:
        b.disconnect()
        proc.wait(45)
    check(tree(ORIGINAL) == old and not (ROOT / TARGET).exists(), "Rollback failed")
    proc, b = start("interrupt")
    try:
        check(capture(b, "05-retried", "Ready to restart", ORIGINAL) == baseline, "Retry failed")
        check("Interrupted - retrying" in (ROOT / "events.log").read_text(), "No interrupted transfer")
        b = restart(b)
        check(capture(b, "06-updated", "Up to date", TARGET) == baseline, "Profile changed")
    finally:
        b.disconnect()
        proc.wait(45)
    check((ROOT / "current").read_text() == TARGET and tree(TARGET) == expected,
          "Installed files differ from clean application")
    proc, b = start("current")
    try:
        check(capture(b, "07-current", "Up to date", TARGET) == baseline, "Reopen failed")
    finally:
        b.disconnect()
        proc.wait(45)
    print("PASS", ORIGINAL, TARGET, len(old), len(expected), flush=True)


if __name__ == "__main__":
    server = pages()
    try:
        exercise(Path(sys.argv[2]).resolve(), Path(sys.argv[3]).resolve())
    finally:
        server.shutdown()
        server.server_close()
