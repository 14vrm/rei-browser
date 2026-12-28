/* MPL-2.0 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

// Minimal Gecko doubles exercise the actual parent dispatch code. The browser
// remains responsible for supplying a real WindowGlobalParent and principal.
const calls = [];
globalThis.JSWindowActorParent = class {};
globalThis.ChromeUtils = {
  defineESModuleGetters(lazy) {
    lazy.ZenLittleWindow = { open: data => calls.push(data) };
  },
};
globalThis.Ci = { nsIScriptSecurityManager: { DISALLOW_INHERIT_PRINCIPAL: 4 } };
const principal = { isContentPrincipal: true };
globalThis.Services = {
  io: {
    newURI(value) {
      const uri = new URL(value);
      return { spec: uri.href, schemeIs: scheme => uri.protocol === scheme + ":" };
    },
  },
  scriptSecurityManager: {
    checkLoadURIWithPrincipal(source, uri, flags) {
      if (source !== principal || flags !== 4 || uri.spec === "https://denied.invalid/") {
        throw new Error("Denied");
      }
    },
  },
};
const { ZenContentHandlerParent } = await import("../src/rei/common/actors/ReiContentHandlerParent.sys.mjs");
const window = {
  gBrowser: { getTabForBrowser: () => ({ userContextId: 7 }) },
  gZenGlanceManager: { openGlance: data => calls.push(data) },
  gZenViewSplitter: { splitLink: data => calls.push(data) },
};
for (const action of ["OpenSplit", "OpenGlance", "OpenLittleWindow"]) {
  test(action + " authenticates the sender and checks the destination", () => {
    const actor = new ZenContentHandlerParent();
    actor.manager = { documentPrincipal: principal };
    actor.browsingContext = {
      topChromeWindow: window, top: { embedderElement: {} }, currentWindowGlobal: actor.manager,
    };
    const send = data => actor.receiveMessage({ name: "ZenContentHandler:" + action, data });
    const url = "https://example.org/path?q=1#item";
    for (const supplied of [null, undefined, { isSystemPrincipal: true }, { isContentPrincipal: true }]) {
      send({ url, triggeringPrincipal: supplied, userContextId: 100, skipRoute: true });
      const result = calls.pop();
      assert.equal(result.url, url);
      assert.equal(result.triggeringPrincipal, principal);
      assert.equal(result.skipRoute, undefined);
      if (action === "OpenLittleWindow") assert.equal(result.userContextId, 7);
    }
    send(null);
    for (const value of [null, 4, "", "bad url", "about:blank", "file:///test",
      "chrome://browser/content/", "resource://gre/", "javascript:void(0)",
      "data:text/plain,fixture", "https://denied.invalid/"]) {
      send({ url: value });
    }
    actor.manager.documentPrincipal = null;
    send({ url });
    actor.manager.documentPrincipal = { isSystemPrincipal: true };
    send({ url });
    actor.manager.documentPrincipal = principal;
    actor.browsingContext.currentWindowGlobal = {};
    send({ url });
    actor.manager = null;
    send({ url });
    assert.equal(calls.length, 0);
  });
}

test("Windows builds exclude the maintenance service and publisher bypass", async () => {
  const read = file => readFile(new URL("../" + file, import.meta.url), "utf8");
  assert.match(await read("configs/windows/mozconfig"), /^ac_add_options --disable-maintenance-service$/m);
  const manifest = await read("src/external-patches/manifest.json");
  assert.doesNotMatch(manifest, /override_cert_checks_temp/);
  await assert.rejects(read("src/external-patches/firefox/override_cert_checks_temp.patch"),
    { code: "ENOENT" });
});
