"""Windows b7 regression test. Run with a packaged rei.exe in a disposable profile."""
import argparse
import tempfile
from pathlib import Path

from adaptive import call, exercise, fixture, guard
from browser import Browser


def check_menu(browser, root, state):
    result = call(browser, """
      const {ZenSessionStore} = ChromeUtils.importESModule("resource:///modules/rei/ReiSessionManager.sys.mjs");
      const {SessionStore} = ChromeUtils.importESModule("moz-src:///browser/components/sessionstore/SessionStore.sys.mjs");
      const {ZenLittleWindow} = ChromeUtils.importESModule("resource:///modules/rei/littlewindow/ReiLittleWindow.sys.mjs");
      const check = (ok, why) => { if (!ok) throw Error(why); };
      const wait = ms => new Promise(resolve => window.setTimeout(resolve, ms));
      const origin = s.activeWorkspace, original = g.selectedTab;
      const id = s.getWorkspaces()[0].uuid, space = s.getWorkspaceFromId(id);
      const remembered = s.lastSelectedWorkspaceTabs[id];
      const pending = () => all().filter(t => t.hasAttribute("pending"));
      const before = pending();
      check(origin !== id && before.includes(remembered), "Need a pending remembered tab");
      ZenSessionStore.saveState(JSON.parse(SessionStore.getBrowserState()), true);
      const url = arguments[0] + "101";
      const lw = ZenLittleWindow.open({openerWindow: window, url, atPointer: false});
      for (let i = 0; i < 250 && lw?.gBrowser?.selectedBrowser?.contentTitle !== "ready-101"; i++) {
        await wait(80);
      }
      check(lw?.gBrowser?.selectedBrowser?.contentTitle === "ready-101", "Little Window failed to load");
      const source = lw.gBrowser.selectedTab;
      const documentId = tab => tab.linkedBrowser.browsingContext.currentWindowGlobal.innerWindowId;
      const initial = documentId(source);
      const selected = [], restores = [];
      const select = e => selected.push(e.target);
      const restore = e => restores.push(e.target);
      window.addEventListener("TabSelect", select, true);
      window.addEventListener("SSTabRestoring", restore, true);
      try {
        const popup = lw.document.getElementById("zen-little-window-spaces-popup");
        const ui = lw.gZenLittleWindow;
        for (const scenario of ["locked", "missing", "available"]) {
          popup.dispatchEvent(new lw.Event("popupshowing", {bubbles: true}));
          const item = Array.from(popup.children).find(el => el.getAttribute("zen-workspace-id") === id);
          check(item && !item.disabled, "Missing menu item");
          // A menu may go stale between popupshowing and command dispatch.
          const target = scenario === "missing" ? Services.uuid.generateUUID().toString() : id;
          item.setAttribute("zen-workspace-id", target);
          const oldLock = space.locked;
          const open = ui.openInSpace;
          let operation, received;
          try {
            if (scenario === "locked") {
              space.locked = true;
              check(s.isSpaceLocked(id), "Destination lock did not take effect");
            }
            if (scenario === "missing") check(!s.getWorkspaceFromId(target), "Expected absent space");
            // Capture the actual async command so a delayed rejection cannot pass silently.
            ui.openInSpace = function(requested) {
              received = requested;
              return operation = open.call(this, requested);
            };
            item.doCommand();
            check(received === target && operation, "Command did not reach Open in Space");
            const result = await operation;
            if (scenario === "available") {
              check(result === window, "Move failed");
              break;
            }
            check(result === null && !lw.closed && lw.gBrowser.selectedTab === source &&
              source.isConnected && documentId(source) === initial && s.activeWorkspace === origin &&
              g.selectedTab === original && !selected.length && !restores.length &&
              s.lastSelectedWorkspaceTabs[id] === remembered && remembered.hasAttribute("pending"),
              scenario + " destination changed browser state");
          } finally {
            if (!lw.closed) delete ui.openInSpace;
            if (scenario === "locked") space.locked = oldLock;
          }
        }
        await wait(2000);
        const incoming = g.selectedTab;
        check(lw.closed && s.activeWorkspace === id && incoming.getAttribute("zen-workspace-id") === id &&
          incoming.linkedBrowser.currentURI.spec === url && documentId(incoming) === initial,
          "Incoming document was lost or reloaded");
        check(selected.length === 1 && selected[0] === incoming && !restores.length,
          "Selections: " + selected.length + ", restores: " + restores.length);
        const after = new Set(pending());
        check(after.size === before.length && before.every(t => after.has(t)), "Pending tabs changed");
        return {pending: after.size, selections: selected.length, restores: restores.length};
      } finally {
        window.removeEventListener("TabSelect", select, true);
        window.removeEventListener("SSTabRestoring", restore, true);
        if (!lw.closed) lw.close();
      }
    """, root)
    if result["pending"] != state["pending"]:
        raise RuntimeError(result)
    print("PASS locked, missing, available", result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe")
    parser.add_argument("--full", action="store_true", help="100 tabs across 20 workspaces")
    args = parser.parse_args()
    args.tabs, args.spaces = (100, 20) if args.full else (10, 2)
    args.diagnostic = args.minutes = args.cycles = args.pressure = False
    guard()
    server, root = fixture()
    try:
        with tempfile.TemporaryDirectory() as folder:
            args.out = Path(folder) / "setup.jsonl"
            prefs = {"rei.performance.memorySaver.enabled": True,
                     "rei.performance.memorySaver.mode": "balanced",
                     "zen.spaces.lock.enabled": True}
            browser = Browser(args.exe, folder, prefs, headless=True)
            try:
                exercise(browser, root, args, "balanced", 0, after_aging=check_menu)
            finally:
                browser.close()
    finally:
        server.shutdown()
        server.server_close()


if __name__ == "__main__":
    main()
