/* MPL-2.0 */
import { RELEASE_KEY } from "./ReiReleaseKey.sys.mjs";

const repo = "14vrm/rei-browser";
const maxInstaller = 512 * 1024 * 1024;
const decode = value => Uint8Array.from(atob(value), ch => ch.charCodeAt(0));

function versionParts(tag) {
  if (/^b[1-9][0-9]{0,5}$/.test(tag)) {
    return [0, Number(tag.slice(1))];
  }
  if (/^[1-9]\d{0,4}\.\d{1,5}\.\d{1,5}$/.test(tag)) {
    return [1, ...tag.split(".").map(Number)];
  }
  throw new Error("Unsupported Rei version");
}

export function compareVersions(a, b) {
  const left = versionParts(a);
  const right = versionParts(b);
  for (let i = 0; i < left.length; i++) {
    if (left[i] !== right[i]) {
      return left[i] - right[i];
    }
  }
  return 0;
}

export async function verifyManifest(envelope, tag, subtle) {
  const { payload, signature } = envelope;
  if (typeof payload !== "string" || typeof signature !== "string") {
    throw new Error("Invalid release envelope");
  }
  const key = await subtle.importKey("spki", decode(RELEASE_KEY),
    { name: "RSA-PSS", hash: "SHA-256" }, false, ["verify"]);
  if (!(await subtle.verify({ name: "RSA-PSS", saltLength: 32 }, key,
    decode(signature), new TextEncoder().encode(payload)))) {
    throw new Error("Invalid signature");
  }
  const info = JSON.parse(payload);
  versionParts(tag);
  if (info.product !== "rei-windows-x64" || info.version !== tag ||
      !Number.isSafeInteger(info.bytes) || info.bytes < 1 ||
      info.bytes > maxInstaller || !/^[a-f0-9]{64}$/.test(info.sha256)) {
    throw new Error("Unexpected release metadata");
  }
  const name = `rei-${tag}-setup.exe`;
  return Object.freeze({ name, version: tag, bytes: info.bytes, sha256: info.sha256,
    url: `https://github.com/${repo}/releases/download/${tag}/${name}` });
}

async function getJSON(fetcher, url, limit, signal) {
  const response = await fetcher(url, {
    credentials: "omit", cache: "no-store", referrerPolicy: "no-referrer", signal,
  });
  if (!response.ok) {
    throw new Error("Release service unavailable");
  }
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let text = "";
  try {
    while (true) {
      const { value, done } = await reader.read();
      if (done) {
        return JSON.parse(text + decoder.decode());
      }
      limit -= value.byteLength;
      if (limit < 0) {
        throw new Error("Release response too large");
      }
      text += decoder.decode(value, { stream: true });
    }
  } finally {
    await reader.cancel();
  }
}

export async function checkRelease(current, fetcher, subtle, signal) {
  versionParts(current);
  const releases = await getJSON(fetcher,
    `https://api.github.com/repos/${repo}/releases?per_page=30`, 2097152, signal);
  let tag = current;
  for (const release of releases) {
    if (release.draft || (release.prerelease && !current.startsWith("b"))) {
      continue;
    }
    try {
      if (compareVersions(release.tag_name, tag) > 0) {
        tag = release.tag_name;
      }
    } catch {
      // Ignore unrelated tags. Never use API-supplied download URLs.
    }
  }
  if (tag === current) {
    return null;
  }
  const envelope = await getJSON(fetcher,
    `https://github.com/${repo}/releases/download/${tag}/rei-windows.json`, 8192, signal);
  return verifyManifest(envelope, tag, subtle);
}

export function assertInstaller(info, size, hash) {
  if (info.bytes !== size || info.sha256 !== hash) {
    throw new Error("Installer verification failed");
  }
}
