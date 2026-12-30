"""MPL-2.0. Capture the tested Gecko windows via the existing snapshot method."""

import base64
import time
from profile_fixture import wait

settings = 'ChromeUtils.importESModule("resource:///modules/rei/settings/ReiSettings.sys.mjs").ZenSettings'
take = """
const done=arguments[arguments.length-1];
(async()=>{
 const w=TARGET;
 const width=w.innerWidth,height=w.innerHeight;
 const bitmap=await w.browsingContext.currentWindowGlobal.drawSnapshot(new w.DOMRect(0,0,width,height),1,"white");
 const canvas=w.document.createElementNS("http://www.w3.org/1999/xhtml","canvas");
 canvas.width=width;canvas.height=height;
 canvas.getContext("2d").drawImage(bitmap,0,0);
 bitmap.close();return canvas.toDataURL();
})().then(done,e=>done("error "+e));
"""

win = settings + ".window"
about = 'Services.wm.getMostRecentWindow("Browser:About")'
doc = win + ".document"
action = doc + '.getElementById("rei-update-action")'
status = doc + '.getElementById("rei-update-status")'


def snap(b, root, name, expr=win):
    time.sleep(0.35)
    image = b.js(take.replace("TARGET", expr), wait=True)
    if not image.startswith("data:image/png"):
        raise RuntimeError(image[:100])
    (root / (name + ".png")).write_bytes(base64.b64decode(image.split(",")[1]))


def open_settings(b):
    b.js(settings + ".open('general')")
    wait(
        lambda: b.js(
            "return !!"
            + win
            + "?.document.getElementById('rei-update-details')?.textContent"
        ),
        15,
    )
    b.js(doc + ".getElementById('rei-update-group').scrollIntoView({block:'center'})")


def probe_checks(b):
    """Wrap the real AppUpdater entry point to detect checks from window opening."""
    b.js(
        """
        const {AppUpdater} = ChromeUtils.importESModule("resource://gre/modules/AppUpdater.sys.mjs");
        if (!window.reiCheckProbe) {
          const original = AppUpdater.prototype.check;
          window.reiCheckProbe = {calls: 0};
          AppUpdater.prototype.check = function(...args) {
            window.reiCheckProbe.calls++;
            return original.apply(this, args);
          };
        }
        """
    )


def checks(b):
    return b.js("return window.reiCheckProbe.calls")


def reopen_about(b, root, name, server):
    """Open the other frame while an update is active; neither may check."""
    before_calls = checks(b)
    before_checks = server.checks
    before_requests = len(server.requests)
    b.js(
        win
        + ".openDialog('chrome://browser/content/rei-components/windows/rei-about.xhtml','','chrome,dependent')"
    )
    time.sleep(1)
    snap(b, root, name + "-about", about)
    b.js(about + ".close()")
    if checks(b) != before_calls:
        raise RuntimeError("Opening About during an update initiated another check")
    if server.checks != before_checks or len(server.requests) != before_requests:
        raise RuntimeError("Opening About during an update made a network request")


def begin(b, root, mode, server):
    probe_checks(b)
    prior = server.checks
    b.js('Services.prefs.setIntPref("ui.systemUsesDarkTheme",0)')
    open_settings(b)
    b.js(win + '.document.documentElement.style.colorScheme="light"')
    snap(b, root, "settings-light")
    b.js('Services.prefs.setIntPref("ui.systemUsesDarkTheme",1)')
    b.js(win + '.document.documentElement.style.colorScheme="dark"')
    snap(b, root, "settings-dark")
    b.js(
        win
        + ".openDialog('chrome://browser/content/rei-components/windows/rei-about.xhtml','','chrome,dependent')"
    )
    time.sleep(1)
    snap(b, root, "about", about)
    b.js(about + ".close()")
    if mode == "ui":
        b.js(
            "const box="
            + doc
            + ".getElementById('rei-update-auto'); if (box.checked) box.click();"
        )
        time.sleep(1)
        enabled = b.js(
            """
          const done=arguments[0];
          ChromeUtils.importESModule("resource://gre/modules/UpdateUtils.sys.mjs")
            .UpdateUtils.getAppUpdateAutoEnabled().then(done);
        """,
            wait=True,
        )
        if enabled:
            raise RuntimeError("Notify-before-download preference did not persist")
        print("Automatic download preference", enabled, flush=True)
    if checks(b) != 0:
        raise RuntimeError("Opening Settings or About called AppUpdater.check")
    if server.checks != prior or server.requests:
        raise RuntimeError("Opening Settings or About initiated another check")
    print("Manual check requested", flush=True)
    b.js(action + ".click()")
    snap(b, root, "checking")


def watch(b, root, mode, server):
    key = b.js("return " + status + ".getAttribute('data-l10n-id')")
    name = {
        "zen-about-update-available": "available",
        "zen-about-update-downloading": "downloading",
        "zen-about-update-applying": "staging",
        "zen-about-update-ready": "ready",
        "zen-about-update-checking-failed": "failure",
        "zen-about-update-internal-error": "failure",
    }.get(key)
    if name and not (root / (name + ".png")).exists():
        snap(b, root, name)
        if name in ("available", "downloading", "staging"):
            reopen_about(b, root, name, server)
        if name == "available":
            b.js(action + ".click()")
    return name in ("ready", "failure")


def finish(b, root):
    snap(b, root, "final")
    b.js(win + ".close()")


def history(b, root):
    open_settings(b)
    b.js(doc + ".getElementById('rei-update-history').open=true")
    time.sleep(1)
    snap(b, root, "history")
    for i in range(2):
        b.js(action + ".click()")
        wait(
            lambda: b.js(
                "return "
                + status
                + ".getAttribute('data-l10n-id')==='zen-about-update-up-to-date'"
            ),
            30,
        )
        snap(b, root, "current-" + str(i))
    b.js(win + ".close()")
