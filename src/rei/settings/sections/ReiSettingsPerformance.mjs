/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

// Settings has its own module loader. Share the browser process scheduler.
const { ReiMemoryManager: manager } = ChromeUtils.importESModule(
  "resource:///modules/ReiMemoryManager.sys.mjs"
);
import { PREFIX, MiB } from "resource:///modules/ReiMemoryPolicy.sys.mjs";

const kRecommendedPerformancePref =
  "browser.preferences.defaultPerformanceSettings.enabled";
const kHardwareAccelerationPref = "layers.acceleration.disabled";

export class ZenSettingsPerformance {
  constructor(settings) {
    this.settings = settings;
    this.#initPerformance();
    const el = id => document.getElementById("rei-" + id);
    const mode = el("mode");
    const key = PREFIX + "memorySaver.";
    const space = PREFIX + "workspaceHibernation.";
    const timers = [["timeout", key + "inactivityTimeout"], ["workspace", space + "timeout"]];
    const prefs = Services.prefs;
    settings.watchPrefs([key + "mode", key + "enabled", space + "enabled",
      ...timers.map(([, name]) => name)], () => {
      const policy = manager.policy;
      mode.value = policy.mode;
      mode.disabled = !manager.enabled || prefs.prefIsLocked(key + "mode");
      el("timeout-row").hidden = policy.mode !== "custom";
      el("workspace-row").hidden = !policy.hibernate;
      for (const [id, name] of timers) {
        el(id).value = prefs.getIntPref(name, 30);
        el(id).disabled = !manager.enabled || prefs.prefIsLocked(name);
      }
      document.l10n.setAttributes(el("mode-note"),
        "rei-perf-" + (manager.enabled ? policy.mode : "off") + "-note");
    });
    mode.addEventListener("change", () => prefs.setStringPref(key + "mode", mode.value));
    for (const [id, name] of timers) {
      const input = el(id);
      input.addEventListener("change", () => {
        if (input.value && input.checkValidity() && !prefs.prefIsLocked(name)) {
          prefs.setIntPref(name, input.valueAsNumber);
        } else {
          input.value = prefs.getIntPref(name, 30);
        }
      });
    }
    const choice = el("space-choice");
    const rule = el("space-policy");
    const minutes = el("space-minutes");
    const updateRule = value => {
      const win = Services.wm.getMostRecentWindow("navigator:browser");
      if (win && manager.workspaceStats(win).has(choice.value)) {
        manager.setWorkspaceRule(choice.value, value);
      }
    };
    window.addEventListener("focus", () => {
      if (this.visible) this.refreshSpaces();
    });
    choice.addEventListener("change", () => this.refreshSpaces());
    rule.addEventListener("change", () => {
      updateRule(rule.value === "keep" ? 0 :
        rule.value === "custom" ? manager.policy.workspaceTimeout : null);
      this.refreshSpaces();
    });
    minutes.addEventListener("change", () => {
      if (minutes.value && minutes.checkValidity()) {
        updateRule(minutes.valueAsNumber);
      }
      this.refreshSpaces();
    });
    settings.watchPrefs([space + "overrides"], () => {
      if (this.visible) this.refreshSpaces();
    });
    const add = () => {
      const ok = manager.site(el("host").value);
      el("site-error").hidden = ok;
      if (ok) {
        el("host").value = "";
      }
    };
    el("host").addEventListener("keydown", event => {
      if (event.key === "Enter") {
        add();
      }
    });
    el("add").addEventListener("click", add);
    settings.watchPrefs([key + "exceptions"], () => {
      const locked = prefs.prefIsLocked(key + "exceptions");
      el("add").disabled = el("host").disabled = locked;
      el("sites").querySelectorAll("[data-site]").forEach(node => node.remove());
      for (const host of manager.sites) {
        const row = document.createElementNS("http://www.w3.org/1999/xhtml", "div");
        row.className = "zen-settings-row";
        row.dataset.site = host;
        const text = document.createElementNS(row.namespaceURI, "span");
        text.textContent = host;
        text.className = "zen-settings-row-text";
        const button = document.createElementNS(row.namespaceURI, "button");
        button.className = "zen-settings-button";
        document.l10n.setAttributes(button, "rei-perf-remove", { host });
        button.disabled = locked;
        button.addEventListener("click", () => manager.site(host, true));
        row.append(text, button);
        el("sites").append(row);
      }
    });
    el("reset").addEventListener("click", async () => {
      if (window.confirm(await document.l10n.formatValue("rei-perf-confirm"))) {
        manager.reset();
      }
    });
    el("refresh").addEventListener("click", () => this.refresh());
    el("free").addEventListener("click", async () => {
      el("free").disabled = true;
      try {
        if (manager.busy) {
          throw new Error("busy");
        }
        const count = await manager.run({ manual: true, immediate: true });
        Services.obs.notifyObservers(null, "memory-pressure", "heap-minimize");
        document.l10n.setAttributes(el("feedback"), "rei-perf-result", { count });
      } catch {
        document.l10n.setAttributes(el("feedback"), "rei-perf-failed");
      } finally {
        el("feedback").hidden = false;
        el("free").disabled = false;
        this.refresh();
      }
    });
    document.addEventListener("visibilitychange", () => this.refresh());
  }

  onPaneShown(pane) {
    this.visible = pane === "performance";
    this.refresh();
  }

  refreshSpaces() {
    const el = id => document.getElementById("rei-space-" + id);
    const choice = el("choice");
    const rule = el("policy");
    const minutes = el("minutes");
    const win = Services.wm.getMostRecentWindow("navigator:browser");
    const spaces = win ? manager.workspaceStats(win) : new Map();
    const active = win?.gZenWorkspaces?.activeWorkspace;
    const id = spaces.has(choice.value) ? choice.value :
      spaces.has(active) ? active : spaces.keys().next().value;
    choice.replaceChildren();
    for (const space of spaces.values()) {
      const option = document.createElementNS("http://www.w3.org/1999/xhtml", "option");
      option.value = space.uuid;
      option.textContent = space.name;
      choice.append(option);
    }
    choice.value = id || "";
    const info = spaces.get(id);
    choice.disabled = !info;
    const value = manager.workspaceRules().get(id);
    rule.value = value === 0 ? "keep" : value ? "custom" : "default";
    minutes.value = value || manager.policy.workspaceTimeout;
    el("custom").hidden = !info || !value;
    minutes.disabled = rule.disabled = !info ||
      Services.prefs.prefIsLocked(PREFIX + "workspaceHibernation.overrides");
    const summary = el("summary");
    summary.hidden = !info;
    if (info) {
      document.l10n.setAttributes(summary, "rei-perf-space-" + info.phase,
        { loaded: info.loaded, pending: info.pending });
    }
  }

  async refresh() {
    if (!this.visible || document.hidden || this.updating) {
      return;
    }
    this.updating = true;
    try {
      this.refreshSpaces();
      const { memory, level, last, open, loaded, pending, hibernated } = await manager.overview();
      const pressure = await document.l10n.formatValue("rei-pressure-" + level);
      if (!this.visible || window.closed) {
        return;
      }
      const label = (id, key, args) => document.l10n.setAttributes(
        document.getElementById("rei-" + id), "rei-perf-" + key, args);
      label("summary", memory ? "summary" : "unknown",
        { memory: Math.round(memory / MiB), pressure });
      label("counts", "counts", { open, loaded, pending, hibernated });
      label("last", last ? "last" : "none",
        { time: last ? new Date(last).toLocaleTimeString() : "" });
    } finally {
      this.updating = false;
    }
  }

  #initPerformance() {
    const row = document.getElementById("zen-settings-hardware-acceleration");
    let wasRecommended = null;
    this.settings.watchPrefs(
      [kRecommendedPerformancePref, kHardwareAccelerationPref],
      () => {
        const isRecommended = Services.prefs.getBoolPref(
          kRecommendedPerformancePref,
          true
        );
        if (
          isRecommended &&
          wasRecommended === false &&
          !Services.prefs.prefIsLocked(kHardwareAccelerationPref)
        ) {
          Services.prefs.clearUserPref(kHardwareAccelerationPref);
        }
        wasRecommended = isRecommended;
        row.hidden =
          isRecommended &&
          !Services.prefs.prefHasUserValue(kHardwareAccelerationPref);
      }
    );
  }
}
