"""MPL-2.0. Inventory pinned project inputs and checksum candidate artifacts."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone


def sha(path):
    with path.open("rb") as handle:
        h = hashlib.sha256()
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(block)
        return h.hexdigest()


def inventory():
    components = []
    def add(name, version, source, license_name=None):
        item = dict(type="library", name=name, version=version,
                    properties=[dict(name="rei:source", value=source)])
        if isinstance(license_name, str):
            item["licenses"] = [{"license": {"name": license_name}}]
        components.append(item)
    for path, item in json.loads(Path("package-lock.json").read_text())["packages"].items():
        if path and item.get("version"):
            add(item.get("name", path.split("node_modules/")[-1]), item["version"],
                path, item.get("license"))
    for line in Path("requirements.txt").read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            name, version = line.split("==", 1)
            add(name, version, "requirements.txt")
    import tomllib
    for lock in ("src/ipc/rei_arti/Cargo.lock", "tools/ffprefs/Cargo.lock"):
        for item in tomllib.loads(Path(lock).read_text())["package"]:
            add(item["name"], item["version"], lock)
    add("Firefox", json.loads(Path("build/firefox-source.json").read_text())["version"],
        "build/firefox-source.json", "MPL-2.0")
    return dict(bomFormat="CycloneDX", specVersion="1.5", version=1, components=components)


def record():
    config = json.loads(Path("surfer.json").read_text())
    files = ["build/firefox-source.json", "package-lock.json", "requirements.txt",
             "src/ipc/rei_arti/Cargo.lock", "tools/ffprefs/Cargo.lock", "rust-toolchain.toml"]
    versions = {}
    for tool in ("clang", "rustc", "cargo", "node"):
        try:
            versions[tool] = subprocess.check_output([tool, "--version"], text=True).splitlines()[0]
        except (OSError, subprocess.SubprocessError):
            versions[tool] = None
    return dict(rei=config["brands"]["release"]["release"]["displayVersion"],
                firefox=config["version"]["version"], revision=os.environ["GITHUB_SHA"],
                date=datetime.now(timezone.utc).isoformat(), runnerTools=versions,
                inputs={f: sha(Path(f)) for f in files}, signing="development, no production signing",
                config={k: os.getenv(k) for k in ("SURFER_PLATFORM","SURFER_COMPAT",
                        "REI_LTO","REI_BUILD_PROFILE","CARGO_INCREMENTAL","REI_CACHE","REI_PGO")})


if __name__ == "__main__":
    if sys.argv[1] == "record":
        Path("build-info.json").write_text(json.dumps(record(), indent=2))
    elif sys.argv[1] == "collect":
        root = Path(sys.argv[2])
        files = sorted(f for f in root.rglob("*") if f.is_file())
        if not files:
            raise SystemExit("Empty candidate")
        for f in files:
            if f.name == "build-info.json":
                data = json.loads(f.read_text())
                if data["revision"] != os.environ["GITHUB_SHA"] or data["rei"] != "b8":
                    raise SystemExit("Unexpected build identity")
        Path("inputs.cdx.json").write_text(json.dumps(inventory(), indent=2))
        Path("SHA256SUMS").write_text("".join(f"{sha(f)}  {f.as_posix()}\n" for f in files))
    else:
        raise SystemExit("Use record or collect")
