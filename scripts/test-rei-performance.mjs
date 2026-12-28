import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const read = path => readFileSync(new URL("../src/rei/" + path, import.meta.url),"utf8");
function section(text,start,end) {
  const a = text.indexOf(start), b = text.indexOf(end,a);
  assert.ok(a >= 0 && b > a);
  return text.slice(a,b);
}

test("deferred sections initialize once and register actions before use", () => {
  const setup = section(read("settings/ReiSettingsWindow.mjs"),"  #actions =","  #initActions()");
  let count=0;
  class Search {
    constructor() { count++; }
    get actions() { return { add: () => true }; }
  }
  const win = vm.runInNewContext(`new class {
    sections = {};
    ${setup}
    click() { return this.#actions.add(); }
  }`, { kDeferredSections:new Map([["search",Search]]) });
  win.ensureSection("all");
  assert.equal(count,0);
  assert.equal(win.ensureSection("search"),win.ensureSection("search"));
  assert.ok(win.click());
  assert.equal(count,1);
});

test("a burst of engine notifications schedules only one follow-up batch", async () => {
  const code=section(read("settings/sections/ReiSettingsSearch.mjs"),"  #refreshing =","  async #renderEngines()");
  let calls=0;
  const manager=vm.runInNewContext(`new class {
    ${code}
    async #renderEngines() { hit(); }
    refresh() { return this.#updateSearchEngines(); }
  }`, {window:{closed:false},hit:()=>calls++});
  await Promise.all(Array.from({length:60},()=>manager.refresh()));
  assert.equal(calls,2);
});

test("shared essentials and repeated resize targets update each space once", () => {
  const code=section(read("spaces/ReiSpaceManager.mjs"),"  onPinnedTabsResize(entries","  async onTabBrowserInserted");
  const seen=[];
  const obj=vm.runInNewContext(`new class {
    _hasInitializedTabsStrip = true;
    _workspaceCache = [{uuid:"a",containerTabId:1},{uuid:"b",containerTabId:2}];
    #spaceContainerId(space) { return space.containerTabId; }
    workspaceElement(id) { return {id}; }
    getWorkspaceFromId(id) { return this._workspaceCache.find(w=>w.uuid===id); }
    getEssentialsSection() {return {childElementCount:3,getAttribute:()=>null};}
    #updatePaddingTopOnTabs(w) { record(w.id); }
    updateShouldHideSeparator() {}
    ${code}
  }`, {document:{documentElement:{hasAttribute:()=>false}},customElements:{get:()=>null},
      record:id=>seen.push(id)});
  const tab={target:{closest:()=>null,getAttribute:()=>"a"}};
  const essentials={target:{closest:()=>({getAttribute:()=>"1"})}};
  obj.onPinnedTabsResize([tab,tab,essentials,essentials]);
  assert.deepEqual(seen,["a","b"]);
  seen.length=0;
  obj.containerSpecificEssentials=true;
  obj.onPinnedTabsResize([essentials,essentials]);
  assert.deepEqual(seen,["a"]);
});

test("only the overflowing active workspace owns a selection observer", () => {
  const src = read("spaces/ReiSpace.mjs");
  const control = section(src, "  get overflows()", "  get workspaceUuid()");
  const setup = section(src, "  get #scrollToTabButton()", "  #watchSelectedTab() {");
  let observers = 0;
  const container = new EventTarget();
  container.handleEvent = () => {};
  const Model = vm.runInNewContext(`(class {
    #tabVisibilityObserver = null;
    #scrollToTabListeners = null;
    #watchedTab = null;
    #watchedTabWasVisible = false;
    #scrollToTabShown = false;
    #scrollToTabHoverTimer = null;
    #scrollToTabButtonElement = null;
    #scrollToTabExpanded = false;
    #watchSelectedTab() {}
    #hideScrollToTab() {}
    #setScrollToTabExpanded() {}
    #onSelectedTabVisibility() {}
    #canOfferScrollToTab() {}
    ${control}
    ${setup}
  })`, {
    AbortController, gBrowser: {tabContainer:container},
    IntersectionObserver: class {
      constructor() { observers++; }
      disconnect() { observers--; }
    },
  });
  const space = new Model();
  const box = new EventTarget();
  Object.assign(space, {active:true, isConnected:true, scrollbox:box,
    querySelector: () => new EventTarget()});
  const emit = type => space.handleEvent({type,target:box});
  emit("underflow");
  assert.equal(observers,0);
  for (let i=0; i<100; i++) {
    emit("overflow");
    emit("overflow");
    assert.equal(observers,1);
    emit("underflow");
    assert.equal(observers,0);
  }
  space.active=false;
  emit("overflow");
  assert.equal(observers,0);
});

test("workspace deadlines only run for live animations and release all handles", async () => {
  const code = section(read("spaces/ReiSpaceManager.mjs"),
    "    // Retain the stuck-animation deadline", "    this.#setAnimatingBackground(false);");
  const pending = new Map();
  const Model = vm.runInNewContext(`(class {
    #currentSpaceSwitchContext = { animations: [] };
    async run(animations) {
      const kGlobalAnimationDuration = .25;
      ${code}
      return this.#currentSpaceSwitchContext.animations.length;
    }
  })`, {
    setTimeout(fn, ms) { pending.set(fn, ms); return fn; },
    clearTimeout(id) { pending.delete(id); },
    console: {error() {}},
  });
  const model = new Model();
  const skipped = model.run([]);
  assert.equal(pending.size, 0);
  assert.equal(await skipped, 0);
  for (const animation of [Promise.resolve(), Promise.reject(Error("cancelled"))]) {
    assert.equal(await model.run([animation]), 0);
    assert.equal(pending.size, 0);
  }
  const stuck = model.run([new Promise(() => {})]);
  const [[timer, timeout]] = pending;
  assert.equal(timeout, 300);
  timer();
  assert.equal(await stuck, 0);
  assert.equal(pending.size, 0);
});
