/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

const kRecommendedPerformancePref =
  "browser.preferences.defaultPerformanceSettings.enabled";
const kHardwareAccelerationPref = "layers.acceleration.disabled";

export class ZenSettingsAdvanced {
  constructor(settings) {
    this.settings = settings;
    this.#initPerformance();
    this.#initHardwareProtection();
  }

  #initHardwareProtection() {
    const control = document.getElementById("rei-privacy-hardware");
    const pref = "privacy.fingerprintingProtection.overrides";
    const rfp = "privacy.resistFingerprinting";
    const fpp = "privacy.fingerprintingProtection";
    const targets = ["+AudioContext", "+NavigatorHWConcurrency"];
    const read = () => Services.prefs.getStringPref(pref, "").split(",").filter(Boolean);
    this.settings.watchPrefs([pref, rfp, fpp], () => {
      const values = read();
      const enhanced = Services.prefs.getBoolPref(rfp, false);
      const all = targets.every(target => values.includes(target));
      // Leave partial, negative and custom all-target policies untouched.
      const custom = values.some(value => value.slice(1) == "AllTargets" ||
        (targets.includes("+" + value.slice(1)) && (!all || value.startsWith("-"))));
      control.disabled = enhanced || custom || Services.prefs.prefIsLocked(pref) ||
        !Services.prefs.getBoolPref(fpp, false);
      control.pressed = enhanced || (all && Services.prefs.getBoolPref(fpp, false));
    });
    control.addEventListener("toggle", () => {
      if (control.disabled || Services.prefs.prefIsLocked(pref)) {
        return;
      }
      const values = read().filter(value => !targets.includes(value));
      if (control.pressed) {
        values.push(...targets);
      }
      const next = values.join(",");
      if (next == Services.prefs.getDefaultBranch("").getStringPref(pref, "")) {
        Services.prefs.clearUserPref(pref);
      } else {
        Services.prefs.setStringPref(pref, next);
      }
    });
  }

  #initPerformance() {
    const row = document.getElementById("zen-settings-hardware-acceleration");
    let wasRecommended = null;
    this.settings.watchPrefs(
      [kRecommendedPerformancePref, kHardwareAccelerationPref],
      () => {
        const isRecommended = Services.prefs.getBoolPref(
          kRecommendedPerformancePref,
          true
        );
        if (
          isRecommended &&
          wasRecommended === false &&
          !Services.prefs.prefIsLocked(kHardwareAccelerationPref)
        ) {
          Services.prefs.clearUserPref(kHardwareAccelerationPref);
        }
        wasRecommended = isRecommended;
        row.hidden =
          isRecommended &&
          !Services.prefs.prefHasUserValue(kHardwareAccelerationPref);
      }
    );
  }
}
