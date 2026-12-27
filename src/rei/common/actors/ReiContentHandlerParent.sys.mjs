// This Source Code Form is subject to the terms of the Mozilla Public
// License, v. 2.0. If a copy of the MPL was not distributed with this
// file, You can obtain one at http://mozilla.org/MPL/2.0/.

const lazy = {};

ChromeUtils.defineESModuleGetters(lazy, {
  ZenLittleWindow:
    "resource:///modules/rei/littlewindow/ReiLittleWindow.sys.mjs",
});

export class ZenContentHandlerParent extends JSWindowActorParent {
  receiveMessage(message) {
    const window = this.browsingContext.topChromeWindow;
    if (!window) {
      return;
    }
    switch (message.name) {
      case "ZenContentHandler:OpenGlance":
      case "ZenContentHandler:OpenSplit":
      case "ZenContentHandler:OpenLittleWindow": {
        const link = this.#linkData(message.data);
        const tab = this.#tab(window);
        if (!link || !tab || tab.closing) {
          return;
        }
        if (message.name === "ZenContentHandler:OpenGlance") {
          window.gZenGlanceManager.openGlance(link);
        } else if (message.name === "ZenContentHandler:OpenSplit") {
          window.gZenViewSplitter.splitLink({ ...link, tab });
        } else {
          lazy.ZenLittleWindow.open({
            ...link,
            openerWindow: window,
            userContextId: tab.userContextId,
          });
        }
        break;
      }
      case "ZenContentHandler:CloseGlance": {
        // Explicitly allowlist fields from content; never forward
        // skipPermitUnload or other privileged flags.
        const { noAnimation, setNewID, hasFocused } = message.data ?? {};
        window.gZenGlanceManager.closeGlance({
          onTabClose: true,
          noAnimation: !!noAnimation,
          setNewID: typeof setNewID === "string" ? setNewID : null,
          hasFocused: !!hasFocused,
        });
        break;
      }
      case "ZenContentHandler:RecordLinkClickData": {
        window.gZenGlanceManager.lastLinkClickData = message.data;
        break;
      }
      default:
        console.warn(`[ZenContentHandler]: Unknown message: ${message.name}`);
    }
  }

  #linkData(data) {
    // Only the parent can establish the sender's identity. Messages can
    // arrive after navigation, when a different document owns the frame.
    const sender = this.manager;
    if (!sender || sender !== this.browsingContext.currentWindowGlobal ||
        typeof data?.url !== "string" || !data.url) {
      return null;
    }
    const principal = sender.documentPrincipal;
    if (!principal?.isContentPrincipal) {
      return null;
    }
    try {
      const uri = Services.io.newURI(data.url);
      if (!uri.schemeIs("https") && !uri.schemeIs("http")) {
        return null;
      }
      Services.scriptSecurityManager.checkLoadURIWithPrincipal(
        principal, uri, Ci.nsIScriptSecurityManager.DISALLOW_INHERIT_PRINCIPAL
      );
      return { url: uri.spec, triggeringPrincipal: principal };
    } catch {
      return null;
    }
  }

  #tab(window) {
    const browser = this.browsingContext.top.embedderElement;
    return browser ? window.gBrowser.getTabForBrowser(browser) : null;
  }
}
