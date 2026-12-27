/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

// One actor per inspected or edited document. Never transmit a field value.
export class ReiTabSafetyChild extends JSWindowActorChild {
  edited = false;
  printing = false;

  handleEvent(event) {
    if (event.type === "beforeprint" || event.type === "afterprint") {
      this.printing = event.type === "beforeprint";
    } else {
      // Stay conservative even when a framework replaces an edited node.
      this.edited = true;
    }
  }

  receiveMessage({ name, data }) {
    if (name !== "CanUnload") {
      return false;
    }
    const doc = this.document;
    if (!doc || this.edited || this.printing || doc.readyState !== "complete" ||
        doc.designMode === "on" || doc.fullscreenElement ||
        doc.pictureInPictureElement || doc.querySelector(
          '[contenteditable]:not([contenteditable="false"]),dialog[open],object,embed'
        )) {
      return false;
    }
    for (const el of doc.querySelectorAll("audio,video")) {
      if ((!el.paused && !el.ended) || el.srcObject ||
          (data.protectMedia && !el.ended && el.currentTime > 0)) {
        return false;
      }
    }
    for (const el of doc.querySelectorAll("input,textarea,select")) {
      if (el.type === "hidden") {
        continue;
      }
      if (el.localName === "select") {
        if (Array.from(el.options).some(opt => opt.selected !== opt.defaultSelected)) {
          return false;
        }
      } else if (el.files?.length || el.value !== el.defaultValue ||
                 el.checked !== el.defaultChecked) {
        return false;
      }
    }
    return true;
  }
}
