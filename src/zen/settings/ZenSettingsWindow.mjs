/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

import { ZenSettingsAdvanced } from "./sections/ZenSettingsAdvanced.mjs";
import { ZenSettingsAppearance } from "./sections/ZenSettingsAppearance.mjs";
import { ZenSettingsFilter } from "./sections/ZenSettingsFilter.mjs";
import { ZenSettingsContainers } from "./sections/ZenSettingsContainers.mjs";
import { ZenSettingsGeneral } from "./sections/ZenSettingsGeneral.mjs";
import { ZenSettingsLanguage } from "./sections/ZenSettingsLanguage.mjs";
import { ZenSettingsLinks } from "./sections/ZenSettingsLinks.mjs";
import { ZenSettingsSearch } from "./sections/ZenSettingsSearch.mjs";
import { ZenSettingsShortcuts } from "./sections/ZenSettingsShortcuts.mjs";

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
  ["advanced", ZenSettingsAdvanced],
]);
const kDonateURL = "https://www.zen-browser.app/donate";
const kSubDialogStyleSheets = [
  "chrome://browser/skin/preferences/dialog.css",
  "chrome://browser/skin/preferences/preferences.css",
  "chrome://browser/skin/preferences/zen-preferences.css",
  "chrome://browser/content/zen-styles/zen-settings-subdialog.css",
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
  showPane(pane, destination = "paneHome", query = "") {
    this.#navigation++;
    if (pane?.startsWith("pane")) {
      destination = pane;
      pane = "all";
    }
    this.filter?.clear();
    let selected = null;
    for (const category of this.#categories) {
      if (category.dataset.pane == pane && !category.hidden) {
        selected = category;
      }
    }
    selected ??= this.#categories[0];
    pane = selected.dataset.pane;
    this.ensureSection(pane);

    for (const category of this.#categories) {
      const isSelected = category == selected;
      category.setAttribute("aria-selected", isSelected);
    }
    for (const section of document.querySelectorAll(".zen-settings-pane")) {
      section.hidden = section.dataset.pane != pane;
    }
    document.l10n.setAttributes(
      document.getElementById("zen-settings-title"),
      selected.querySelector("[data-l10n-id]").dataset.l10nId
    );
    document.documentElement.setAttribute("data-pane", pane);
    document.getElementById("zen-settings-panes").scrollTop = 0;
    for (const section of Object.values(this.sections)) {
      section.onPaneShown?.(pane);
    }
    if (pane == "all") {
      return this.#showPreferences(destination, query);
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
    image.src = `chrome://browser/skin/zen-icons/${icon}.svg`;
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
      "chrome://browser/content/zen-components/windows/zen-about.xhtml",
      "",
      features
    );
  }

  /* Actions */

  #registered = false;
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
    const index = document.getElementById("rei-settings-index");
    window.SettingPaneManager.registerPanes(configs);
    const labels = [];
    for (const pane of document.querySelectorAll("#mainPrefPane setting-pane")) {
      if (pane.isSubPane || !window.SettingPaneManager.isVisible(pane.paneId)) {
        continue;
      }
      const button = document.createElementNS("http://www.w3.org/1999/xhtml", "button");
      labels.push({ button, id: pane.config.l10nId, fallback: pane.paneId });
      button.dataset.destination = pane.paneId;
      button.addEventListener("click", () => this.showPane("all", pane.name));
      index.append(button);
    }
    document.l10n.formatMessages(labels.map(({ id }) => ({ id }))).then(messages => {
      if (window.closed) {
        return;
      }
      labels.forEach(({ button, fallback }, i) => {
        const message = messages[i];
        button.textContent = message?.value ||
          message?.attributes?.find(attr => attr.name == "heading" || attr.name == "label")?.value ||
          message?.attributes?.[0]?.value || fallback;
      });
    });
    this.#registered = true;
  }

  async #showPreferences(destination, query) {
    if (!this.#registered) {
      this.#initNativePanes();
    }
    const current = this.#navigation;
    const mods = document.getElementById("rei-mods");
    mods.hidden = destination != "paneZenMarketplace";
    document.getElementById("rei-settings-index").hidden = !mods.hidden;
    const panes = [...document.querySelectorAll("#mainPrefPane setting-pane")];
    for (const pane of panes) {
      pane.hidden = true;
    }
    if (!mods.hidden) {
      const template = mods.querySelector("template");
      if (template) {
        template.replaceWith(template.content);
        for (const item of mods.querySelectorAll("[data-category]")) {
          item.hidden = false;
        }
        await window.gZenMarketplaceManager.init();
      }
      return;
    }
    const [category, ...parts] = destination.split("-");
    const resolved = window.reiResolveCategory(category, parts.join("-"));
    const available = panes.filter(p => window.SettingPaneManager.isVisible(p.paneId));
    const target = available.find(p => p.paneId == resolved.category) ??
      panes.find(p => p.paneId == "home");
    const parent = window.SettingPaneManager.getWithParents(target.paneId)[0].id;
    for (const button of document.querySelectorAll("#rei-settings-index button")) {
      button.setAttribute("aria-current", String(!query && button.dataset.destination == parent));
    }
    const words = query.toLocaleLowerCase().split(/\s+/);
    for (const pane of available) {
      if (query ? pane.isSubPane : pane !== target) {
        continue;
      }
      if (!pane.initialized) {
        pane.init();
      }
      pane.hidden = false;
      await pane.updateComplete;
      if (current != this.#navigation || this.currentPane != "all") {
        return;
      }
      window.gLastCategory.category = pane.name;
      document.dispatchEvent(new CustomEvent("paneshown", {
        bubbles: true, detail: { category: pane.name, subcategory: resolved.subcategory },
      }));
      if (query) {
        await document.l10n.translateFragment(pane);
        if (current != this.#navigation) {
          return;
        }
        const labels = [...pane.querySelectorAll("[label], [aria-label], [data-l10n-id]")];
        const text = [pane.textContent, ...labels.flatMap(el => [
          el.getAttribute("label"), el.getAttribute("aria-label"), el.dataset.l10nId,
        ])].join(" ").toLocaleLowerCase();
        if (!words.every(word => text.includes(word))) {
          pane.hidden = true;
        }
      }
    }
    if (query) {
      document.getElementById("zen-settings-filter-empty").hidden = available.some(p => !p.hidden);
    }
    if (resolved.subcategory) {
      target.querySelector('[data-subcategory="' + CSS.escape(resolved.subcategory) + '"]')
        ?.scrollIntoView({ block: "center" });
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
      "open-privacy-settings": "panePrivacy",
      "open-search-settings": "paneSearch",
      "open-passwords-settings": "panePasswordsAutofill",
      "open-permissions-settings": "panePermissionsData",
      "open-accessibility-settings": "paneAccessibility",
    };
    const actions = this.#actions;
    Object.assign(actions, {
      "open-about": () => this.#openAboutAsChild(),
      "open-donate": () => window.openTrustedLinkIn(kDonateURL, "tab"),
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
