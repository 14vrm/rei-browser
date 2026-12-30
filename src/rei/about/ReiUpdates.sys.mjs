// MPL-2.0. One foreground observer for Settings and About. Gecko owns downloads.
const { AppConstants } = ChromeUtils.importESModule("resource://gre/modules/AppConstants.sys.mjs");
const { UpdateUtils } = ChromeUtils.importESModule("resource://gre/modules/UpdateUtils.sys.mjs");
export const native = AppConstants.MOZ_UPDATER && UpdateUtils.UpdateChannel === "reimar";
let client;
let latest = [];
let views = new Set();

function restart() {
  if (!Services.policies.isAllowed("appUpdate") ||
      client.aus.currentState !== Ci.nsIApplicationUpdateService.STATE_PENDING) {
    return;
  }
  const cancel = Cc["@mozilla.org/supports-PRBool;1"].createInstance(Ci.nsISupportsPRBool);
  Services.obs.notifyObservers(cancel, "quit-application-requested", "restart");
  if (!cancel.data) {
    Services.startup.quit(Ci.nsIAppStartup.eAttemptQuit | Ci.nsIAppStartup.eRestart);
  }
}

export function sharedClient() {
  const { AppUpdater } = ChromeUtils.importESModule("resource://gre/modules/AppUpdater.sys.mjs");
  if (!client) {
    client = new AppUpdater();
    const owner = client;
    client.addListener((...args) => {
      if (client !== owner) {
        return;
      }
      latest = args;
      for (const render of views) {
        render(...args);
      }
    });
  }
  return client;
}

export function mount(win, text, button, details) {
  const { l10n } = win.document;
  const info = Services.appinfo;
  const build = [
    ...(details.id === "rei-update-details"
      ? [AppConstants.MOZ_APP_VERSION_DISPLAY, "Firefox " + info.platformVersion] : []),
    info.appBuildID, UpdateUtils.UpdateChannel,
  ].join(" · ");
  details.textContent = build;
  if (!native) {
    l10n.setAttributes(text, AppConstants.platform === "linux" ? "rei-update-linux" :
      AppConstants.platform === "win" ? "rei-update-source" : "rei-update-manual-package");
    return;
  }
  const { AppUpdater } = ChromeUtils.importESModule("resource://gre/modules/AppUpdater.sys.mjs");
  const S = AppUpdater.STATUS;
  sharedClient();
  // Explicit checks always ask before starting a new download. Background
  // checks continue to use Gecko's installation-wide automatic update setting.
  const check = () => client.check({ checkOnly: true });
  function render(status = S.NEVER_CHECKED, bytes = 0, total = 0) {
    const verified = Services.prefs.getStringPref("rei.update.lastVerified", "");
    if (verified) {
      l10n.setAttributes(details, "rei-update-last-check", {
        build, date: new Date(verified).toLocaleString(),
      });
    }
    let message = "rei-update-test";
    let label = "check";
    let action = check;
    if (!Services.policies.isAllowed("appUpdate")) {
      status = S.UPDATE_DISABLED_BY_POLICY;
    }
    const messages = {
      [S.NO_UPDATER]: "manual", [S.UPDATE_DISABLED_BY_POLICY]: "policy-disabled",
      [S.OTHER_INSTANCE_HANDLING_UPDATES]: "other-instance",
      [S.UNSUPPORTED_SYSTEM]: "unsupported", [S.MANUAL_UPDATE]: "manual",
      [S.CHECKING]: "checking", [S.NO_UPDATES_FOUND]: "up-to-date",
      [S.DOWNLOADING]: "downloading", [S.DOWNLOAD_FAILED]: "download-failed",
      [S.DOWNLOAD_AND_INSTALL]: "available", [S.STAGING]: "applying",
      [S.READY_FOR_RESTART]: "ready", [S.INTERNAL_ERROR]: "internal-error",
      [S.CHECKING_FAILED]: "checking-failed",
    };
    if (messages[status]) {
      message = "zen-about-update-" + messages[status];
    }
    if (status === S.DOWNLOAD_AND_INSTALL) {
      label = "download";
      action = () => client.allowUpdateDownload();
    } else if (status === S.READY_FOR_RESTART) {
      label = "restart";
      action = restart;
    } else if (![S.NEVER_CHECKED, S.NO_UPDATES_FOUND, S.CHECKING_FAILED,
      S.INTERNAL_ERROR, S.DOWNLOAD_FAILED].includes(status)) {
      action = null;
    }
    l10n.setAttributes(text, message, { version: "b8",
      transfer: total > 0 ? Math.floor(100 * bytes / total) + "%" : "…" });
    button.hidden = !action;
    button.onclick = action;
    if (action) {
      l10n.setAttributes(button, "zen-about-update-" + label);
    }
  }
  views.add(render);
  win.addEventListener("unload", () => {
    views.delete(render);
    if (!views.size) {
      client.stop();
      client = null;
      latest = [];
    }
  }, { once: true });
  render(...latest);
  const { STATE_PENDING, STATE_DOWNLOADING, STATE_STAGING } = Ci.nsIApplicationUpdateService;
  if ([STATE_PENDING, STATE_DOWNLOADING, STATE_STAGING].includes(client.aus.currentState)) {
    check();
  }
  const auto = win.document.getElementById("rei-update-auto");
  if (auto && Services.policies.isAllowed("appUpdate")) {
    auto.parentNode.hidden = false;
    UpdateUtils.getAppUpdateAutoEnabled().then(value => {
      auto.checked = value;
      auto.disabled = UpdateUtils.appUpdateAutoSettingIsLocked() ||
        Services.prefs.prefIsLocked("app.update.auto");
    }).catch(console.error);
    auto.onchange = async () => {
      auto.disabled = true;
      try {
        await UpdateUtils.setAppUpdateAutoEnabled(auto.checked);
      } catch (error) {
        auto.checked = !auto.checked;
        console.error(error);
      } finally {
        auto.disabled = false;
      }
    };
    const history = win.document.getElementById("rei-update-history");
    history.hidden = false;
    history.ontoggle = async () => {
      if (history.open) {
        const items = await client.um.getHistory();
        history.lastElementChild.textContent = items.slice(0, 10)
          .map(item => [item.displayVersion, item.buildID, item.state].join(" · ")).join("\n") || "—";
      }
    };
  }
}
