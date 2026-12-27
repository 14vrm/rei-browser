import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const root = process.argv[2] ?? "engine/browser/components";
const session = readFileSync(root + "/sessionstore/SessionStore.sys.mjs", "utf8");
const unload = readFileSync(root + "/tabbrowser/TabUnloader.sys.mjs", "utf8");
function method(source, signature) {
  const start = source.indexOf("  " + signature);
  assert.ok(start >= 0, signature);
  return source.slice(start, source.indexOf("\n  }", start) + 4);
}

test("closed tab counts match the sorted state without changing restore indices", () => {
  const model = vm.runInNewContext(`new class {
    ${method(session, "#countClosedTabs(")}
    ${method(session, "#getStateForClosedTabsAndClosedGroupTabs(")}
    count(w) { return this.#countClosedTabs(w); }
    list(w) { return this.#getStateForClosedTabsAndClosedGroupTabs(w); }
  }`);
  for (const n of [0,1,5,50]) {
    const state = {
      _closedTabs: Array.from({length:n}, (_,i) => ({closedAt:100-i})),
      closedGroups: Array.from({length:n}, (_,i) => ({
        closedAt:99-i, tabs:Array.from({length:i%7}, () => ({})),
      })),
    };
    const original = structuredClone(state);
    const count = model.count(state);
    assert.deepEqual(state,original);
    assert.equal(count,model.list(state).length);
  }
  assert.equal(model.count({}),0);
});

test("memory pressure ranking only enriches processes with tab references", async () => {
  const api = vm.runInNewContext(`({${method(unload,"async calculateMemoryUsage(")}})`, {
    ChromeUtils:{requestProcInfo:async () => ({children:[
      {pid:2,memory:700},{pid:8,memory:920},{pid:42,memory:12},
    ]})},
  });
  const map = new Map([[2,{count:3}],[8,{count:1}]]);
  await api.calculateMemoryUsage(map);
  assert.deepEqual([...map],[[2,{count:3,memory:700}],[8,{count:1,memory:920}]]);
});
