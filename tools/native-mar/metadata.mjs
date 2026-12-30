// MPL-2.0. Inlined only in the isolated Windows reimar build.
async function reiVerifiedUpdate(raw, publicKey, subtle, current, now) {
  const decode = value => Uint8Array.from(atob(value), c => c.charCodeAt(0));
  if (typeof raw !== "string" || raw.length > 8192) {
    throw new Error("Invalid Rei envelope");
  }
  const { payload, signature } = JSON.parse(raw);
  if (typeof payload !== "string" || typeof signature !== "string") {
    throw new Error("Missing Rei signature");
  }
  const key = await subtle.importKey("spki", decode(publicKey),
    { name: "RSA-PSS", hash: "SHA-256" }, false, ["verify"]);
  if (!await subtle.verify({ name: "RSA-PSS", saltLength: 32 }, key,
    decode(signature), new TextEncoder().encode(payload))) {
    throw new Error("Invalid Rei signature");
  }
  const m = JSON.parse(payload);
  if (m.schema !== 1 || m.product !== "rei" || m.channel !== "reimar" ||
      m.target !== "WINNT_x86_64-msvc-x64" || m.format !== "complete" ||
      m.version !== "1.28b8" || typeof m.build !== "string" ||
      !/^\d{14}$/.test(m.build) || !/^\d{14}$/.test(current) || m.build < current ||
      !Number.isSafeInteger(m.issued) || !Number.isSafeInteger(m.expires) ||
      m.issued > now || now >= m.expires || m.expires - m.issued > 86400000 ||
      !Number.isSafeInteger(m.bytes) || m.bytes < 1 || m.bytes > 536870912 ||
      typeof m.sha512 !== "string" || !/^[a-f0-9]{128}$/.test(m.sha512)) {
    throw new Error("Incompatible or stale Rei metadata");
  }
  if (m.build === current) {
    return "<updates/>";
  }
  // No untrusted URLs, arbitrary XML, or remote actions enter Gecko.
  return '<updates><update type="minor" displayVersion="b8" appVersion="1.28b8" buildID="' +
    m.build + '" name="Rei b8"><patch type="complete" URL="https://127.0.0.1:48973/complete.mar" ' +
    'hashFunction="SHA512" hashValue="' + m.sha512 + '" size="' + m.bytes + '"/></update></updates>';
}
export { reiVerifiedUpdate };
