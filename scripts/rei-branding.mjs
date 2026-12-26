/* MPL-2.0. Surfer writes Zen-specific defaults even for custom brands. */
import { readFileSync, writeFileSync } from "node:fs";
import assert from "node:assert/strict";

const read = path => readFileSync(path, "utf8");
const config = JSON.parse(read("surfer.json"));
const display = config.brands.release.release.displayVersion;
assert.match(display, /^(?:b[1-9]\d*|\d+\.\d+\.\d+)$/);
const home = "resource:///chrome/browser/content/browser/rei/index.html";
const repo = "https://github.com/14vrm/rei-browser";
const prefs = new Map([
  ["startup.homepage_welcome_url", home],
  ["startup.homepage_welcome_url.additional", ""],
  ["startup.homepage_override_url", home + "#release"],
  ["app.update.url.manual", repo + "/actions/workflows/rei-windows.yml"],
  ["app.update.url.details", home + "#release"],
  ["app.releaseNotesURL", home + "#release"],
  ["app.releaseNotesURL.aboutDialog", home + "#release"],
  ["app.releaseNotesURL.prompt", home + "#release"],
]);

const path = "engine/browser/branding/release/pref/firefox-branding.js";
let source = read(path);
for (const [key, value] of prefs) {
  const prefix = 'pref("' + key + '", ';
  const lines = source.split("\n").filter(line => line.startsWith(prefix));
  assert.equal(lines.length, 1, "Missing or duplicate preference " + key);
  source = source.replace(lines[0], prefix + JSON.stringify(value) + ");");
}
writeFileSync(path, source);

// Windows and Gecko require a numeric version for upgrade ordering.
// Keep b1's numeric prefix during beta. Surfer still writes the exact Rei
// label to version_display.txt for About, Settings and the installer.
const build = "node_modules/@zen-browser/surfer/dist/commands/build.js";
const original = "'browser/config/version.txt'), version);";
const patched = "'browser/config/version.txt'), /^b[0-9]+$/.test(version) ? '1.28' + version : version);";
const code = read(build);
assert.ok(code.includes(original) || code.includes(patched), "Check Surfer version writer");
writeFileSync(build, code.replace(original, patched));
