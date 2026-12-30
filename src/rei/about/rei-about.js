/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

const lazy = {};

ChromeUtils.defineESModuleGetters(lazy, {
  AppConstants: "resource://gre/modules/AppConstants.sys.mjs",
  Downloads: "resource://gre/modules/Downloads.sys.mjs",
});

const { checkRelease, assertInstaller } = ChromeUtils.importESModule(
  "chrome://browser/content/rei-components/windows/ReiReleases.sys.mjs"
);

ChromeUtils.defineLazyGetter(lazy, "ClipboardHelper", () =>
  Cc["@mozilla.org/widget/clipboardhelper;1"].getService(Ci.nsIClipboardHelper)
);

const kCopiedHintMs = 1500;

class nsZenAboutDialog {
  #controller = new AbortController();
  #download = null;
  #buttonAction = null;
  #copiedTimer = null;

  constructor() {
    this.#initVersion();
    this.#initLinks();
    this.#initUpdater();

    document
      .getElementById("zen-about-escape-key")
      .addEventListener("command", () => window.close());
    window.addEventListener("unload", () => this.destroy(), { once: true });
  }

  destroy() {
    this.stopUpdateChecks();
    window.clearTimeout(this.#copiedTimer);
  }

  get #arch() {
    const arch = Services.sysinfo.get("arch");
    if (["x86", "x86-64"].includes(arch)) {
      return Services.appinfo.is64Bit ? "64-bit" : "32-bit";
    }
    return arch;
  }

  /**
   * Twilight versions carry a "t" and change daily, so a build date is the
   * only way to tell two of them apart.
   *
   * @param {string} version A display version such as "1.25t".
   * @returns {boolean}
   */
  static isRollingVersion(version) {
    return version.includes("t");
  }

  /**
   * @param {string} buildID A build id such as "20261029120000".
   * @returns {string} The build date in ISO format.
   */
  static buildDate(buildID) {
    return `${buildID.slice(0, 4)}-${buildID.slice(4, 6)}-${buildID.slice(6, 8)}`;
  }

  #initVersion() {
    const args = {
      version: lazy.AppConstants.MOZ_APP_VERSION_DISPLAY,
      firefoxVersion: lazy.AppConstants.ZEN_FIREFOX_VERSION,
      arch: this.#arch,
    };
    let versionId = "zen-about-version";
    if (nsZenAboutDialog.isRollingVersion(Services.appinfo.version)) {
      args.isodate = nsZenAboutDialog.buildDate(Services.appinfo.appBuildID);
      versionId = "zen-about-version-twilight";
    }
    document.l10n.setAttributes(
      document.getElementById("zen-about-version-text"),
      versionId,
      args
    );
    document.l10n.setAttributes(
      document.getElementById("zen-about-firefox-version"),
      "zen-about-firefox-version",
      args
    );
    const version = document.getElementById("zen-about-version");
    version.addEventListener("click", () => {
      if (window.getSelection().isCollapsed) {
        this.copyBuildInfo();
      }
    });
    version.addEventListener("keydown", event => {
      if (event.key == "Enter" || event.key == " ") {
        event.preventDefault();
        this.copyBuildInfo();
      }
    });
  }

  /**
   * Plain-text summary of this build, handy when filing issues.
   */
  get buildInfo() {
    return [
      `${Services.appinfo.name} ${lazy.AppConstants.MOZ_APP_VERSION_DISPLAY} (${this.#arch})`,
      `Firefox ${lazy.AppConstants.ZEN_FIREFOX_VERSION}`,
      `Build ID ${Services.appinfo.appBuildID}`,
      `${Services.sysinfo.getProperty("name")} ${Services.sysinfo.getProperty("version")}`,
    ].join("\n");
  }

  copyBuildInfo() {
    lazy.ClipboardHelper.copyString(this.buildInfo);
    const hint = document.getElementById("zen-about-copied");
    hint.hidden = false;
    window.clearTimeout(this.#copiedTimer);
    this.#copiedTimer = window.setTimeout(() => {
      hint.hidden = true;
    }, kCopiedHintMs);
  }

  get releaseNotesURL() {
    const pref = "app.releaseNotesURL.aboutDialog";
    if (Services.prefs.getPrefType(pref) != Services.prefs.PREF_INVALID) {
      const url = Services.urlFormatter.formatURLPref(pref);
      if (url != "about:blank") {
        return url;
      }
    }
    return "";
  }

  #initLinks() {
    const releaseNotes = document.getElementById("zen-about-release-notes");
    const releaseNotesURL = this.releaseNotesURL;
    if (releaseNotesURL) {
      releaseNotes.href = releaseNotesURL;
    } else {
      releaseNotes.remove();
    }
    document
      .getElementById("zen-about-content")
      .addEventListener("click", event => {
        const link = event.target.closest("a[href]");
        if (!link || event.button != 0) {
          return;
        }
        event.preventDefault();
        this.openLink(link.href);
      });
  }

  openLink(url) {
    if (!url) {
      return;
    }
    window.openTrustedLinkIn(url, "tab");
  }

  #initUpdater() {
    const updates = ChromeUtils.importESModule(
      "chrome://browser/content/rei-components/windows/ReiUpdates.sys.mjs"
    );
    const details = document.createElementNS("http://www.w3.org/1999/xhtml", "small");
    document.getElementById("zen-about-firefox-version").after(details);
    updates.mount(window, document.getElementById("zen-about-update-text"),
      document.getElementById("zen-about-update-button"), details);
    if (updates.native || lazy.AppConstants.platform !== "win") {
      return;
    }
    if (lazy.AppConstants.platform !== "win" ||
        !Services.appinfo.XPCOMABI.startsWith("x86_64-") ||
        Services.sysinfo.getProperty("isPackagedApp")) {
      document.getElementById("zen-about-update").hidden = true;
      return;
    }
    if (!Services.policies.isAllowed("appUpdate")) {
      this.#show("blocked", { textId: "zen-about-update-policy-disabled" });
      return;
    }
    document.getElementById("zen-about-update-button")
      .addEventListener("click", () => this.#buttonAction?.());
    this.#show("never-checked", {
      textId: "rei-update-source",
      buttonId: "zen-about-update-check",
      action: () => this.checkForUpdates(),
    });
  }

  stopUpdateChecks() {
    this.#controller.abort();
    this.#download?.cancel();
  }

  async checkForUpdates() {
    this.#show("checking", { textId: "zen-about-update-checking" });
    const signal = this.#controller.signal;
    try {
      const info = await checkRelease(lazy.AppConstants.MOZ_APP_VERSION_DISPLAY,
        window.fetch.bind(window), window.crypto.subtle,
        AbortSignal.any([signal, AbortSignal.timeout(30000)]));
      signal.throwIfAborted();
      if (!info) {
        this.#show("up-to-date", {
          textId: "rei-update-no-newer",
          buttonId: "zen-about-update-check",
          action: () => this.checkForUpdates(),
        });
        return;
      }
      this.#show("available", {
        textId: "zen-about-update-available",
        textArgs: { version: info.version },
        buttonId: "rei-update-save",
        action: () => this.#saveInstaller(info),
      });
    } catch (error) {
      if (!signal.aborted) {
        console.error("Rei release check failed", error);
        this.#show("failed", {
          textId: "rei-update-unverified",
          buttonId: "zen-about-update-try-again",
          action: () => this.checkForUpdates(),
        });
      }
    }
  }

  async #saveInstaller(info) {
    this.#show("downloading", { textId: "rei-update-verifying" });
    const signal = this.#controller.signal;
    let temporary;
    try {
      const folder = await lazy.Downloads.getSystemDownloadsDirectory();
      temporary = await IOUtils.createUniqueDirectory(folder, "Rei-update");
      const path = PathUtils.join(temporary, "installer.part");
      const download = await lazy.Downloads.createDownload({
        source: { url: info.url, isPrivate: true },
        target: path,
        launchWhenSucceeded: false,
      });
      this.#download = download;
      download.onchange = () => {
        if (download.currentBytes > info.bytes && !download.stopped) {
          download.cancel();
        }
      };
      signal.throwIfAborted();
      await download.start();
      assertInstaller(info, (await IOUtils.stat(path)).size,
        await IOUtils.computeHexDigest(path, "sha256"));
      signal.throwIfAborted();
      await IOUtils.move(path, PathUtils.join(folder, info.name), { noOverwrite: true });
      this.#show("ready", {
        textId: "rei-update-saved",
        textArgs: { name: info.name },
      });
    } catch (error) {
      if (!signal.aborted) {
        console.error("Rei installer not saved", error);
        this.#show("failed", {
          textId: "rei-update-save-failed",
          buttonId: "zen-about-update-try-again",
          action: () => this.checkForUpdates(),
        });
      }
    } finally {
      this.#download = null;
      if (temporary) {
        await IOUtils.remove(temporary, { recursive: true, ignoreAbsent: true });
      }
    }
  }

  #show(state, { textId, textArgs = {}, buttonId, action, primary = false }) {
    const section = document.getElementById("zen-about-update");
    section.hidden = false;
    section.dataset.state = state;

    const text = document.getElementById("zen-about-update-text");
    text.hidden = !textId;
    if (textId) {
      document.l10n.setAttributes(text, textId, textArgs);
    } else {
      text.removeAttribute("data-l10n-id");
      text.textContent = "";
    }

    const button = document.getElementById("zen-about-update-button");
    this.#buttonAction = buttonId ? action : null;
    button.hidden = !buttonId;
    if (buttonId) {
      document.l10n.setAttributes(button, buttonId);
    }
    button.classList.toggle("primary", primary);
    if (primary) {
      button.focus();
    }
  }
}

window.zenAboutDialog = new nsZenAboutDialog();
