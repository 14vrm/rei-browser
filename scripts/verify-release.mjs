/* MPL-2.0 */
import { createHash } from "node:crypto";
import { readFile } from "node:fs/promises";
import { verifyManifest, assertInstaller } from "../src/rei/about/ReiReleases.sys.mjs";

const [tag, folder] = process.argv.slice(2);
if (!tag || !folder) throw new Error("Usage: verify-release.mjs TAG DIRECTORY");
const manifest = JSON.parse(await readFile(folder + "/rei-windows.json", "utf8"));
const info = await verifyManifest(manifest, tag, crypto.subtle);
const data = await readFile(folder + "/" + info.name);
assertInstaller(info, data.length, createHash("sha256").update(data).digest("hex"));
console.log("Verified", info.name, info.sha256);
