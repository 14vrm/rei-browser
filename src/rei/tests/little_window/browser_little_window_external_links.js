/* Any copyright is dedicated to the Public Domain.
   https://creativecommons.org/publicdomain/zero/1.0/ */

"use strict";

const { gZenSpaceRoutingManager } = ChromeUtils.importESModule(
  "resource:///modules/rei/spacerouting/ReiSpaceRoutingManager.sys.mjs"
);

const LITTLE_WINDOW_ROUTE = "little-window";
const MOST_RECENT_SPACE_ROUTE = "most-recent-space";

add_task(async function test_regular_workspace_for_legacy_external_links() {
  const manager = gZenSpaceRoutingManager;
  const original = manager.getDefaultExternalRoute();
  registerCleanupFunction(() => manager.setDefaultExternalRoute(original));
  manager.setDefaultExternalRoute(LITTLE_WINDOW_ROUTE);
  is(manager.getDefaultExternalRoute(), MOST_RECENT_SPACE_ROUTE,
    "An old mini-window preference falls back to the current workspace");
  const entry = {
    uri: Services.io.newURI(TEST_URL),
    principal: Services.scriptSecurityManager.createNullPrincipal({}),
  };
  const opened = BrowserTestUtils.waitForNewTab(gBrowser, TEST_URL);
  await manager.openExternalUrisAfterStartup([entry]);
  BrowserTestUtils.removeTab(await opened);
});

add_task(async function test_external_link_from_the_command_line() {
  const handler = Cc["@mozilla.org/browser/final-clh;1"].getService(
    Ci.nsICommandLineHandler
  );
  const opened = BrowserTestUtils.waitForNewTab(gBrowser, TEST_URL);
  handler.handle(
    Cu.createCommandLine(
      ["-url", TEST_URL],
      null,
      Ci.nsICommandLine.STATE_REMOTE_EXPLICIT
    )
  );
  BrowserTestUtils.removeTab(await opened);
});
