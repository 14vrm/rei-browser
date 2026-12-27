// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at http://mozilla.org/MPL/2.0/.

// prettier-ignore
// eslint-disable-next-line no-lone-blocks
{
  ChromeUtils.defineESModuleGetters(this, {
    gZenSpaceRoutingManager:
      "resource:///modules/rei/spacerouting/ReiSpaceRoutingManager.sys.mjs",
  });

  Services.scriptloader.loadSubScript("chrome://browser/content/rei-components/ReiSpaceBookmarksStorage.js", this);

  let scripts = [
    "chrome://browser/content/ReiStartup.mjs",
    "resource:///modules/rei/ReiSpaceManager.mjs",
    "chrome://browser/content/rei-components/ReiCompactMode.mjs",
    "chrome://browser/content/ReiUIManager.mjs",
    "resource:///modules/rei/ReiVerticalTabsManager.mjs",
    "chrome://browser/content/rei-components/ReiMods.mjs",
    "chrome://browser/content/rei-components/ReiSessionStore.mjs",
    "chrome://browser/content/rei-components/ReiGlanceManager.mjs",
    "chrome://browser/content/rei-components/ReiPinnedTabManager.mjs",
    "resource:///modules/rei/ReiTabRenamer.mjs",
    "chrome://browser/content/rei-components/ReiViewSplitter.mjs",
    "chrome://browser/content/rei-components/ReiFolders.mjs",
    "chrome://browser/content/rei-components/ReiEmojiPicker.mjs",
    "chrome://browser/content/rei-components/ReiDownloadAnimation.mjs",
    "resource:///modules/rei/share/ReiShareManager.mjs",
  ];


  let extraOptions = window.arguments?.[1];
  if (
    extraOptions instanceof Ci.nsIPropertyBag2 &&
    extraOptions.hasKey("zen-little-window")
  ) {
    let root = document.documentElement;
    root.setAttribute("zen-little-window", "true");
    if (extraOptions.hasKey("zen-little-window-urlbar-only")) {
      root.setAttribute("zen-little-window-urlbar-only", "true");
    } else {
      root.setAttribute("macanimationtype", "alert");
    }
    root.setAttribute("persist", "none");
    if (
      Services.prefs.getBoolPref("zen.little-window.float-over-fullscreen", false) &&
      // eslint-disable-next-line mozilla/valid-services
      Services.zen.isActiveSpaceFullScreen()
    ) {
      root.setAttribute("macfloatsoverfullscreen", "true");
    }
    scripts.push(
      "resource:///modules/rei/littlewindow/ReiLittleWindowChrome.mjs"
    );
  }

  for (let script of scripts) {
    ChromeUtils.importESModule(script, { global: "current" });
  }

  let customZenElements = [
    ["zen-folder", "chrome://browser/content/rei-components/ReiFolder.mjs"],
    ["zen-workspace-creation", "resource:///modules/rei/ReiSpaceCreation.mjs"],
    ["zen-workspace", "resource:///modules/rei/ReiSpace.mjs"],
    ["zen-workspace-icons", "resource:///modules/rei/ReiSpaceIcons.mjs"],
    ["zen-zap-bar", "chrome://browser/content/rei-components/ReiZapBar.mjs"]
  ];

  document.addEventListener(
    "DOMContentLoaded",
    () => {
      // Only sync-import widgets once the document has loaded. If a widget is
      // used before DOMContentLoaded it will be imported and upgraded when
      // registering the customElements.setElementCreationCallback().
      for (let [tag, script] of customZenElements) {
        customElements.setElementCreationCallback(
          tag,
          function customElementCreationCallback() {
            ChromeUtils.importESModule(script, { global: "current" });
          }
        );
      }
    },
    { once: true }
  );

  Services.scriptloader.loadSubScript("chrome://browser/content/rei-components/ReiDragAndDrop.js", this);
}
