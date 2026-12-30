// MPL-2.0
import test from "node:test";
import assert from "node:assert/strict";
import { reiVerifiedUpdate } from "../tools/native-mar/metadata.mjs";

test("Rei update metadata is authenticated before conversion to native XML", async () => {
  const { subtle } = crypto;
  const pair = await subtle.generateKey({ name: "RSA-PSS", modulusLength: 2048,
    publicExponent: new Uint8Array([1,0,1]), hash: "SHA-256" }, true, ["sign","verify"]);
  const key = Buffer.from(await subtle.exportKey("spki",pair.publicKey)).toString("base64");
  const info = {schema:1, product:"rei", target:"WINNT_x86_64-msvc-x64", channel:"reimar",
    format:"complete", version:"1.28b8", build:"20261229213825", issued:100, expires:500,
    bytes:1024, sha512:"c".repeat(128)};
  async function sign(fields) {
    const payload = JSON.stringify({...info,...fields});
    const sig = await subtle.sign({name:"RSA-PSS",saltLength:32},pair.privateKey,new TextEncoder().encode(payload));
    return JSON.stringify({payload,signature:Buffer.from(sig).toString("base64")});
  }
  const verify = (raw,current="20261229213824") => reiVerifiedUpdate(raw,key,subtle,current,200);
  const valid = await sign({});
  assert.match(await verify(valid), /hashValue="c{128}"/);
  assert.equal(await verify(valid,info.build),"<updates/>");
  for (const bad of ["", "{}", valid.replace("1024","2048"), valid.repeat(20)]) {
    await assert.rejects(verify(bad));
  }
  for (const change of [{schema:2},{channel:"release"},{product:"firefox"},{target:"Linux"},
    {target:"WINNT_arm64-msvc"},{format:"partial"},{expires:200},{issued:300},{expires:86400200},
    {version:"1.28b7"},{build:"20261229213823"},{build:"<update/>"},{bytes:0},{bytes:1.1},
    {sha512:"a".repeat(127)}]) {
    await assert.rejects(verify(await sign(change)), /Incompatible/);
  }
});
