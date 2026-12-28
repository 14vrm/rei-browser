"""Check or stage the offline Arti experiment in a disposable imported Gecko tree."""
import argparse
from pathlib import Path
import subprocess
import sys
import tomllib

ROOT = Path(__file__).resolve().parents[1]
PATCH = ROOT / "build/arti/utility.patch"
CRATE = Path("ipc/rei_arti")


def registry(lock):
    packages = tomllib.loads(lock.read_text(encoding="utf8"))["package"]
    return {(p["name"], p["version"], p.get("checksum")) for p in packages
            if p.get("source", "").startswith("registry+")}


def check(tree, stage=False):
    if not (tree / "ipc/glue/PUtilityProcess.ipdl").is_file():
        raise ValueError("Expected a Firefox source tree")
    manifest = ROOT / "src" / CRATE
    locks = registry(manifest / "Cargo.lock")
    if not all(digest and len(digest) == 64 for _, _, digest in locks):
        raise ValueError("Missing Cargo checksums")
    baseline = registry(tree / "Cargo.lock")
    # The Rust-only harness can use a current bundled SQLite. Gecko owns
    # the one native SQLite provider in integrated builds.
    sqlite = {p for p in baseline if p[0] == "libsqlite3-sys"}
    if len(sqlite) != 1:
        raise ValueError("Expected exactly one Gecko SQLite provider")
    apply = ["git", "apply", "--whitespace=error", str(PATCH)]
    subprocess.run([*apply, "--check"], cwd=tree, check=True)
    if not stage:
        return
    # Intentionally separate from normal build/packaging until independent review.
    if not (tree / "mach").is_file() or tree == ROOT:
        raise ValueError("Staging requires a disposable imported engine")
    for rel in ("Cargo.toml", "src/lib.rs"):
        if (tree / CRATE / rel).read_text(encoding="utf8") != (manifest / rel).read_text(encoding="utf8"):
            raise ValueError("Reimport Rei before staging Arti")
    subprocess.run(apply, cwd=tree, check=True)
    # Use Mozilla's license, duplication and vendoring checks. Do not bypass them.
    subprocess.run([sys.executable, "mach", "vendor", "rust"], cwd=tree, check=True)
    resolved = registry(tree / "Cargo.lock")
    if sqlite != {p for p in resolved if p[0] == "libsqlite3-sys"}:
        raise ValueError("Arti changed the Gecko SQLite provider")
    unexpected = resolved - baseline - locks
    if unexpected or not locks.intersection(resolved).issuperset(
        p for p in locks if p[0] in ("arti-client", "tor-rtcompat", "tokio")
    ):
        raise ValueError(f"Review the Gecko resolution before building. Unpinned crates: {sorted(unexpected)}")
    subprocess.run(["cargo", "metadata", "--locked", "--offline", "--format-version", "1"],
                   cwd=tree, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("--stage", action="store_true", help="modify a disposable engine and re-vendor")
    args = parser.parse_args()
    check(args.engine.resolve(), args.stage)
