/* MPL-2.0 */
import assert from "node:assert/strict";
import { test } from "node:test";
import { isRemarketingPixel, shouldBlockPixel } from "../src/rei/common/sys/ReiPrivacy.sys.mjs";

const types = { TYPE_IMAGE: 3 };
const defaults = { "privacy.trackingprotection.enabled": true };

function check(info = {}, values = defaults) {
  const channel = {
    URI: { asciiHost: "www.google.com", pathQueryRef: "/pagead/1p-user-list/123?event=visit" },
    loadInfo: {
      externalContentPolicyType: types.TYPE_IMAGE,
      loadingPrincipal: { isContentPrincipal: true },
      originAttributes: {},
      browsingContext: { top: { currentWindowGlobal: {
        documentPrincipal: { isContentPrincipal: true, isThirdPartyURI: () => true },
      } } },
      ...info,
    },
  };
  return shouldBlockPixel(channel, { getBoolPref: (key, fallback) => values[key] ?? fallback }, types);
}

test("third-party pixel blocking respects protection mode and exemptions", () => {
  assert.equal(check(), true);
  assert.equal(check({}, {}), false);
  assert.equal(check({}, { ...defaults, "rei.privacy.blockAdPixels": false }), false);
  assert.equal(check({ cookieJarSettings: { isOnContentBlockingAllowList: true } }), false);
  assert.equal(check({ isOn3PCBExceptionList: true }), false);
  assert.equal(check({ originAttributes: { privateBrowsingId: 1 } },
    { "privacy.trackingprotection.pbmode.enabled": true }), true);
});

test("ordinary resources, scripts, navigations and first-party loads stay available", () => {
  for (const path of ["/", "/accounts", "/search?q=/pagead/1p-user-list", "/pagead/conversion.js",
    "/recaptcha/api.js", "/pagead/1p-user-listing", "/maps/tile.png"]) {
    assert.equal(isRemarketingPixel("www.google.com", path), false);
  }
  assert.equal(isRemarketingPixel("www.google.com.example.org", "/pagead/conversion/"), false);
  for (const type of [2, 4, 6, 7, 11]) {
    assert.equal(check({ externalContentPolicyType: type }), false);
  }
  assert.equal(check({ browsingContext: null }), false);
  assert.equal(check({ browsingContext: { top: { currentWindowGlobal: {
    documentPrincipal: { isContentPrincipal: true, isThirdPartyURI: () => false },
  } } } }), false);
});
