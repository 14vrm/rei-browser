/* MPL-2.0 */
import { test } from "node:test";
import assert from "node:assert/strict";
import { readFile, writeFile, mkdtemp, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { compareVersions, checkRelease, verifyManifest, assertInstaller } from "../src/zen/about/ReiReleases.sys.mjs";

test("beta, stable and downgrade ordering", () => {
  assert.ok(compareVersions("b10", "b9") > 0);
  assert.ok(compareVersions("1.0.0", "b99") > 0);
  assert.ok(compareVersions("1.2.3", "1.10.0") < 0);
  assert.throws(() => compareVersions("b4/..", "b3"));
});

test("empty listing, stable channel, authentication and error handling", async () => {
  const fetcher = async (_, options) => {
    assert.equal(options.credentials, "omit");
    return Response.json([{tag_name:"b8",prerelease:true},{tag_name:"3.0.0",draft:true}]);
  };
  assert.equal(await checkRelease("1.0.0",fetcher,crypto.subtle), null);
  await assert.rejects(checkRelease("b3", async () => new Response("", {status:403}),crypto.subtle));
  await assert.rejects(checkRelease("b3", async () => Response.json([{tag_name:"b4"}]),crypto.subtle));
});

test("verify signatures with an ephemeral key and reject tampering", async t => {
  const dir = await mkdtemp(join(tmpdir(), "rei-release-test-"));
  t.after(() => rm(dir,{recursive:true,force:true}));
  const {subtle} = crypto;
  const pair = await subtle.generateKey({
    name:"RSA-PSS",modulusLength:2048,publicExponent:new Uint8Array([1,0,1]),hash:"SHA-256",
  },true,["sign","verify"]);
  const pub = Buffer.from(await subtle.exportKey("spki",pair.publicKey)).toString("base64");
  const file = join(dir,"ReiReleases.sys.mjs");
  await writeFile(file,await readFile(new URL("../src/zen/about/ReiReleases.sys.mjs",import.meta.url)));
  await writeFile(join(dir,"ReiReleaseKey.sys.mjs"),'export const RELEASE_KEY = "' + pub + '";');
  const api = await import(pathToFileURL(file));
  const payload = JSON.stringify({product:"rei-windows-x64",version:"b4",bytes:1234,sha256:"a".repeat(64)});
  const signature = Buffer.from(await subtle.sign({name:"RSA-PSS",saltLength:32},pair.privateKey,Buffer.from(payload))).toString("base64");
  const envelope = {payload, signature};
  await assert.rejects(verifyManifest(envelope,"b4",subtle));
  await assert.rejects(api.verifyManifest({...envelope,payload:payload+" "},"b4",subtle));
  await assert.rejects(api.verifyManifest(envelope,"b5",subtle));
  const info = await api.checkRelease("b3",async url => Response.json(new URL(url).origin === "https://api.github.com" ?
    [{tag_name:"b4",prerelease:true},{tag_name:"b2"}] : envelope),subtle);
  assert.equal(info.url,"https://github.com/14vrm/rei-browser/releases/download/b4/rei-b4-setup.exe");
  assertInstaller(info,1234,"a".repeat(64));
  assert.throws(() => assertInstaller(info,1234,"b".repeat(64)));
  assert.throws(() => assertInstaller(info,1235,info.sha256));
});
