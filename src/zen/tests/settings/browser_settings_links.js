/* Any copyright is dedicated to the Public Domain.
   https://creativecommons.org/publicdomain/zero/1.0/ */

"use strict";

add_task(async function test_links_pane() {
  const win = await openSettingsWindow(() => ZenSettings.open("links"));
  const doc = win.document;
  ok(!doc.getElementById("zen-settings-little-external-links"), "No external mini-window toggle");
  const shortcutLabel = doc.getElementById(
    "zen-settings-little-shortcut-label"
  );
  if (AppConstants.platform == "linux") {
    ok(!shortcutLabel, "There is no system wide shortcut to offer on Linux");
  } else {
    is(
      shortcutLabel.dataset.l10nId,
      "zen-settings-window-little-global-shortcut-key",
      "The global shortcut row names the shortcut"
    );
  }
  await BrowserTestUtils.closeWindow(win);
});
