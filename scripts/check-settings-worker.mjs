import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const root = process.argv[2] ?? "engine";
const read = name => readFileSync(root + "/" + name, "utf8");
const load = name => vm.runInNewContext(read(name).replace("export var", "var") +
  "\n" + (name.includes("jsesc") ? "jsesc" : "CanonicalJSON"));
const jsesc = load("toolkit/modules/third_party/jsesc/jsesc.mjs");
const CanonicalJSON = load("toolkit/modules/CanonicalJSON.sys.mjs");
const worker = read("services/settings/RemoteSettings.worker.mjs");
const { Agent, escapeRecordValue } = vm.runInNewContext(
  worker.slice(worker.indexOf("function escapeRecordValue"), worker.indexOf("self.onmessage =")) +
  "\n({ Agent, escapeRecordValue })", { CanonicalJSON, jsesc }
);

test("record escaping matches the pinned implementation for every UTF-16 code unit", () => {
  const options = { lowercaseHex: true, json: true };
  for (let i = 0; i <= 65535; i++) {
    const value = "a" + String.fromCharCode(i) + "z";
    assert.equal(escapeRecordValue(value, options), jsesc(value, options));
  }
  for (const value of ["", "http://a/b", "\ud83d\udc4d", "\u00009", "a".repeat(65536)]) {
    assert.equal(escapeRecordValue(value, options), jsesc(value, options));
  }
});

test("worker preserves canonical output, last-write order and tombstones", async () => {
  for (const length of [0, 1, 10, 32768]) {
    const records = Array.from({length}, (_, i) => ({
      id: String((i * 31) % 953),
      deleted: i % 5 === 0,
      seq: i,
      nested: { 'a"b': [true, false, null, -0, "\\", "\u2603", "a\r\n"] },
    }));
    const latest = new Map(records.map(record => [record.id, record]));
    const data = [...latest.keys()].sort().map(id => latest.get(id)).filter(r => !r.deleted);
    const expected = CanonicalJSON.stringify({ data, last_modified: "123" }, jsesc);
    assert.equal(await Agent.canonicalStringify(structuredClone(records), 123), expected);
  }
});
