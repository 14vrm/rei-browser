// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at http://mozilla.org/MPL/2.0/.
// Utility to register JSWindowActors

import { ActorManagerParent } from "resource://gre/modules/ActorManagerParent.sys.mjs";

/**
 * Fission-compatible JSProcess implementations.
 * Each actor options object takes the form of a ProcessActorOptions dictionary.
 * Detailed documentation of these options is in dom/docs/ipc/jsactors.rst,
 * available at https://firefox-source-docs.mozilla.org/dom/ipc/jsactors.html
 */
let JSPROCESSACTORS = {};

/**
 * Fission-compatible JSWindowActor implementations.
 * Detailed documentation of these options is in dom/docs/ipc/jsactors.rst,
 * available at https://firefox-source-docs.mozilla.org/dom/ipc/jsactors.html
 */
let JSWINDOWACTORS = {
  ReiTabSafety: {
    child: {
      esModuleURI: "resource:///actors/ReiTabSafetyChild.sys.mjs",
      events: {
        input: { capture: true, mozSystemGroup: true },
        change: { capture: true, mozSystemGroup: true },
        beforeprint: { capture: true },
        afterprint: { capture: true },
      },
    },
    allFrames: true,
    remoteTypes: ["web"],
    safeForUntrustedWebProcess: true,
  },
  ZenModsMarketplace: {
    parent: {
      esModuleURI: "resource:///actors/ReiModsMarketplaceParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/ReiModsMarketplaceChild.sys.mjs",
      events: {
        DOMContentLoaded: {},
      },
    },
    safeForUntrustedWebProcess: true,
    matches: [
      ...Services.prefs.getStringPref("zen.injections.match-urls").split(","),
      "about:preferences",
    ],
  },
  ZenContentHandler: {
    parent: {
      esModuleURI: "resource:///actors/ReiContentHandlerParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/ReiContentHandlerChild.sys.mjs",
      events: {
        mousedown: {
          capture: true,
        },
        keydown: {
          capture: true,
        },
        click: {
          capture: true,
        },
      },
    },
    remoteTypes: ["web", "file"],
    safeForUntrustedWebProcess: true,
  },
  ZenBrowserToolbar: {
    parent: {
      esModuleURI: "resource:///actors/ReiBrowserToolbarParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/ReiBrowserToolbarChild.sys.mjs",
      events: {
        DOMContentLoaded: {},
      },
    },
    messageManagerGroups: ["browsers"],
    safeForUntrustedWebProcess: true,
  },
  ZenWindowDrag: {
    parent: {
      esModuleURI: "resource:///actors/ReiWindowDragParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/ReiWindowDragChild.sys.mjs",
      events: {
        mousedown: {
          mozSystemGroup: true,
        },
      },
    },
    messageManagerGroups: ["browsers"],
    remoteTypes: ["web", "file"],
    safeForUntrustedWebProcess: true,
    enablePreference: "zen.view.drag-window-from-content",
  },
};

if (!Services.appinfo.inSafeMode) {
  JSWINDOWACTORS.ZenBoosts = {
    parent: {
      esModuleURI: "resource:///actors/ReiBoostsParent.sys.mjs",
    },
    child: {
      esModuleURI: "resource:///actors/ReiBoostsChild.sys.mjs",
      events: {
        DOMContentLoaded: {},
      },
    },
    safeForUntrustedWebProcess: true,
    remoteTypes: ["web", "file"],
    enablePreference: "zen.boosts.enabled",
  };
}

export let gZenActorsManager = {
  init() {
    ActorManagerParent.addJSProcessActors(JSPROCESSACTORS);
    ActorManagerParent.addJSWindowActors(JSWINDOWACTORS);
  },
};
