"""Exercise b7 workspace restore in a disposable profile against loopback fixtures."""
import sys
import tempfile
import time

from adaptive import BASE, call, until
from browser import Browser
from run import fixture, guard


def check(b, root, observe=None):
    original = b.js(BASE + "return s.activeWorkspace")
    b.js(BASE + """
      for (let i = 0; i < 5; i++) {
        const t = g.addTrustedTab(arguments[0] + i, {skipAnimation:true});
        if (!i) g.selectedTab = t;
      }""", root)
    until(lambda: b.js(BASE + """return all().filter(t =>
       t.linkedBrowser.contentTitle?.startsWith("ready-")).length === 5"""))
    call(b, """const w = await s.createAndSaveWorkspace("Second", undefined, true);
      await s.changeWorkspaceWithID(w.uuid);
      g.selectedTab = g.addTrustedTab(arguments[0]+"8", {skipAnimation:true});
      return true""", root)
    until(lambda: b.js(BASE + 'return g.selectedBrowser.contentTitle === "ready-8"'))
    time.sleep(2)
    guard()
    unload = """return m.run({manual:true, immediate:true, space:arguments[0]})"""
    assert b.js(BASE + "return m.setWorkspaceRule(arguments[0],0)", original)
    assert call(b, unload, original) == 0
    assert b.js(BASE + "return m.setWorkspaceRule(arguments[0],null)", original)
    for _ in range(5):
        guard()
        if not call(b, unload, original):
            break
    stats = "return m.workspaceStats(window).get(arguments[0])"
    before = b.js(BASE + stats, original)
    assert before["pending"] >= 2, before
    print("before", before, flush=True)
    if observe:
        observe("inactive", original)
    call(b, "return m.restoreWorkspace(window,arguments[0],false)", original)
    until(lambda: b.js(BASE + """return s.activeWorkspace === arguments[0] &&
      g.selectedBrowser.contentTitle === "ready-0" """, original))
    assert b.js(BASE + stats, original)["pending"] > 0
    print("selective resume passed", flush=True)
    if observe:
        observe("resumed", original)
    call(b, "return m.restoreWorkspace(window,arguments[0],true)", original)
    until(lambda: b.js(BASE + """return all().filter(t =>
      !t.hasAttribute("pending") && t.linkedBrowser.contentTitle?.startsWith("ready-")).length === 6"""))
    assert b.js(BASE + stats, original)["pending"] == 0
    print("explicit restore all passed", flush=True)
    if observe:
        observe("restored", original)


if __name__ == "__main__":
    guard()
    server, root = fixture()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            browser = Browser(sys.argv[1], tmp, headless=True)
            try:
                check(browser, root)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()
