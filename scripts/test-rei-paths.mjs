// MPL-2.0. Validate paths on case-sensitive platforms before downloading Gecko.
import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { readFileSync } from "node:fs";
import { posix as path } from "node:path";

const files = new Set(execFileSync("git", ["ls-files", "-z"], {
  encoding: "utf8", maxBuffer: 8 * 1024 * 1024,
}).split("\0").filter(Boolean));

test("Rei owns the source tree, asset names and localization paths", () => {
  for (const name of files) {
    assert.doesNotMatch(name, /(?:^|\/)(?:zen(?:[./_-]|[A-Z])|nsI?Zen|TestZen)|\/browser_zen_/);
  }
  for (const required of ["src/rei/moz.build", "src/rei/moz.configure",
    "prefs/rei/static.yaml", "locales/en-US/browser/browser/rei-settings.ftl"]) {
    assert.ok(files.has(required),required);
  }
});

test("browser JAR resources and module sources resolve with exact case", () => {
  for (const name of files) {
    if (!name.startsWith("src/")) continue;
    if (name.endsWith(".mn")) {
      const base = name.includes("/themes/") ? "src/browser/themes/shared" : "src/browser/base";
      for (const [, source] of readFileSync(name,"utf8").matchAll(/\(([^)\n]+)\)/g)) {
        if (/rei/i.test(source)) {
          assert.ok(files.has(path.join(base,source)),name+" → "+source);
        }
      }
    }
    if (name.startsWith("src/rei/") && name.endsWith("/moz.build")) {
      const entries = readFileSync(name,"utf8").matchAll(/"([^"\n]*Rei[^"\n]*\.[^"\n]+)"/g);
      for (const [, file] of entries) {
        if (file === "ReiSiteSearchDump.json") continue; // generated during import
        assert.ok(files.has(path.join(path.dirname(name), file)),name+" → "+file);
      }
    }
  }
});

test("Gecko file lists stay sorted after source renames", () => {
  for (const file of files) {
    if (!file.startsWith("src/rei/") || !file.endsWith("/moz.build")) continue;
    const lists = readFileSync(file,"utf8").matchAll(
      /^\s*((?:MOZ_SRC_FILES|EXTRA_JS_MODULES|FINAL_TARGET_FILES|SOURCES|XPIDL_SOURCES|EXPORTS)[.\w]*)\s*\+=\s*\[([^\]]*)\]/gm
    );
    for (const [, variable, body] of lists) {
      const values = Array.from(body.matchAll(/^\s*"([^"]+)"/gm), m => m[1].toLowerCase());
      assert.deepEqual(values, [...values].sort(), file+" "+variable);
    }
  }
});
