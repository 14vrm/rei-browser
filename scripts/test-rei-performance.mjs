import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const read = path => readFileSync(new URL("../src/zen/" + path, import.meta.url),"utf8");
function section(text,start,end) {
  const a = text.indexOf(start), b = text.indexOf(end,a);
  assert.ok(a >= 0 && b > a);
  return text.slice(a,b);
}

test("deferred sections initialize once and register actions before use", () => {
  const setup = section(read("settings/ZenSettingsWindow.mjs"),"  #actions =","  #initActions()");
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
  const code=section(read("settings/sections/ZenSettingsSearch.mjs"),"  #refreshing =","  async #renderEngines()");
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
  const code=section(read("spaces/ZenSpaceManager.mjs"),"  onPinnedTabsResize(entries","  async onTabBrowserInserted");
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
