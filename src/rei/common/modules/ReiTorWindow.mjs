/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

// This is a build gate, deliberately not a preference. Never route a normal
// private window through an application-wide proxy.
export const TOR_WINDOW_AVAILABLE = false;

// Only for a new, disposable profile in a separately confined process.
// Preferences alone do not enforce network isolation.
export function torProfilePreferences(port) {
  if (!Number.isInteger(port) || port < 1 || port > 65535) {
    throw new RangeError("Invalid Tor listener");
  }
  return Object.freeze({
    "browser.privatebrowsing.autostart": true,
    "browser.shell.checkDefaultBrowser": false,
    "browser.startup.page": 0,
    "browser.sessionstore.resume_from_crash": false,
    "browser.sessionstore.resume_session_once": false,
    "browser.sessionstore.privacy_level": 2,
    "extensions.autoDisableScopes": 15,
    "extensions.enabledScopes": 1,
    "network.protocol-handler.external-default": false,
    "network.protocol-handler.warn-external-default": true,
    "network.proxy.socks5_remote_dns": true,
    "network.dns.disablePrefetchFromHTTPS": true,
    "browser.urlbar.speculativeConnect.enabled": false,
    "browser.startup.homepage": "about:blank",
    "startup.homepage_welcome_url": "",
    "startup.homepage_welcome_url.additional": "",
    "startup.homepage_override_url": "",
    "zen.welcome-screen.seen": true,
    "network.proxy.type": 1,
    "network.proxy.socks": "127.0.0.1",
    "network.proxy.socks_port": port,
    "network.proxy.socks_version": 5,
    "network.proxy.socks_remote_dns": true,
    "network.proxy.no_proxies_on": "",
    "network.proxy.failover_direct": false,
    "network.trr.mode": 5,
    "network.dns.disablePrefetch": true,
    "network.prefetch-next": false,
    "network.predictor.enabled": false,
    "network.http.speculative-parallel-limit": 0,
    "network.http.http3.enable": false,
    "network.captive-portal-service.enabled": false,
    "network.connectivity-service.enabled": false,
    "media.peerconnection.enabled": false,
    "media.eme.enabled": false,
    "privacy.resistFingerprinting": true,
    "privacy.resistFingerprinting.letterboxing": true,
    "privacy.spoof_english": 2,
    "browser.search.suggest.enabled": false,
    "browser.search.suggest.enabled.private": false,
    "browser.urlbar.suggest.searches": false,
    "browser.send_pings": false,
    "geo.enabled": false,
    "network.webtransport.enabled": false,
    "network.proxy.allow_hijacking_localhost": true,
    "identity.fxaccounts.enabled": false,
    "signon.rememberSignons": false,
    "browser.cache.disk.enable": false,
  });
}

// The supervisor owns the listener, process and private profile. It must
// enforce the network boundary even during startup, shutdown and crashes.
// No navigation, referrer, cookies or caller-supplied executable cross over.
export async function runIsolatedSession(supervisor, signal) {
  signal.throwIfAborted();
  const session = await supervisor.createDisposableSession(signal);
  try {
    const circuit = await session.waitForCircuit(signal);
    signal.throwIfAborted();
    if (circuit?.connected !== true || circuit.host !== "127.0.0.1") {
      throw new Error("Tor circuit unavailable");
    }
    const preferences = torProfilePreferences(circuit.port);
    await session.restrictNetworkToListener(circuit.host, circuit.port);
    signal.throwIfAborted();
    if (session.isConfined() !== true || session.isConnected() !== true) {
      throw new Error("Tor isolation not ready");
    }
    const profile = await session.createPrivateProfile();
    try {
      signal.throwIfAborted();
      if (typeof profile.path !== "string" || !profile.path.trim()) {
        throw new Error("Missing disposable profile");
      }
      await profile.writePreferences(preferences);
      signal.throwIfAborted();
      if (session.isConnected() !== true || session.isConfined() !== true) {
        throw new Error("Tor connection changed before startup");
      }
      await session.runUntilExitOrDisconnect({
        args: ["-no-remote", "-profile", profile.path, "-private-window", "about:blank"],
        signal,
      });
    } finally {
      await session.stopClient();
      await profile.remove();
    }
  } finally {
    // Stop the client before releasing confinement or destroying Tor.
    await session.stopAndDispose();
  }
}

export async function openTorWindow() {
  if (!TOR_WINDOW_AVAILABLE) {
    throw new Error("Rei Tor windows are disabled pending isolation tests");
  }
  throw new Error("No verified Tor supervisor installed");
}
