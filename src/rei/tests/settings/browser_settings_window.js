/* Any copyright is dedicated to the Public Domain.
   https://creativecommons.org/publicdomain/zero/1.0/ */

"use strict";

add_task(async function test_open_preferences_opens_zen_window_once() {
  const tabCount = gBrowser.tabs.length;
  const win = await openSettingsWindow();
  is(
    win.document.documentElement.getAttribute("windowtype"),
    ZenSettings.windowType,
    "openPreferences() opens Rei's settings window"
  );
  is(gBrowser.tabs.length, tabCount, "No settings tab was opened");
  ok(isPaneShown(win, "general"), "The window starts on the General pane");

  openPreferences();
  is(countSettingsWindows(), 1, "Opening again reuses the existing window");

  ZenSettings.open("links");
  is(countSettingsWindows(), 1, "Asking for a pane reuses the window too");
  ok(isPaneShown(win, "links"), "The requested pane is shown");

  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_open_with_initial_pane() {
  const win = await openSettingsWindow(() => ZenSettings.open("advanced"));
  ok(isPaneShown(win, "advanced"), "The window opens on the requested pane");
  ok(!isPaneShown(win, "general"), "The default pane stays hidden");
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_preference_request_opens_native_controls() {
  const tabCount = gBrowser.tabs.length;
  const win = await openSettingsWindow(() => openPreferences("panePrivacy"));
  await TestUtils.waitForCondition(() => win.document.getElementById("gpcEnabled"));
  is(gBrowser.tabs.length, tabCount, "No tab was opened");
  ok(isPaneShown(win, "privacy"), "The native controls are in the settings window");
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_navigation() {
  const win = await openSettingsWindow();
  const doc = win.document;
  const title = doc.getElementById("zen-settings-title");

  for (const category of doc.querySelectorAll(
    ".zen-settings-category[data-pane]"
  )) {
    if (category.hidden) {
      continue;
    }
    const name = category.dataset.pane;
    category.click();
    ok(isPaneShown(win, name), `Clicking shows the ${name} pane`);
    is(
      doc.querySelectorAll(".zen-settings-pane:not([hidden])").length,
      1,
      `Only the ${name} pane is shown`
    );
    is(category.getAttribute("aria-selected"), "true", `${name} is selected`);
    is(
      title.dataset.l10nId,
      category.querySelector("span").dataset.l10nId,
      `The header names the ${name} pane`
    );
  }

  win.gZenSettingsWindow.showPane("does-not-exist");
  ok(isPaneShown(win, "general"), "An unknown pane falls back to General");

  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_about_link_opens_the_about_dialog() {
  const win = await openSettingsWindow();
  const aboutOpened = BrowserTestUtils.domWindowOpenedAndLoaded(
    null,
    w =>
      w.document.documentElement.getAttribute("windowtype") == "Browser:About"
  );
  win.document
    .querySelector('#zen-settings-links [data-action="open-about"]')
    .click();
  const about = await aboutOpened;
  ok(!win.closed, "The settings window stays open");
  await BrowserTestUtils.closeWindow(about);
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_images_cannot_be_dragged() {
  setSyncState({
    status: UIState.STATUS_SIGNED_IN,
    email: "zen@example.com",
    syncEnabled: true,
  });
  const win = await openSettingsWindow();
  for (const img of win.document.querySelectorAll("#zen-settings-root img")) {
    is(
      win.getComputedStyle(img).pointerEvents,
      "none",
      `${img.id || img.getAttribute("src")} can't be grabbed`
    );
  }
  UIState.get = originalUIStateGet;
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_full_settings_in_window() {
  const win = await openSettingsWindow();
  const doc = win.document;
  const tabCount = gBrowser.tabs.length;
  for (const [pane, id] of [
    ["privacy", "gpcEnabled"],
    ["passwordsAutofill", "savePasswords"],
    ["permissionsData", "warnAddonInstall"],
    ["accessibility", "useAutoScroll"],
    ["downloads", "alwaysAsk"],
  ]) {
    const tab = doc.querySelector(`[role="tab"][data-pane="${pane}"]`);
    tab.click();
    const panel = doc.getElementById(tab.getAttribute("aria-controls"));
    await TestUtils.waitForCondition(() =>
      panel.querySelector(`.zen-settings-card .zen-settings-row moz-toggle#${id}`)
    );
    ok(isPaneShown(win, pane), pane);
    is(tab.getAttribute("aria-selected"), "true", "Native tab selected");
  }
  ok(!doc.querySelector(".zen-settings-pane :is(browser, iframe, setting-pane, moz-page-header)"),
     "No embedded preference page or page header");
  is(gBrowser.tabs.length, tabCount, "No settings tab opened");
  is(countSettingsWindows(), 1, "All categories share one window");
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_native_edit_and_return() {
  const pref = "privacy.globalprivacycontrol.enabled";
  await SpecialPowers.pushPrefEnv({ set: [[pref, true]] });
  const win = await openSettingsWindow(() => ZenSettings.open("panePrivacy"));
  const doc = win.document;
  await TestUtils.waitForCondition(() => doc.getElementById("gpcEnabled")?.pressed);
  await clickToggle(doc.getElementById("gpcEnabled"));
  await TestUtils.waitForCondition(() => !Services.prefs.getBoolPref(pref));
  doc.getElementById("dohAdvancedButton").click();
  await TestUtils.waitForCondition(() => isPaneShown(win, "paneDnsOverHttps"));
  doc.querySelector("#zen-settings-pane-paneDnsOverHttps .rei-back").click();
  ok(isPaneShown(win, "privacy"), "Back returns to the parent tab");
  ok(!doc.getElementById("gpcEnabled").pressed, "Edit survived navigation");
  await BrowserTestUtils.closeWindow(win);
  await SpecialPowers.popPrefEnv();
});
