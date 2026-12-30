/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

import { html } from "chrome://global/content/vendor/lit.all.mjs";
import { ZenSettingsPerformance } from "./sections/ReiSettingsPerformance.mjs";
import { ZenSettingsAdvanced } from "./sections/ReiSettingsAdvanced.mjs";
import { ZenSettingsAppearance } from "./sections/ReiSettingsAppearance.mjs";
import { ZenSettingsFilter } from "./sections/ReiSettingsFilter.mjs";
import { ZenSettingsContainers } from "./sections/ReiSettingsContainers.mjs";
import { ZenSettingsGeneral } from "./sections/ReiSettingsGeneral.mjs";
import { ZenSettingsLanguage } from "./sections/ReiSettingsLanguage.mjs";
import { ZenSettingsLinks } from "./sections/ReiSettingsLinks.mjs";
import { ZenSettingsSearch } from "./sections/ReiSettingsSearch.mjs";
import { ZenSettingsShortcuts } from "./sections/ReiSettingsShortcuts.mjs";

const lazy = {};

ChromeUtils.defineESModuleGetters(lazy, {
  AppConstants: "resource://gre/modules/AppConstants.sys.mjs",
  SubDialogManager: "resource://gre/modules/SubDialog.sys.mjs",
});

const kDefaultPane = "general";
const kDeferredSections = new Map([
  ["search", ZenSettingsSearch],
  ["language", ZenSettingsLanguage],
  ["shortcuts", ZenSettingsShortcuts],
  ["links", ZenSettingsLinks],
  ["appearance", ZenSettingsAppearance],
  ["performance", ZenSettingsPerformance],
  ["advanced", ZenSettingsAdvanced],
]);
const kProjectURL = "https://github.com/14vrm/rei-browser";
const kSubDialogStyleSheets = [
  "chrome://browser/skin/preferences/dialog.css",
  "chrome://browser/skin/preferences/preferences.css",
  "chrome://browser/skin/preferences/rei-preferences.css",
  "chrome://browser/content/rei-styles/rei-settings-subdialog.css",
];

class ZenSettingsPref {
  constructor(element) {
    this.element = element;
    this.name = element.dataset.pref;
    this.type = Services.prefs.getPrefType(this.name);
  }

  get isToggle() {
    return this.element.localName == "moz-toggle";
  }

  get value() {
    switch (this.type) {
      case Services.prefs.PREF_BOOL:
        return Services.prefs.getBoolPref(this.name);
      case Services.prefs.PREF_INT:
        return Services.prefs.getIntPref(this.name);
      case Services.prefs.PREF_STRING:
        return Services.prefs.getStringPref(this.name);
    }
    return null;
  }

  set value(value) {
    switch (this.type) {
      case Services.prefs.PREF_BOOL:
        Services.prefs.setBoolPref(
          this.name,
          value === true || value == "true"
        );
        break;
      case Services.prefs.PREF_INT:
        Services.prefs.setIntPref(this.name, parseInt(value, 10));
        break;
      case Services.prefs.PREF_STRING:
        Services.prefs.setStringPref(this.name, String(value));
        break;
    }
  }

  /** Shows the pref's current value in the control. */
  render() {
    const { element } = this;
    element.disabled =
      this.type == Services.prefs.PREF_INVALID ||
      Services.prefs.prefIsLocked(this.name);
    if (this.type == Services.prefs.PREF_INVALID) {
      return;
    }
    const value = this.value;
    if (!this.isToggle) {
      element.value = String(value);
      return;
    }
    if ("prefOn" in element.dataset) {
      element.pressed = String(value) == element.dataset.prefOn;
    } else {
      element.pressed = !!value;
    }
  }

  /** Stores what the control shows in the pref. */
  commit() {
    const { element } = this;
    if (!this.isToggle) {
      this.value = element.value;
    } else if ("prefOn" in element.dataset) {
      this.value = element.pressed
        ? element.dataset.prefOn
        : element.dataset.prefOff;
    } else {
      this.value = element.pressed;
    }
  }
}

// These controls already have dedicated Rei rows. Keep the rest of each
// group, including platform-specific controls and dependent private engines.
const kExistingGroups = new Set([
  "defaultBrowserHome", "defaultBrowserSync", "performance",
]);
const kExistingControls = new Set([
  "browserRestoreSession", "alwaysCheckDefault", "linkTargeting",
  "switchToNewTabs", "ctrlTabRecentlyUsedOrder", "tabsClosing",
  "defaultEngineNormal", "showSearchSuggestionsPrivateWindowsCheckbox",
  "offerTranslations", "checkSpelling", "downloadDictionaries",
]);

function remainingControls(items) {
  return items.flatMap(item => {
    if (kExistingControls.has(item.id)) {
      return [];
    }
    if (!item.items) {
      return [item];
    }
    const children = remainingControls(item.items);
    // Rei already binds the parent switch. The remaining suggestion options
    // still observe its value through their Setting dependencies.
    return item.id == "suggestionsInSearchFieldsCheckbox"
      ? children
      : [{ ...item, items: children }];
  });
}

function element(tag, className = "") {
  const node = document.createElementNS("http://www.w3.org/1999/xhtml", tag);
  node.className = className;
  return node;
}

class nsZenSettingsWindow {
  #prefObservers = new Map();
  #topicObservers = new Map();
  #subDialogs = null;
  #labelObserver = null;
  #observer = {
    QueryInterface: ChromeUtils.generateQI([
      "nsIObserver",
      "nsISupportsWeakReference",
    ]),
    observe: (subject, topic, data) => this.#observe(topic, data),
  };

  constructor() {
    this.#initWindowControls();
    const updates = ChromeUtils.importESModule(
      "chrome://browser/content/rei-components/windows/ReiUpdates.sys.mjs"
    );
    const action = document.getElementById("rei-update-action");
    updates.mount(window, document.getElementById("rei-update-status"), action,
      document.getElementById("rei-update-details"));
    if (!updates.native) {
      action.hidden = false;
      action.addEventListener("click", () => this.#openAboutAsChild());
      document.l10n.setAttributes(action, "rei-update-about");
    }

    this.#initNativePanes();
    this.#initNavigation();
    this.#initPrefs();
    this.#initToggleRows();
    this.#initSharedLabels();
    this.#initDependencies();

    // General owns Sync actions and Containers controls sidebar visibility.
    this.sections = {
      general: new ZenSettingsGeneral(this),
      containers: new ZenSettingsContainers(this),
    };
    this.#initActions();
    this.filter = new ZenSettingsFilter(this);
    window.addEventListener("unload", () => this.destroy(), { once: true });

    const pane = window.arguments?.[0];
    this.showPane(typeof pane == "string" ? pane : kDefaultPane);
    this.filter.focus();
  }

  destroy() {
    this.#navigation++;
    this.#labelObserver?.disconnect();
    this.#labelObserver = null;
    for (const pref of this.#prefObservers.keys()) {
      Services.prefs.removeObserver(pref, this.#observer);
    }
    this.#prefObservers.clear();
    for (const topic of this.#topicObservers.keys()) {
      Services.obs.removeObserver(this.#observer, topic);
    }
    this.#topicObservers.clear();
  }

  #observe(topic, data) {
    const callbacks =
      topic == "nsPref:changed"
        ? this.#prefObservers.get(data)
        : this.#topicObservers.get(topic);
    for (const callback of callbacks ?? []) {
      callback();
    }
  }

  /**
   * Runs a callback whenever one of the observer topics is notified.
   *
   * @param {string[]} topics
   * @param {Function} callback
   */
  watchTopics(topics, callback) {
    for (const topic of topics) {
      if (!this.#topicObservers.has(topic)) {
        this.#topicObservers.set(topic, new Set());
        Services.obs.addObserver(this.#observer, topic, true);
      }
      this.#topicObservers.get(topic).add(callback);
    }
  }

  /**
   * Runs a callback now and again whenever one of the prefs changes.
   *
   * @param {string[]} prefs
   * @param {Function} callback
   */
  watchPrefs(prefs, callback) {
    for (const pref of prefs) {
      if (!this.#prefObservers.has(pref)) {
        this.#prefObservers.set(pref, new Set());
        Services.prefs.addObserver(pref, this.#observer, true);
      }
      this.#prefObservers.get(pref).add(callback);
    }
    callback();
  }

  #initWindowControls() {
    document
      .getElementById("cmd_closeWindow")
      ?.addEventListener("command", () => window.close());
  }

  /* Navigation */

  get #categories() {
    return document.querySelectorAll(".zen-settings-category[data-pane]");
  }

  get currentPane() {
    return document.documentElement.getAttribute("data-pane");
  }

  #initNavigation() {
    const list = document.getElementById("zen-settings-categories");
    list.addEventListener("click", event => {
      const category = event.target.closest(".zen-settings-category");
      if (category) {
        this.showPane(category.dataset.pane);
      }
    });
    list.addEventListener("keydown", event => {
      const offset = { ArrowDown: 1, ArrowUp: -1 }[event.key];
      if (!offset) {
        return;
      }
      const categories = [...this.#categories].filter(c => !c.hidden);
      const index = categories.indexOf(document.activeElement);
      const next = categories[index + offset];
      if (next) {
        event.preventDefault();
        next.focus();
        this.showPane(next.dataset.pane);
      }
    });
  }

  /**
   * @param {string} [pane] The pane to show, e.g. "links". Without one, or
   *   with an unknown or hidden one, the first pane is shown.
   */
  showPane(pane, destination = "paneHome") {
    this.#navigation++;
    let subcategory;
    if (pane == "all" || pane?.startsWith("pane")) {
      const [category, ...parts] = (pane == "all" ? destination : pane).split("-");
      const resolved = window.reiResolveCategory(category, parts.join("-"));
      subcategory = resolved.subcategory;
      if (category == "paneZenMarketplace") {
        pane = "all";
      } else if (category == "paneGeneral" && !parts.length) {
        pane = "general";
      } else {
        pane = this.#routes.get(resolved.category)?.key ?? "general";
      }
    }
    const route = this.#groups.get(pane);
    const tab = route?.tab ?? pane;
    this.filter?.clear();
    let selected = null;
    for (const category of this.#categories) {
      if (category.dataset.pane == tab && !category.hidden) {
        selected = category;
      }
    }
    if (!selected && pane != "all") {
      return this.showPane(kDefaultPane);
    }
    this.ensureSection(pane);

    for (const category of this.#categories) {
      const isSelected = category == selected;
      category.setAttribute("aria-selected", isSelected);
    }
    for (const section of document.querySelectorAll(".zen-settings-pane")) {
      section.hidden = section.dataset.pane != pane;
    }
    const title = document.getElementById("zen-settings-title");
    const label = selected?.querySelector("[data-l10n-id]");
    if (pane == "all") {
      document.l10n.setAttributes(title, "zen-settings-window-link-mods");
    } else if (label && !route?.config.parent) {
      document.l10n.setAttributes(title, label.dataset.l10nId);
    } else {
      title.removeAttribute("data-l10n-id");
      title.textContent = "";
      this.#setLabel(title, route.config);
    }
    document.documentElement.setAttribute("data-pane", pane);
    document.getElementById("zen-settings-panes").scrollTop = 0;
    for (const section of Object.values(this.sections)) {
      section.onPaneShown?.(pane);
    }
    if (pane == "all") {
      return this.#showMods();
    }
    if (route) {
      return this.#showGroups(route, subcategory);
    }
  }

  /* Preference controls */

  #initPrefs() {
    for (const element of document.querySelectorAll("[data-pref]")) {
      const pref = new ZenSettingsPref(element);
      this.watchPrefs([pref.name], () => pref.render());
      element.addEventListener(pref.isToggle ? "toggle" : "command", () =>
        pref.commit()
      );
    }
  }

  #initToggleRows() {
    const root = document.getElementById("zen-settings-root");
    // Observe only label text. Search results, dialogs and native panes
    // can otherwise trigger a full rescan for every unrelated mutation.
    const update = text => {
      const label = text.firstElementChild ?? text;
      const toggle = text.closest(".zen-settings-toggle-row")?.querySelector("moz-toggle");
      if (toggle) {
        toggle.ariaLabel = label.textContent.trim();
      }
    };
    this.#labelObserver = new MutationObserver(records => {
      const labels = new Set();
      for (const { target } of records) {
        const element = target.nodeType == Node.TEXT_NODE ? target.parentElement : target;
        const text = element?.closest(".zen-settings-row-text");
        if (text?.isConnected) {
          labels.add(text);
        }
      }
      labels.forEach(update);
    });
    for (const text of root.querySelectorAll(".zen-settings-toggle-row .zen-settings-row-text")) {
      this.#labelObserver.observe(text, { childList: true, characterData: true, subtree: true });
      update(text);
    }

    root.addEventListener("click", event => {
      const text = event.target.closest(
        ".zen-settings-toggle-row > .zen-settings-row-text"
      );
      text?.parentElement.querySelector("moz-toggle").click();
    });
  }

  #initDependencies() {
    for (const row of document.querySelectorAll("[data-depends-on]")) {
      this.watchPrefs([row.dataset.dependsOn], () => {
        const enabled = Services.prefs.getBoolPref(
          row.dataset.dependsOn,
          false
        );
        row.inert = !enabled;
      });
    }
  }

  async #initSharedLabels() {
    const elements = [...document.querySelectorAll("[data-label-from]")];
    const messages = await document.l10n.formatMessages(
      elements.map(element => ({ id: element.dataset.labelFrom }))
    );
    for (const [index, element] of elements.entries()) {
      element.textContent =
        messages[index]?.attributes?.find(attr => attr.name == "label")
          ?.value ?? "";
    }
  }

  /* Helpers shared with the sections */

  createIconButton(icon, l10nId) {
    const button = document.createElement("button");
    button.className = "zen-settings-icon-button";
    document.l10n.setAttributes(button, l10nId);
    const image = document.createElement("img");
    image.src = `chrome://browser/skin/rei-icons/${icon}.svg`;
    image.alt = "";
    button.append(image);
    return button;
  }

  get dialogManager() {
    this.#subDialogs ??= new lazy.SubDialogManager({
      dialogStack: document.getElementById("zen-settings-dialog-stack"),
      dialogTemplate: document.getElementById("zen-settings-dialog-template"),
      dialogOptions: { styleSheets: kSubDialogStyleSheets },
    });
    return this.#subDialogs;
  }

  openDialog(url, ...args) {
    this.dialogManager.open(url, { features: "resizable=no" }, ...args);
  }

  confirm(title, body, confirmLabel, cancelLabel) {
    const prompts = Services.prompt;
    const flags =
      prompts.BUTTON_POS_0 * prompts.BUTTON_TITLE_IS_STRING +
      prompts.BUTTON_POS_1 * prompts.BUTTON_TITLE_IS_STRING +
      prompts.BUTTON_POS_0_DEFAULT;
    return (
      prompts.confirmEx(
        window,
        title,
        body,
        flags,
        confirmLabel,
        cancelLabel,
        null,
        null,
        {}
      ) == 0
    );
  }

  #openAboutAsChild() {
    for (const about of Services.wm.getEnumerator("Browser:About")) {
      if (about.closed) {
        continue;
      }
      if (about.opener == window) {
        about.focus();
        return;
      }
      about.close();
    }
    const features =
      lazy.AppConstants.platform == "macosx"
        ? "chrome,centerscreen,resizable=no,minimizable=no"
        : "chrome,centerscreen,dependent";
    window.openDialog(
      "chrome://browser/content/rei-components/windows/rei-about.xhtml",
      "",
      features
    );
  }

  /* Actions */

  #groups = new Map();
  #routes = new Map();
  #navigation = 0;

  #initNativePanes() {
    window.Preferences.forceEnableInstantApply();
    Object.defineProperty(window, "gSubDialog", {
      configurable: true,
      get: () => this.dialogManager,
    });
    window.gotoPref = target => this.showPane("all", target || "paneHome");
    const configs = { ...window.reiPaneConfigs };
    configs.customHomepage = {
      parent: "home",
      groupIds: ["customHomepage"],
      l10nId: "home-custom-homepage-subpage",
      module: "chrome://browser/content/preferences/config/home-startup.mjs",
    };
    if (lazy.AppConstants.platform == "win" &&
        Services.prefs.getBoolPref("browser.shell.customIcon.enabled", false) &&
        !Services.sysinfo.getProperty("hasWinPackageId")) {
      configs.browserIcon = {
        parent: "appearance",
        l10nId: "appearance-browser-icon-subpage-title",
        groupIds: ["browserIconBasic", "browserIconBonus"],
        module: "chrome://browser/content/preferences/config/browser-icon.mjs",
      };
    }
    const manager = window.SettingPaneManager;
    // Register module dependencies and visibility rules only. Rei owns the
    // tab panels, so Gecko must not create or navigate preference pages.
    for (const [id, config] of Object.entries(configs)) {
      manager.registerPane(id, { ...config, groupIds: [] });
    }
    const aliases = { languages: "language", tabsBrowsing: "tabs" };
    const main = document.getElementById("mainPrefPane");
    for (const [id, config] of Object.entries(configs)) {
      if (!config.groupIds.length || !manager.isVisible(id)) {
        continue;
      }
      const name = "pane" + id[0].toUpperCase() + id.slice(1);
      const key = aliases[id] || (config.parent ? name : id);
      const root = manager.getWithParents(id)[0].id;
      const tab = aliases[root] || root;
      let panel = document.getElementById("zen-settings-pane-" + key);
      if (!panel) {
        panel = element("section", "zen-settings-pane");
        panel.dataset.pane = key;
        panel.id = "zen-settings-pane-" + key;
        panel.setAttribute("role", "tabpanel");
        panel.hidden = true;
        main.append(panel);
      }
      const route = { id, config, panel, tab, name, key };
      this.#routes.set(id, route);
      this.#groups.set(key, route);
      if (config.parent) {
        panel.dataset.subpanel = "true";
        const back = element("button", "zen-settings-button rei-back");
        back.addEventListener("click", () => window.gotoPref(config.parent));
        panel.append(back);
        this.#setLabel(back, configs[config.parent], "← ");
      } else if (!document.querySelector('.zen-settings-category[data-pane="' + key + '"]')) {
        const button = element("button", "zen-settings-category");
        button.id = "category-" + id;
        button.setAttribute("role", "tab");
        button.setAttribute("aria-controls", panel.id);
        button.dataset.pane = key;
        const icon = element("img");
        icon.src = config.iconSrc || "chrome://browser/skin/rei-icons/settings.svg";
        icon.alt = "";
        const label = element("span");
        button.append(icon, label);
        document.getElementById("zen-settings-categories").append(button);
        this.#setLabel(label, config);
        if (id == "experimental") {
          // Labs determines availability asynchronously from opt-in recipes.
          button.hidden = true;
        }
      }
    }
    this.loadGroups("experimental");
  }

  async #setLabel(node, config, prefix = "") {
    const [msg] = await document.l10n.formatMessages([{ id: config.l10nId }]);
    if (window.closed || (node.id == "zen-settings-title" &&
        (this.filter?.isActive || this.#groups.get(this.currentPane)?.config !== config))) {
      return;
    }
    node.textContent = prefix + (msg?.value ||
      msg?.attributes?.find(attr => ["heading", "label"].includes(attr.name))?.value ||
      msg?.attributes?.[0]?.value || config.l10nId);
  }

  loadGroups(key) {
    const route = this.#groups.get(key);
    if (!route) {
      return null;
    }
    route.ready ??= this.#buildGroups(route);
    return route.ready;
  }

  async #buildGroups({ id, config, panel }) {
    const groups = [];
    if (id == "experimental") {
      const labs = element("section", "zen-settings-group");
      labs.id = "rei-labs";
      panel.append(labs);
    }
    for (const groupId of config.groupIds) {
      if (kExistingGroups.has(groupId) ||
          (id == "tabsBrowsing" && groupId == "startupHome")) {
        continue;
      }
      const group = element("setting-group", "zen-settings-group");
      group.setAttribute("groupid", groupId);
      group.containerTemplate = content => html`<div class="zen-settings-card">${content}</div>`;
      group.itemTemplate = item => {
        const toggle = !item.control || ["moz-checkbox", "moz-toggle"].includes(item.control);
        const control = toggle ? {
          ...item,
          control: "moz-toggle",
          controlAttrs: { ...item.controlAttrs, inputlayout: "inline-end" },
        } : item;
        return html`<setting-control
          class="zen-settings-row"
          .setting=${group.getSetting(item.id)}
          .config=${control}
          .getSetting=${group.getSetting}
        ></setting-control>`;
      };
      panel.append(group);
      groups.push(group);
    }
    window.SettingPaneManager.importPane(id);
    if (window.closed) {
      return;
    }
    Services.obs.notifyObservers(window, id + "-pane-loaded");
    for (const group of groups) {
      window.initSettingGroup(group.groupId);
      if (group.config) {
        group.config = { ...group.config, items: remainingControls(group.config.items) };
      }
    }
    await Promise.all(groups.map(group => group.updateComplete));
    await document.l10n.translateFragment(panel);
  }

  async #showGroups(route, subcategory) {
    const current = this.#navigation;
    await this.loadGroups(route.key);
    if (current != this.#navigation || this.filter.isActive) {
      return;
    }
    window.gLastCategory.category = route.name;
    document.dispatchEvent(new CustomEvent("paneshown", {
      bubbles: true, detail: { category: route.name, subcategory },
    }));
    route.panel.querySelector(".rei-back")?.focus({ preventScroll: true });
    if (subcategory) {
      route.panel.querySelector('[data-subcategory~="' + CSS.escape(subcategory) + '"]')
        ?.scrollIntoView({ block: "center" });
    }
  }

  async #showMods() {
    const mods = document.getElementById("rei-mods");
    mods.hidden = false;
    const template = mods.querySelector("template");
    if (template) {
      template.replaceWith(template.content);
      for (const item of mods.querySelectorAll("[data-category]")) {
        item.hidden = false;
      }
      await window.gZenMarketplaceManager.init();
    }
  }


  #actions = Object.create(null);

  // Opening a panel and including it in search use the same one-time setup.
  ensureSection(pane) {
    const Section = kDeferredSections.get(pane);
    if (Section && !this.sections[pane]) {
      const section = new Section(this);
      this.sections[pane] = section;
      Object.assign(this.#actions, section.actions);
    }
    return this.sections[pane];
  }

  #initActions() {
    const preferencesPanes = {
      "open-mods": "paneZenMarketplace",
      "open-sync-settings": "paneSync",
      "open-etp": "paneEtp",
      "open-doh": "paneDnsOverHttps",
    };
    const actions = this.#actions;
    Object.assign(actions, {
      "open-about": () => this.#openAboutAsChild(),
      "open-project": () => window.openTrustedLinkIn(kProjectURL, "tab"),
    });
    for (const [action, pane] of Object.entries(preferencesPanes)) {
      actions[action] = () => {
        document.getElementById("zen-settings-sync-dialog")?.close();
        this.showPane("all", pane);
      };
    }
    for (const section of Object.values(this.sections)) {
      Object.assign(actions, section.actions);
    }
    document.addEventListener("click", event => {
      const target = event.target.closest("[data-action]");
      actions[target?.dataset.action]?.();
    });
  }
}

window.gZenSettingsWindow = new nsZenSettingsWindow();
