/* Any copyright is dedicated to the Public Domain.
   https://creativecommons.org/publicdomain/zero/1.0/ */

"use strict";

const kAboutURL =
  "chrome://browser/content/zen-components/windows/zen-about.xhtml";

function countAboutWindows() {
  let count = 0;
  for (const win of Services.wm.getEnumerator("Browser:About")) {
    if (!win.closed) {
      count++;
    }
  }
  return count;
}

async function closeAboutWindows() {
  for (const win of Services.wm.getEnumerator("Browser:About")) {
    if (!win.closed) {
      await BrowserTestUtils.closeWindow(win);
    }
  }
}

async function openZenAboutDialog() {
  // A task that failed midway may have left its window behind, and
  // openAboutDialog() would focus that one instead of opening a new one.
  await closeAboutWindows();
  const opened = BrowserTestUtils.domWindowOpenedAndLoaded(
    null,
    win => win.location.href == kAboutURL
  );
  openAboutDialog();
  const win = await opened;
  await win.document.l10n.ready;
  return win;
}

registerCleanupFunction(closeAboutWindows);

add_task(async function test_about_window_opens_once() {
  const win = await openZenAboutDialog();
  const root = win.document.documentElement;
  is(
    root.getAttribute("windowtype"),
    "Browser:About",
    "Zen owns the about window"
  );

  const version = win.document.getElementById("zen-about-version-text");
  ok(
    version.textContent.includes(AppConstants.MOZ_APP_VERSION_DISPLAY),
    `Version label "${version.textContent}" names the display version`
  );
  const firefoxVersion = win.document.getElementById(
    "zen-about-firefox-version"
  );
  ok(
    firefoxVersion.textContent.includes(AppConstants.ZEN_FIREFOX_VERSION),
    `Firefox label "${firefoxVersion.textContent}" names the engine version`
  );

  openAboutDialog();
  is(countAboutWindows(), 1, "Opening again reuses the existing window");

  await BrowserTestUtils.closeWindow(win);
  is(countAboutWindows(), 0, "The about window is gone after closing");
});

add_task(async function test_about_links() {
  const win = await openZenAboutDialog();
  const doc = win.document;

  is(
    doc.getElementById("rei-about-author").textContent,
    "Made by 14vrm",
    "About credits Rei's creator"
  );
  is(
    doc.querySelectorAll("#zen-about-footer > p").length,
    1,
    "The footer displays a single author credit"
  );
  is(
    doc.getElementById("rei-about-project").href,
    "https://github.com/14vrm/rei-browser",
    "Project link opens the Rei repository"
  );
  is(
    doc.querySelector('[data-l10n-id="zen-about-privacy"]').href,
    "https://github.com/14vrm/rei-browser/blob/main/docs/b5-privacy-hardening.md",
    "Privacy information describes Rei"
  );
  is(
    doc.getElementById("zen-about-issues").href,
    "https://github.com/14vrm/rei-browser/issues",
    "Issues link points at the tracker"
  );
  const releaseNotes = doc.getElementById("zen-about-release-notes");
  ok(
    !releaseNotes || releaseNotes.href.startsWith("resource:///chrome/browser/content/browser/rei/"),
    `Release notes link is either dropped or bundled: ${releaseNotes?.href}`
  );

  const tabOpened = BrowserTestUtils.waitForNewTab(
    gBrowser,
    "about:license",
    true
  );
  EventUtils.synthesizeMouseAtCenter(
    doc.querySelector('#zen-about-legal a[href="about:license"]'),
    {},
    win
  );
  const tab = await tabOpened;
  is(
    win.location.href,
    kAboutURL,
    "Clicking a link opens it in the browser instead of navigating the dialog"
  );

  BrowserTestUtils.removeTab(tab);
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_about_manual_updates() {
  const win = await openZenAboutDialog();
  const doc = win.document;
  if (!doc.getElementById("zen-about-update").hidden &&
      Services.policies.isAllowed("appUpdate")) {
    is(doc.getElementById("zen-about-update").dataset.state, "never-checked",
      "Opening About does not contact GitHub");
    is(doc.getElementById("zen-about-update-button").dataset.l10nId,
      "zen-about-update-check", "Release checks are user initiated");
  }
  await BrowserTestUtils.closeWindow(win);
});

add_task(async function test_about_escape_closes() {
  const win = await openZenAboutDialog();
  const closed = BrowserTestUtils.windowClosed(win);
  EventUtils.synthesizeKey("KEY_Escape", {}, win);
  await closed;
  is(countAboutWindows(), 0, "Escape closes the about window");
});
