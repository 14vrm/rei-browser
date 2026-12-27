import { readFileSync } from "node:fs";
import assert from "node:assert/strict";
import vm from "node:vm";
import test from "node:test";

const source = readFileSync(process.argv[2] ??
  "engine/toolkit/components/url-classifier/UrlClassifierRemoteSettingsService.sys.mjs", "utf8");

async function exercise(fail, binary) {
  let active = 0, peak = 0;
  const events = [], downloaded = [];
  const records = Array.from("abcdefg", Name => ({ Name, Version: 2, attachment: {} }));
  const client = {
    on() {},
    get: async () => records,
    attachments: {
      async downloadAsBytes({ Name }) {
        downloaded.push(Name);
        peak = Math.max(peak, ++active);
        await new Promise(resolve => setTimeout(resolve, 110 - Name.charCodeAt(0)));
        active--;
        if (Name === fail) throw new Error("invalid attachment");
        if (Name === "b" && binary) return binary;
        return new TextEncoder().encode(Name + "\n");
      },
    },
  };
  const context = {
    ChromeUtils: {
      defineESModuleGetters(obj) { obj.RemoteSettings = () => client; },
      generateQI() {},
    },
    Components: { ID() {} }, Ci: {}, Cr: { NS_OK: 0, NS_ERROR_FAILURE: 1 },
    Cc: { "@mozilla.org/io/string-input-stream;1": {
      createInstance: () => ({ setByteStringData(data) { this.data = data; } }),
    } },
  };
  const service = vm.runInNewContext(source.replaceAll("export ", "") +
    "\nnew UrlClassifierRemoteSettingsService()", context);
  await service._getLists("a;a:1\nb;\nc;\nd;\ne;\nf;\ng;a:2\nunknown;", {
    onStartRequest() { events.push("start"); },
    onDataAvailable(_, stream) { events.push(stream.data); },
    onStopRequest(_, status) { events.push(status); },
  });
  return { events, peak, downloaded };
}

test("tracker list downloads stay bounded and preserve order, versions and deletions", async () => {
  const { events, peak, downloaded } = await exercise();
  assert.equal(peak, 4);
  assert.equal(downloaded.join(""), "abcdef");
  assert.deepEqual(events, ["start", "n:21600\ni:a\nad:1\na\ni:b\nb\ni:c\nc\ni:d\nd\ni:e\ne\ni:f\nf\n", 0]);
});

test("a failed attachment never delivers partial tracking tables", async () => {
  for (const failed of ["b", "f"]) {
    assert.deepEqual((await exercise(failed)).events, ["start", 1]);
  }
});

test("binary updates preserve every octet across chunk boundaries", async () => {
  for (const length of [8191, 8192, 8193, 65539]) {
    const bytes = Uint8Array.from({ length }, (_, i) => i % 256);
    const { events } = await exercise(null, bytes.buffer);
    assert.equal(events[1], "n:21600\ni:a\nad:1\na\ni:b\n" +
      Buffer.from(bytes).toString("latin1") + "i:c\nc\ni:d\nd\ni:e\ne\ni:f\nf\n");
  }
});
