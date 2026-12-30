# MPL-2.0. Disposable loopback profile probes only.
from browser import Browser
import hashlib, time, socket, base64
from pathlib import Path


def wait(check, timeout=90):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        result = check()
        if result:
            return result
        time.sleep(0.25)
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
        actual = self.js("return PathUtils.profileDir")
        if Path(actual).resolve() != PROFILE:
            raise ValueError("Unexpected profile")
        self.js("window.resizeTo(1140,760)")

    def snapshot(self, name):
        image = self.call("WebDriver:TakeScreenshot", {"full": False})["value"]
        (ROOT / (name + ".png")).write_bytes(base64.b64decode(image))

    def disconnect(self):
        self.call("Marionette:Quit", {"flags": ["eAttemptQuit"]})
        self.stream.close()
        self.sock.close()


def connect():
    try:
        return Live()
    except (OSError, EOFError):
        return None


def run_js(b, script, *args):
    value = b.js(
        """
      const done = arguments[arguments.length-1];
      const {PlacesUtils:P} = ChromeUtils.importESModule("resource://gre/modules/PlacesUtils.sys.mjs");
      const {AddonManager:A} = ChromeUtils.importESModule("resource://gre/modules/AddonManager.sys.mjs");
      const s = gZenWorkspaces, g = gBrowser, url = arguments[0];
      (async () => {"""
        + script
        + """})().then(done, e => done({error:String(e), stack:e.stack}));
    """,
        URL,
        *args,
        wait=True,
    )
    if isinstance(value, dict) and "error" in value:
        raise RuntimeError(value)
    return value


def seed(b, addon, extension):
    if (
        hashlib.sha256(addon.read_bytes()).hexdigest()
        != "5ed3c0e399a132a1e3b360ad62d2ffe001a6f12a2a53f862e7edb79760746e55"
    ):
        raise ValueError("Expected AMO British English Dictionary 4.0.9")
    b.call("Addon:Install", {"path": str(addon), "temporary": False})
    if (
        hashlib.sha256(extension.read_bytes()).hexdigest()
        != "448c63fbd4036ed913b85a93ea57480fd7a8f8dbcaa7d8a24f99b34443a9fad1"
    ):
        raise ValueError("Expected AMO Offline QR Code Generator 1.9")
    b.call("Addon:Install", {"path": str(extension), "temporary": False})
    run_js(
        b,
        """
      await P.history.insert({url:url+"archive", title:"Archive",
        visits:[{date:new Date(Date.now()-60000), transition:P.history.TRANSITIONS.LINK}]});
      await P.bookmarks.insert({parentGuid:P.bookmarks.toolbarGuid,
        url:url+"reading", title:"Rei reading list"});
      Services.prefs.setStringPref("rei.test.update.marker", "Fuji");
      Services.prefs.setIntPref("browser.tabs.tabMinWidth", 96);
      Services.prefs.setBoolPref("zen.workspaces.continue-where-left-off", true);
      Services.prefs.setBoolPref("rei.performance.memorySaver.enabled", true);
      Services.prefs.setStringPref("rei.performance.memorySaver.mode", "balanced");
      const {ContextualIdentityService:C} = ChromeUtils.importESModule("moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs");
      C.create("Fixture container", "fingerprint", "purple");
      const principal = Services.scriptSecurityManager.createContentPrincipal(
        Services.io.newURI(url), {});
      Services.perms.addFromPrincipal(principal, "geo", Services.perms.DENY_ACTION);
      const login = Cc["@mozilla.org/login-manager/loginInfo;1"].createInstance(Ci.nsILoginInfo);
      login.init(new URL(url).origin, new URL(url).origin, null, "fixture", "disposable-only", "user", "pass");
      await Services.logins.addLoginAsync(login);
      const work = await s.createAndSaveWorkspace("Research", undefined, true);
      await s.changeWorkspaceWithID(work.uuid);
      const pinned = g.addTrustedTab(url+"pinned", {skipAnimation:true});
      g.selectedTab = pinned;
      g.pinTab(pinned);
      g.selectedTab = g.addTrustedTab(url+"notes", {skipAnimation:true});
      return true;
    """,
    )
    wait(
        lambda: b.js(
            "return gBrowser.selectedBrowser.contentTitle === 'Research notes'"
        )
    )
    time.sleep(4)


def inspect(b):
    return run_js(
        b,
        """
      const addon = await A.getAddonByID("offline-qr-code@rugk.github.io");
      const dict = await A.getAddonByID("marcoagpinto@mail.telepac.pt");
      const bookmark = await P.bookmarks.fetch({url:url+"reading"});
      const history = await P.history.fetch(url+"archive", {includeVisits:true});
      const tabs = Array.from(s.allStoredTabs).filter(t => t.linkedBrowser.currentURI.spec.startsWith(url));
      const cookies = Array.from(Services.cookies.cookies);
      const app = Services.appinfo;
      const {ContextualIdentityService:C} = ChromeUtils.importESModule("moz-src:///toolkit/components/contextualidentity/ContextualIdentityService.sys.mjs");
      const principal = Services.scriptSecurityManager.createContentPrincipal(
        Services.io.newURI(url), {});
      const logins = await Services.logins.getAllLogins();
      const pref = name => Services.prefs.getPrefType(name) ? Services.prefs.getPrefType(name) === 128 ?
        Services.prefs.getBoolPref(name) : Services.prefs.getPrefType(name) === 64 ?
        Services.prefs.getIntPref(name) : Services.prefs.getStringPref(name) : null;
      return {
        app:[app.version, app.appBuildID, app.platformVersion, app.platformBuildID,
          ChromeUtils.importESModule("resource://gre/modules/AppConstants.sys.mjs").AppConstants.MOZ_APP_VERSION_DISPLAY],
        login:logins.some(l => l.origin === new URL(url).origin && l.username === "fixture" && l.password === "disposable-only"),
        permission:Services.perms.testPermissionFromPrincipal(principal, "geo"),
        containers:C.getPublicIdentities().map(i=>[i.userContextId,i.name,i.icon,i.color]),
        saver:["rei.performance.memorySaver.enabled","rei.performance.memorySaver.mode"].map(pref),
        hibernated:tabs.filter(t=>t.linkedBrowser.currentURI.spec.startsWith(url+"rest-") && t.hasAttribute("pending")).map(t=>t.linkedBrowser.currentURI.spec),
        privacy:["browser.contentblocking.category","network.trr.mode","privacy.fingerprintingProtection",
          "privacy.resistFingerprinting","extensions.activeThemeID"].map(pref),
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
    """,
    )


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
                self.send_header(
                    "Set-Cookie", "rei=fuji; Max-Age=86400; Path=/; SameSite=Lax"
                )
                Pages.seeded = True
            self.end_headers()
            self.wfile.write(html.encode())

    global URL
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Pages)
    URL = f"http://127.0.0.1:{server.server_port}/"
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server


def dormant_workspace(b):
    """Prepare genuine discarded tabs in an inactive workspace using Rei's manager."""
    from adaptive import BASE, call, until

    original = b.js(BASE + "return s.activeWorkspace")
    other = call(
        b,
        """
      const workspace = await s.createAndSaveWorkspace("Archive", undefined, true);
      await s.changeWorkspaceWithID(workspace.uuid);
      for (let i=0; i<4; i++) {
        const t = g.addTrustedTab(arguments[0]+"rest-"+i,{skipAnimation:true});
        if (i===0) g.selectedTab=t;
      }
      return [workspace.uuid]""",
        URL,
    )
    until(
        lambda: b.js(
            BASE
            + """return all().filter(t=>t.linkedBrowser.currentURI.spec.startsWith(arguments[0]+"rest-") &&
       t.linkedBrowser.contentTitle==="Field guide").length === 4""",
            URL,
        )
    )
    call(b, "await s.changeWorkspaceWithID(arguments[0]);return true", original)
    time.sleep(3)
    for _ in range(5):
        if not call(
            b, "return m.run({manual:true,immediate:true,space:arguments[0]})", other[0]
        ):
            break
    time.sleep(3)
    if len(inspect(b)["hibernated"]) < 2:
        raise RuntimeError("Inactive fixture tabs did not hibernate")
