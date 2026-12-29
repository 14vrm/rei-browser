/* MPL-2.0 */
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";
import { test } from "node:test";
import { runInNewContext } from "node:vm";

const source = await readFile(
  new URL("../src/rei/little-window/ReiLittleWindow.sys.mjs", import.meta.url),
  "utf8"
);

function fixture() {
  const activations = [];
  const little = {
    document: { documentElement: { hasAttribute: name => name === "zen-little-window" } },
    close() { this.closed = true; },
    closed: false,
  };
  const tab = { documentGlobal: little, isConnected: true, hasAttribute: () => false };
  little.gBrowser = { tabs: [tab], selectedTab: tab };
  const spaces = {
    activeWorkspace: "from",
    lastSelectedWorkspaceTabs: { to: { name: "previous" } },
    getWorkspaceFromId: uuid => ({ uuid }),
    isSpaceLocked: () => false,
    async changeWorkspaceWithID(id) {
      this.activeWorkspace = id;
      activations.push(this.lastSelectedWorkspaceTabs[id].name);
    },
  };
  const target = {
    gZenWorkspaces: spaces,
    focus() {},
    gBrowser: {
      adoptTab(t, { selectTab, spaceId }) {
        little.gBrowser.tabs.splice(little.gBrowser.tabs.indexOf(t), 1);
        if (selectTab) activations.push("incoming");
        return { name: "incoming", isConnected: true, getAttribute: () => spaceId };
      },
    },
  };
  const flusher = { flushWindow: async () => {} };
  const service = runInNewContext(
    source.replace(/^import .*AppConstants.*$/m, "").replace("export const ZenLittleWindow", "const ZenLittleWindow") +
      "\nZenLittleWindow;",
    { ChromeUtils: { defineESModuleGetters(lazy) {
      lazy.ZenWindowSync = { firstSyncedWindow: target };
      lazy.TabStateFlusher = flusher;
    } } }
  );
  return { service, target, little, spaces, flusher, activations };
}

for (const destination of ["from", "to"]) {
  test("Open in Space selects only the incoming tab in " + destination, async () => {
    const { service, target, little, activations, spaces } = fixture();
    assert.equal(await service.openInSpace(little, destination), target);
    assert.equal(spaces.activeWorkspace, destination);
    assert.deepEqual(activations, ["incoming"]);
    assert.equal(little.closed, true);
  });
}

for (const [reason, interrupt] of Object.entries({
  locked: ({ spaces }) => { spaces.isSpaceLocked = () => true; },
  deleted: ({ spaces }) => { spaces.getWorkspaceFromId = () => null; },
  switched: ({ spaces }) => { spaces.activeWorkspace = "elsewhere"; },
  added: ({ little }) => { little.gBrowser.tabs.push({ ...little.gBrowser.selectedTab }); },
  failed: ({ target }) => { target.gBrowser.adoptTab = () => null; },
})) {
  test("Open in Space leaves the source intact when " + reason, async () => {
    const state = fixture();
    const { flusher, service, little, activations } = state;
    flusher.flushWindow = async () => interrupt(state);
    assert.equal(await service.openInSpace(little, "to"), null);
    assert.deepEqual(activations, []);
    assert.equal(little.closed, false);
    assert.ok(little.gBrowser.tabs.includes(little.gBrowser.selectedTab));
  });
}
