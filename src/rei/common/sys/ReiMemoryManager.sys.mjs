/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

import { setTimeout, clearTimeout } from "resource://gre/modules/Timer.sys.mjs";
import { PrivateBrowsingUtils } from "resource://gre/modules/PrivateBrowsingUtils.sys.mjs";
import {
  DEFAULTS, LEVELS, MINUTE, MODES, PREFIX, excepted, grace, importance,
  normalizeHost, pressure, protectedTab, timeout,
} from "resource:///modules/ReiMemoryPolicy.sys.mjs";

const lazy = {};
ChromeUtils.defineESModuleGetters(lazy, {
  webrtcUI: "resource:///modules/webrtcUI.sys.mjs",
  TabUnloader: "moz-src:///browser/components/tabbrowser/TabUnloader.sys.mjs",
});
const prefs = Services.prefs;
const events = ["TabOpen", "TabSelect", "TabClose", "SSTabRestoring",
  "SSTabRestored", "TabMove", "TabBrowserDiscarded", "rei-workspace-changed"];
const base = PREFIX + "memorySaver.";
const workspace = PREFIX + "workspaceHibernation.";

function frames(context) {
  const result = [];
  const stack = [context];
  while (stack.length) {
    const current = stack.pop();
    const global = current?.currentWindowGlobal;
    if (!global || global.hasBeforeUnload || global.hasActivePeerConnections() ||
        global.hasActiveCloseWatcher || result.length >= 64) {
      return null;
    }
    result.push(global);
    stack.push(...current.children);
  }
  return result;
}

function tabs(win) {
  return win.gZenWorkspaces?.allStoredTabs ?? win.gBrowser?.tabs ?? [];
}

function hostOf(tab) {
  const uri = tab?.linkedBrowser?.currentURI;
  return uri && ["https", "http"].includes(uri.scheme) ? uri.asciiHost : "";
}

// One process-wide scheduler. Neither timers nor the preference observer
// capture a window. Per-document state belongs to its window actor.
class MemoryManager {
  now = () => Date.now();
  windows = new WeakMap();
  activity = new WeakMap();
  uploads = new WeakMap();
  count = 0;
  generation = 0;
  level = 0;
  last = 0;
  signalUntil = 0;
  nextAllowed = 0;
  timer = null;
  busy = false;

  get enabled() {
    return prefs.getBoolPref(base + "enabled", true);
  }

  workspaceRules() {
    try {
      const rules = JSON.parse(prefs.getStringPref(workspace + "overrides", "{}"));
      if (rules && typeof rules === "object" && !Array.isArray(rules)) {
        return new Map(Object.entries(rules).filter(([, n]) =>
          Number.isInteger(n) && (n === 0 || (n >= 5 && n <= 10080))));
      }
    } catch {}
    return new Map();
  }

  setWorkspaceRule(id, minutes) {
    const key = workspace + "overrides";
    if (!id || prefs.prefIsLocked(key) || (minutes !== null &&
        (!Number.isInteger(minutes) || (minutes !== 0 && (minutes < 5 || minutes > 10080))))) {
      return false;
    }
    const rules = this.workspaceRules();
    if (minutes === null) {
      rules.delete(id);
    } else {
      rules.set(id, minutes);
    }
    prefs.setStringPref(key, JSON.stringify(Object.fromEntries(rules)));
    return true;
  }

  workspaceStats(win) {
    const spaces = win.gZenWorkspaces;
    const states = new Map();
    if (!this.windows.has(win.document) || win.closed || !spaces) {
      return states;
    }
    for (const { uuid, name } of spaces.getWorkspaces()) {
      // The settings window may outlive a workspace unlock. Do not export
      // names, membership counts or action targets across a lock boundary.
      if (spaces.isSpaceLocked(uuid)) continue;
      states.set(uuid, { uuid, name, loaded: 0, pending: 0, restoring: false });
    }
    for (const tab of tabs(win)) {
      if (tab.closing || tab.hasAttribute("zen-empty-tab")) continue;
      const state = states.get(tab.getAttribute("zen-workspace-id"));
      if (!state) continue;
      if (tab.hasAttribute("pending")) state.pending++;
      else state.loaded++;
      state.restoring ||= !!this.activity.get(tab)?.restoring;
    }
    const local = this.windows.get(win.document);
    for (const state of states.values()) {
      state.phase = state.restoring || local.restoring === state.uuid ? "restoring" :
        state.uuid === spaces.activeWorkspace ? "active" :
        local.discarding === state.uuid ? "hibernating" :
        state.pending && !state.loaded ? "hibernated" : "inactive";
    }
    return states;
  }

  async restoreWorkspace(win, id, all = false) {
    const s = win.gZenWorkspaces;
    const state = this.windows.get(win.document);
    if (!state || !id || !s?.getWorkspaceFromId(id) || s.isSpaceLocked(id) ||
        state.restoring || win.closed) return 0;
    state.restoring = id;
    this.generation++;
    let count = 0;
    try {
      if (id !== s.activeWorkspace) await s.changeWorkspaceWithID(id);
      const generation = this.generation;
      const valid = () => !win.closed && this.windows.get(win.document) === state &&
        generation === this.generation && s.activeWorkspace === id &&
        !s.isChangingWorkspace && !s.isSpaceLocked(id) && !!s.getWorkspaceFromId(id);
      if (!valid()) return 0;
      const owned = tab => tab?.isConnected && tab.ownerDocument === win.document &&
        !tab.closing && !tab.reiSyncSwap && tab.getAttribute("zen-workspace-id") === id &&
        !tab.hasAttribute("zen-empty-tab");
      const selected = s.lastSelectedWorkspaceTabs[id];
      const members = Array.from(tabs(win)).filter(owned);
      const first = owned(win.gBrowser.selectedTab) ? win.gBrowser.selectedTab :
        owned(selected) ? selected : members.find(t => !t.hidden && !t.pinned);
      if (first && first !== win.gBrowser.selectedTab) win.gBrowser.selectedTab = first;
      if (!all) return first ? 1 : 0;
      for (const tab of members) {
        if (!valid()) break;
        if (!owned(tab) || !tab.hasAttribute("pending") || tab === first) continue;
        win.gBrowser.insertBrowser(tab);
        if (!valid() || !owned(tab)) break;
        // The same non-bubbling native restore hook used by ReiViewSplitter.
        win.gBrowser.tabContainer.dispatchEvent(new win.CustomEvent("TabSplitViewActivate",
          { detail: { tabs: [tab] } }));
        if (++count % 3 === 0) await new Promise(resolve => setTimeout(resolve, 60));
      }
      return count;
    } finally {
      state.restoring = null;
      this.schedule();
    }
  }

  get policy() {
    const mode = prefs.getStringPref(base + "mode", "balanced");
    return {
      mode: MODES.includes(mode) ? mode : "balanced",
      inactivityTimeout: prefs.getIntPref(base + "inactivityTimeout", 30),
      protectPinned: prefs.getBoolPref(base + "protectPinned", true),
      protectEssentials: prefs.getBoolPref(base + "protectEssentials", true),
      protectMedia: prefs.getBoolPref(base + "protectMedia", true),
      hibernate: prefs.getBoolPref(workspace + "enabled", true),
      workspaceTimeout: prefs.getIntPref(workspace + "timeout", 20),
      sites: this.sites,
      rules: this.workspaceRules(),
    };
  }

  get sites() {
    return prefs.getStringPref(base + "exceptions", "").split("\n").filter(Boolean);
  }

  site(input, remove = false) {
    const host = normalizeHost(input.trim());
    if (!host || prefs.prefIsLocked(base + "exceptions")) {
      return false;
    }
    const sites = new Set(this.sites);
    if (remove) {
      sites.delete(host);
    } else {
      sites.add(host);
    }
    prefs.setStringPref(base + "exceptions", [...sites].sort().join("\n"));
    return true;
  }

  reset() {
    for (const key of Object.keys(DEFAULTS)) {
      if (!prefs.prefIsLocked(PREFIX + key)) {
        prefs.clearUserPref(PREFIX + key);
      }
    }
  }

  constructor() {
    const branch = prefs.getDefaultBranch(PREFIX);
    for (const [key, value] of Object.entries(DEFAULTS)) {
      if (typeof value === "boolean") {
        branch.setBoolPref(key, value);
      } else if (typeof value === "number") {
        branch.setIntPref(key, value);
      } else {
        branch.setStringPref(key, value);
      }
    }
  }

  attach(win) {
    if (this.windows.has(win.document) || PrivateBrowsingUtils.isWindowPrivate(win)) {
      return;
    }
    this.windows.set(win.document, { changed: this.now(), spaces: new Map() });
    if (!this.count++) {
      prefs.addObserver(PREFIX, this);
      Services.obs.addObserver(this, "memory-pressure");
      Services.obs.addObserver(this, "http-on-modify-request");
      Services.obs.addObserver(this, "http-on-stop-request");
    }
    for (const name of events) {
      win.addEventListener(name, this, true);
    }
    win.addEventListener("unload", () => this.detach(win), { once: true });
    this.indicators(win);
    this.installMenu(win);
    this.schedule();
  }

  detach(win) {
    if (!this.windows.delete(win.document)) {
      return;
    }
    for (const name of events) {
      win.removeEventListener(name, this, true);
    }
    if (!--this.count) {
      clearTimeout(this.timer);
      this.timer = null;
      this.generation++;
      prefs.removeObserver(PREFIX, this);
      for (const name of ["memory-pressure", "http-on-modify-request", "http-on-stop-request"]) {
        Services.obs.removeObserver(this, name);
      }
      this.level = this.last = this.signalUntil = this.nextAllowed = 0;
    }
  }

  *browsers() {
    for (const win of Services.wm.getEnumerator("navigator:browser")) {
      if (this.windows.has(win.document) && !win.closed && win.gBrowser) {
        yield win;
      }
    }
  }

  indicators(win) {
    win.document.documentElement.toggleAttribute("rei-unloaded-indicators",
      prefs.getBoolPref(base + "showIndicators", true));
  }

  observe(subject, topic, data) {
    if (topic === "nsPref:changed") {
      this.generation++;
      for (const win of this.browsers()) {
        this.indicators(win);
      }
      this.schedule(5000);
    } else if (topic === "memory-pressure") {
      if (data === "low-memory" || data === "low-memory-ongoing") {
        this.signalUntil = this.now() + MINUTE;
        this.schedule(1500);
      }
    } else {
      // Track pending request bodies without retaining their data or the tab.
      try {
        const channel = subject.QueryInterface(Ci.nsIHttpChannel);
        if (channel.requestMethod === "GET" || channel.requestMethod === "HEAD") {
          return;
        }
        const bc = channel.loadInfo.browsingContext?.top;
        if (!bc || bc.usePrivateBrowsing) {
          return;
        }
        if (topic === "http-on-stop-request") {
          this.uploads.get(bc)?.delete(channel.channelId);
        } else if (channel.QueryInterface(Ci.nsIUploadChannel).uploadStream) {
          if (!this.uploads.has(bc)) {
            this.uploads.set(bc, new Set());
          }
          this.uploads.get(bc).add(channel.channelId);
        }
      } catch {
        // Non-HTTP and detached channels can disappear during shutdown.
      }
    }
  }

  handleEvent(event) {
    const win = event.currentTarget;
    const tab = event.target;
    const now = this.now();
    if (this.busy && ["TabOpen", "TabMove", "TabClose"].includes(event.type)) {
      this.generation++;
      this.schedule();
    }
    if (event.type === "rei-workspace-changed") {
      const state = this.windows.get(win.document);
      // Prune deleted spaces without walking every tab on every switch.
      const ids = new Set(win.gZenWorkspaces.getWorkspaces().map(w => w.uuid));
      state.spaces.set(event.detail, now);
      for (const id of state.spaces.keys()) {
        if (!ids.has(id)) {
          state.spaces.delete(id);
        }
      }
      this.generation++;
    } else if (event.type === "TabClose") {
      this.activity.delete(tab);
    } else {
      const item = this.activity.get(tab) || { visits: 0, restores: 0 };
      item.time = now;
      item.revision = (item.revision || 0) + 1;
      if (event.type === "SSTabRestoring" || event.type === "SSTabRestored") {
        tab.removeAttribute("rei-unloaded");
      }
      if (event.type === "TabSelect") {
        item.visits = Math.min(10, item.visits + 1);
      } else if (event.type === "SSTabRestoring") {
        item.restoring = true;
      } else if (event.type === "SSTabRestored") {
        item.restoring = false;
        item.until = now + grace(++item.restores);
      }
      this.activity.set(tab, item);
    }
    if (!this.timer) {
      this.schedule();
    }
  }

  schedule(delay = 2 * MINUTE) {
    clearTimeout(this.timer);
    this.timer = null;
    if (!this.enabled || !this.count) {
      return;
    }
    this.timer = setTimeout(() => {
      this.timer = null;
      if (this.busy) {
        this.schedule();
        return;
      }
      this.run().catch(error => {
        console.error(error);
        this.schedule();
      });
    }, Math.max(delay, this.nextAllowed - this.now()));
  }

  sample() {
    const signal = this.signalUntil > this.now() ? 3 : 0;
    try {
      const memory = Cc["@mozilla.org/ml-utils;1"].getService(Ci.nsIMLUtils);
      const total = memory.totalPhysicalMemory;
      const available = memory.availablePhysicalMemory;
      // Some platforms report zero when no physical reading is available.
      this.level = pressure({ total, available: available || undefined, signal }, this.level);
    } catch {
      this.level = signal;
    }
    return this.level;
  }

  candidate(tab, policy, options, now) {
    const win = tab.ownerDocument.defaultView;
    const browser = tab.linkedBrowser;
    const state = this.windows.get(win.document);
    if (!state || !browser?.isConnected || !tab.isConnected || win.closed ||
        !browser.isRemoteBrowser || win.gZenWorkspaces?.isChangingWorkspace ||
        (options.win && options.win.document !== win.document) || options.except === tab) {
      return null;
    }
    const space = tab.getAttribute("zen-workspace-id");
    const away = !!space && space !== win.gZenWorkspaces?.activeWorkspace;
    if (options.space && (options.others ? space === options.space || !space : space !== options.space)) {
      return null;
    }
    const act = this.activity.get(tab);
    if (act?.until > now || (!options.manual && act?.retry > now) ||
        tab.reiSyncSwap) {
      return null;
    }
    const last = Math.max(act?.time || 0, tab.lastAccessed || 0, state.changed);
    const age = now - last;
    const inactive = now - (state.spaces.get(space) || state.changed);
    const custom = policy.rules.get(space);
    if (custom === 0 || (space && state.restoring === space)) return null;
    const limit = timeout(custom && away ?
      { ...policy, workspaceTimeout: custom } : policy, this.level, away);
    if (!options.immediate && (age < limit ||
        (away && policy.hibernate && inactive < limit))) {
      return null;
    }
    if (!options.manual && away && !policy.hibernate) {
      return null;
    }
    const bc = browser.browsingContext;
    const host = hostOf(tab);
    // Preserve explicit workspace unloading of self-contained data pages.
    const manualData = options.manual && options.space && browser.currentURI?.scheme === "data";
    if (!bc || (!host && !manualData) || protectedTab({
      selected: tab.selected || win.gBrowser.selectedTab === tab || tab.multiselected,
      visible: browser.docShellIsActive || browser.zenModeActive,
      split: tab.group?.hasAttribute("split-view-group") || tab.hasAttribute("split-view-group"),
      glance: tab.glanceTab || tab.hasAttribute("zen-glance-tab"),
      private: bc.usePrivateBrowsing,
      pending: tab.hasAttribute("pending"),
      busy: tab.hasAttribute("busy") || browser.webProgress?.isLoadingDocument,
      closed: tab.closing,
      unsafe: browser.userTypedValue != null || tab.hasAttribute("zen-empty-tab"),
      sharing: tab.hasAttribute("sharing") || lazy.webrtcUI.browserHasStreams(browser),
      pip: tab.pictureinpicture || tab.hasAttribute("pictureinpicture"),
      dialog: tab.hasAttribute("attention") || tab.hasAttribute("pendingpaint") ||
        win.PopupNotifications?.getNotificationsForBrowser?.(browser)?.length ||
        browser.tabDialogBox?._tabDialogManager._dialogs.length,
      undiscardable: tab.undiscardable || tab.hasAttribute("undiscardable"),
      playing: tab.soundPlaying || bc.mediaController?.isPlaying,
      upload: this.uploads.get(bc)?.size,
      restoring: act?.restoring || tab.hasAttribute("restoring"),
      kept: tab.hasAttribute("rei-keep-active"),
      exception: excepted(host, policy.sites),
      pinned: tab.pinned,
      essential: tab.hasAttribute("zen-essential"),
    }, policy)) {
      return null;
    }
    return { tab, browser, bc, space, away, age, owner: win.document, id: tab.id, revision: act?.revision, pinned: tab.pinned,
      visits: act?.visits || 0, restores: act?.restores || 0, bytes: 0 };
  }

  async discard(item, policy, options, generation) {
    const { tab, browser, bc } = item;
    const valid = () => {
      if (generation !== this.generation || (!options.manual && !this.enabled) ||
          tab.ownerDocument !== item.owner || tab.id !== item.id ||
          tab.linkedBrowser !== browser || browser.browsingContext !== bc) {
        return false;
      }
      const fresh = this.candidate(tab, policy, options, this.now());
      return fresh && fresh.revision === item.revision && fresh.space === item.space && fresh.away === item.away;
    };
    if (!valid()) {
      return false;
    }
    const before = frames(bc);
    if (!before) {
      return false;
    }
    await tab.ownerDocument.defaultView.gBrowser.prepareDiscardBrowser(tab);
    if (!valid()) {
      return false;
    }
    let timer;
    try {
      const safe = await Promise.race([
        Promise.all(before.map(frame => frame.getActor("ReiTabSafety")
          .sendQuery("CanUnload", { protectMedia: policy.protectMedia }))),
        new Promise(resolve => { timer = setTimeout(() => resolve(null), 1500); }),
      ]);
      const after = frames(bc);
      if (!safe?.every(result => result === true) || !after ||
          after.length !== before.length || after.some((frame, i) => frame !== before[i]) ||
          !valid()) {
        return false;
      }
      // The native non-forcing path still performs its own permitUnload and
      // dialog checks. Do not use explicitUnloadTabs for automatic work.
      if (tab.ownerDocument.defaultView.gBrowser.discardBrowser(tab)) {
        tab.setAttribute("rei-unloaded", "true");
        tab.updateLastUnloadedByTabUnloader?.();
        return true;
      }
      return false;
    } finally {
      clearTimeout(timer);
    }
  }

  async run(options = {}) {
    if (this.busy || (!options.manual && !this.enabled)) {
      return 0;
    }
    const now = this.now();
    if (options.native) {
      this.signalUntil = now + MINUTE;
    }
    if (!options.manual && now < this.nextAllowed) {
      this.schedule(this.nextAllowed - now);
      return 0;
    }
    this.busy = true;
    const generation = this.generation;
    let unloaded = 0;
    let delay = null;
    try {
      const level = this.sample();
      const policy = this.policy;
      const candidates = [];
      const peers = new Map();
      const blocked = new Set();
      for (const win of this.browsers()) {
        for (const tab of tabs(win)) {
          if (tab.hasAttribute("pending") || tab.closing) {
            continue;
          }
          if (!tab.selected && !tab.hasAttribute("zen-empty-tab")) {
            delay = [2 * MINUTE, MINUTE, 30000, 15000, 10000][level];
          }
          let candidate;
          try {
            candidate = this.candidate(tab, policy, options, now);
          } catch {
            // Treat a closing tab or unavailable browser service as protected.
          }
          if (tab.id) {
            if (!candidate || peers.has(tab.id)) {
              blocked.add(tab.id);
            }
            peers.set(tab.id, tab);
          }
          if (candidate) {
            candidates.push(candidate);
          }
        }
      }
      if (!candidates.length) {
        return 0;
      }
      // Only request Gecko's process map after finding an expired deadline.
      const unloader = lazy.TabUnloader;
      const sorted = await unloader.getSortedTabs(options.native ? options.minimum : 0);
      const info = new Map(sorted.filter(row => unloader.isDiscardable(row))
        .map(row => [row.tab, row]));
      const ranked = candidates.filter(item => info.has(item.tab) && !blocked.has(item.tab.id));
      for (const item of ranked) {
        const row = info.get(item.tab);
        item.bytes = Number.isFinite(row.memory) ? row.memory : 0;
        item.exclusive = row.processes && [...row.processes.values()]
          .some(proc => proc.entryToProcessMap.tabSet.size === 1);
        item.score = importance(item);
      }
      ranked.sort((a, b) => b.score - a.score);
      const limit = options.native ? 1 : options.manual ? ranked.length :
        [1, 2, 3, 4, 4][level];
      let attempted = 0;
      for (const item of ranked) {
        if (generation !== this.generation || unloaded >= limit ||
            (!options.manual && attempted >= 8)) {
          break;
        }
        attempted++;
        let success = false;
        const state = this.windows.get(item.owner);
        if (!state) continue;
        state.discarding = item.space;
        try {
          if (await this.discard(item, policy, options, generation)) {
            success = true;
            unloaded++;
            if (!options.manual && this.sample() < level) {
              break;
            }
          }
        } catch {
          // A closed context or rejected query is never permission to unload.
        } finally {
          state.discarding = null;
        }
        if (!success && !options.manual && item.tab.isConnected) {
          // Rotate past blocked frames instead of querying the same eight
          // media tabs on every scan and starving lower-ranked candidates.
          const activity = this.activity.get(item.tab) || { visits: 0, restores: 0 };
          activity.retry = this.now() + 5 * MINUTE;
          this.activity.set(item.tab, activity);
        }
        if (options.manual && attempted % 3 === 0) {
          await new Promise(resolve => setTimeout(resolve, 60));
        }
      }
      if (unloaded && !options.manual) {
        this.last = this.now();
        delay = [30000, 20000, 10000, 5000, 3000][this.level];
        this.nextAllowed = this.last + delay;
      }
      return unloaded;
    } finally {
      this.busy = false;
      if (delay !== null && generation === this.generation) {
        this.schedule(delay);
      }
    }
  }

  async overview() {
    let open = 0;
    let pending = 0;
    let hibernated = 0;
    for (const win of this.browsers()) {
      const groups = new Map();
      for (const tab of tabs(win)) {
        if (tab.closing || tab.hasAttribute("zen-empty-tab")) {
          continue;
        }
        const unloaded = tab.hasAttribute("pending");
        open++;
        pending += Number(unloaded);
        const id = tab.getAttribute("zen-workspace-id");
        if (id && id !== win.gZenWorkspaces?.activeWorkspace && !tab.pinned) {
          groups.set(id, unloaded && groups.get(id) !== false);
        }
      }
      hibernated += [...groups.values()].filter(Boolean).length;
    }
    let memory = null;
    try {
      const parent = await ChromeUtils.requestProcInfo();
      memory = parent.memory + parent.children.reduce((sum, child) => sum + child.memory, 0);
    } catch {
      // Diagnostics are optional on platforms without process reporting.
    }
    return { open, loaded: open - pending, pending, hibernated,
      level: LEVELS[this.sample()], last: this.last, memory };
  }

  installMenu(win) {
    const doc = win.document;
    const anchor = doc.getElementById("context_unloadTab");
    if (!anchor || doc.getElementById("rei-unload-others")) {
      return;
    }
    const current = () => win.TabContextMenu.contextTab;
    const action = (id, fn) => {
      const el = doc.createXULElement("menuitem");
      el.id = id;
      doc.l10n.setAttributes(el, id);
      el.addEventListener("command", () => fn(current()));
      anchor.before(el);
      return el;
    };
    action("rei-unload-others", tab =>
      this.run({ manual: true, immediate: true, win, except: tab }).catch(console.error));
    action("rei-unload-inactive", () => this.run({ manual: true, win }).catch(console.error));
    const keep = action("rei-keep-active", tab => {
      const value = !tab.hasAttribute("rei-keep-active");
      for (const w of this.browsers()) {
        for (const t of tabs(w)) {
          if (t === tab || (tab.id && t.id === tab.id)) {
            t.toggleAttribute("rei-keep-active", value);
          }
        }
      }
      this.generation++;
      this.schedule();
    });
    keep.setAttribute("type", "checkbox");
    keep.setAttribute("autocheck", "false");
    const site = action("rei-keep-site", tab => this.site(hostOf(tab)));
    // TabContextMenu initializes contextTab during popupshowing on the
    // containing popup set. Read it after that handler, including on reopen.
    win.addEventListener("popupshowing", event => {
      if (event.target !== anchor.parentNode) {
        return;
      }
      const tab = current();
      if (tab?.hasAttribute("rei-keep-active")) {
        keep.setAttribute("checked", "true");
      } else {
        keep.removeAttribute("checked");
      }
      const host = hostOf(tab);
      site.disabled = !host || excepted(host, this.sites) || prefs.prefIsLocked(base + "exceptions");
    });
  }
}

export const ReiMemoryManager = new MemoryManager();
