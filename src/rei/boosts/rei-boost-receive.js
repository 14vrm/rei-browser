/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at http://mozilla.org/MPL/2.0/. */

// @ts-check

"use strict";

{
  const { nsZenBoostReceiveDialog } = ChromeUtils.importESModule(
    "resource:///modules/rei/boosts/ReiBoostReceiveDialog.mjs"
  );
  const args = window.arguments?.[0] || {};
  window.addEventListener(
    "load",
    () => {
      window.receiveDialog = new nsZenBoostReceiveDialog(
        document,
        window,
        args
      );
    },
    { once: true }
  );
}
