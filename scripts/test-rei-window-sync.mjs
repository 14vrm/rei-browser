import { readFileSync } from "node:fs";
import { test } from "node:test";
import assert from "node:assert/strict";
import vm from "node:vm";

const code = readFileSync(new URL("../src/zen/sessionstore/ZenWindowSync.sys.mjs", import.meta.url), "utf8");
const section = (a,b) => code.slice(code.indexOf(a),code.indexOf(b,code.indexOf(a)));
const methods = section("  #enqueueSwap(aCallback) {","  /**") +
  section("  async #withTabSwapInFlight(", "  /**") +
  section("  async #styleSwapedBrowsers(aOurTab,", "  /**") +
  section("  async #captureBrowserToURL(", "  /**") +
  section("  async #createPseudoImageForBrowser(", "  /**") +
  section("  #maybeRemovePseudoImageForBrowser(", "  /**");

function fixture(failure) {
  const events = [];
  const view = {
    URL: {createObjectURL: () => "blob:fixture", revokeObjectURL: () => events.push("revoke")},
    OffscreenCanvas: class {
      getContext() { return {drawImage() {}}; }
      async convertToBlob() {
        if (failure === "encode") throw Error("encode");
        return {};
      }
    },
  };
  const doc = {defaultView: view, createElement: () => ({
    async decode() {
      if (failure === "decode") throw Error("decode");
      if (failure === "deselect") view.gBrowser.selectedBrowsers = [];
    },
  })};
  const browser = {
    isConnected:true, ownerDocument:doc, setAttribute() {}, removeAttribute() {}, focus() {},
    after() { events.push("insert"); },
    async drawSnapshot() {
      if (failure === "capture") throw Error("capture");
      return {width:10,height:10,close() {events.push("close");}};
    },
  };
  view.gBrowser = {selectedBrowsers:[browser]};
  const tab = {id:1, documentGlobal:view, linkedBrowser:browser};
  const sync = vm.runInNewContext(`new class {
    #swapQueue = Promise.resolve();
    #inflightSwapTabs = new Set();
    ${methods}
    start(t,cb) {
      return this.#enqueueSwap(()=>this.#withTabSwapInFlight(t,
        ()=>this.#styleSwapedBrowsers(t,t,cb)));
    }
    next() { return this.#enqueueSwap(()=>this.#inflightSwapTabs.size); }
  }`, {lazy:{setTimeout},console:{error(){},warn(){}}});
  return {events,tab,sync};
}

for (const failure of ["capture","encode","decode","deselect","none"]) {
  test("window sync releases transient preview resources / "+failure, { timeout: 1500 }, async () => {
    const {sync,tab,events} = fixture(failure);
    const swap = sync.start(tab,()=>events.push("swap"));
    const next = sync.next();
    await swap;
    assert.equal(await next,0);
    assert.equal(events.filter(e=>e==="swap").length,1);
    assert.equal(events.includes("close"),failure!=="capture");
    assert.equal(events.includes("revoke"),!["capture","encode"].includes(failure));
    assert.equal(events.includes("insert"),failure==="none");
  });
}
