/* MPL-2.0 */
import test from "node:test";
import assert from "node:assert/strict";
import {
  TOR_WINDOW_AVAILABLE, openTorWindow, runIsolatedSession, torProfilePreferences,
} from "../src/rei/common/modules/ReiTorWindow.mjs";

test("no production Tor launch before independent isolation tests", async () => {
  assert.equal(TOR_WINDOW_AVAILABLE, false);
  await assert.rejects(openTorWindow(), /disabled/);
});

test("Tor profile is private and never uses a shared browser proxy", () => {
  for (const port of [0, -1, 65536, 1.1, "9050", null]) {
    assert.throws(() => torProfilePreferences(port), RangeError);
  }
  const p = torProfilePreferences(19050);
  assert.ok(Object.isFrozen(p));
  assert.equal(p["browser.privatebrowsing.autostart"], true);
  assert.equal(p["network.proxy.socks_remote_dns"], true);
  assert.equal(p["network.proxy.failover_direct"], false);
  assert.equal(p["network.proxy.socks"], "127.0.0.1");
  assert.equal(p["media.peerconnection.enabled"], false);
  assert.equal(p["identity.fxaccounts.enabled"], false);
  assert.equal(p["privacy.resistFingerprinting.letterboxing"], true);
  assert.equal(p["network.proxy.allow_hijacking_localhost"], true);
  for (const pref of ["geo.enabled", "browser.send_pings", "network.webtransport.enabled",
    "browser.search.suggest.enabled.private", "browser.urlbar.suggest.searches"]) {
    assert.equal(p[pref], false);
  }
});

for (const mode of ["offline", "wrongHost", "unconfined", "disconnect", "cancel", "exit", "crash", "asyncGuard", "lostBoundary", "writeFailure", "emptyPath", "lostCircuit"]) {
  test("session lifecycle / " + mode, async () => {
    const events = [];
    const abort = new AbortController();
    const supervisor = {
      async createDisposableSession() {
        return {
          async waitForCircuit() {
            events.push("bootstrap");
            if (mode === "cancel") abort.abort();
            return { connected: mode !== "offline", port: 19050,
              host: mode === "wrongHost" ? "192.0.2.1" : "127.0.0.1" };
          },
          async restrictNetworkToListener(host, port) {
            assert.equal(host, "127.0.0.1");
            assert.equal(port, 19050);
            events.push("restrict");
          },
          isConfined: () => mode === "asyncGuard" ? Promise.resolve(false) :
            mode !== "unconfined" && !(mode === "lostBoundary" && events.includes("configure")),
          isConnected: () => mode !== "disconnect" &&
            !(mode === "lostCircuit" && events.includes("configure")),
          async createPrivateProfile() {
            return {
              path: mode === "emptyPath" ? "" : "disposable",
              async writePreferences(p) {
                assert.equal(p["network.proxy.socks_port"], 19050);
                events.push("configure");
                if (mode === "writeFailure") throw Error("profile failed");
              },
              async remove() { events.push("remove"); },
            };
          },
          async stopClient() { events.push("stop"); },
          async runUntilExitOrDisconnect({ args }) {
            events.push("launch");
            assert.deepEqual(args, ["-no-remote", "-profile", "disposable", "-private-window", "about:blank"]);
            if (mode === "crash") throw new Error("process failed");
          },
          async stopAndDispose() { events.push("dispose"); },
        };
      },
    };
    const result = runIsolatedSession(supervisor, abort.signal);
    if (mode === "exit") await result;
    else await assert.rejects(result);
    assert.equal(events.at(-1), "dispose");
    if (["exit", "crash"].includes(mode)) {
      assert.deepEqual(events, ["bootstrap", "restrict", "configure", "launch", "stop", "remove", "dispose"]);
    } else {
      assert.ok(!events.includes("launch"));
    }
  });
}
