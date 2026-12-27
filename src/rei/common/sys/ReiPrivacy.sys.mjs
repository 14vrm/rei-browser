/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

// Match remarketing endpoints only. Do not block a whole provider, top-level
// navigation, script loads, account APIs, or ordinary first-party images.
export function isRemarketingPixel(host, path) {
  return (host === "www.google.com" || host === "www.googleadservices.com") &&
    /^\/pagead\/(?:1p-user-list|viewthroughconversion|1p-conversion|conversion)(?:[/?#]|$)/.test(path);
}

export function shouldBlockPixel(channel, prefs, types) {
  const info = channel.loadInfo;
  if (info.externalContentPolicyType !== types.TYPE_IMAGE ||
      !isRemarketingPixel(channel.URI.asciiHost, channel.URI.pathQueryRef) ||
      !prefs.getBoolPref("rei.privacy.blockAdPixels", true) ||
      info.cookieJarSettings?.isOnContentBlockingAllowList ||
      info.isOn3PCBExceptionList ||
      !info.loadingPrincipal?.isContentPrincipal) {
    return false;
  }
  const enabled = prefs.getBoolPref("privacy.trackingprotection.enabled", false) ||
    (info.originAttributes.privateBrowsingId > 0 &&
     prefs.getBoolPref("privacy.trackingprotection.pbmode.enabled", false));
  const top = info.browsingContext?.top.currentWindowGlobal?.documentPrincipal;
  return Boolean(enabled && top?.isContentPrincipal &&
    top.isThirdPartyURI(channel.URI));
}

let initialized = false;

export function init() {
  if (initialized) {
    return;
  }
  Services.obs.addObserver(channel => {
    channel.QueryInterface(Ci.nsIHttpChannel);
    if (shouldBlockPixel(channel, Services.prefs, Ci.nsIContentPolicy)) {
      channel.cancel(Cr.NS_ERROR_CONTENT_BLOCKED);
    }
  }, "http-on-modify-request");
  initialized = true;
}
