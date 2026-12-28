"""Check or stage the offline Arti experiment in a disposable imported Gecko tree."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import tomllib

ROOT = Path(__file__).resolve().parents[1]
CRATE = Path("ipc/rei_arti")
PATCH = ROOT / "build/arti/utility.patch"
LOCK_PATCH = ROOT / "build/arti/dependencies.patch"
LOCK_HASH = "a133b4ca7e0d85d3f1a77e4885b9f459d963326688720d17b9a6ec5e90658dd7"


def verify_lock(tree):
    contents = (tree / "Cargo.lock").read_text(encoding="utf8").encode()
    if hashlib.sha256(contents).hexdigest() != LOCK_HASH:
        raise ValueError("Gecko Cargo resolution changed. Review and repin before building.")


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
    apply = ["git", "apply", "--whitespace=error", str(PATCH), str(LOCK_PATCH)]
    # A parent Git worktree can silently skip paths in an untracked engine.
    # Check the actual patched files in a clean temporary directory instead.
    with tempfile.TemporaryDirectory() as temp:
        trial = Path(temp)
        for patch in (PATCH, LOCK_PATCH):
            for line in patch.read_text(encoding="utf8").splitlines():
                if not line.startswith("--- a/"):
                    continue
                relative = Path(line[6:])
                if relative.is_absolute() or relative.drive or ".." in relative.parts:
                    raise ValueError("Unsafe patch path")
                (trial / relative).parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(tree / relative, trial / relative)
        subprocess.run(apply, cwd=trial, check=True)
        verify_lock(trial)
        if "REI_ARTI," not in (trial / "ipc/glue/UtilityProcessSandboxing.h").read_text():
            raise ValueError("Utility patch was not applied")
    if not stage:
        return
    # Intentionally separate from normal build/packaging until independent review.
    if not (tree / "mach").is_file() or tree == ROOT:
        raise ValueError("Staging requires a disposable imported engine")
    for rel in ("Cargo.toml", "src/lib.rs"):
        if (tree / CRATE / rel).read_text(encoding="utf8") != (manifest / rel).read_text(encoding="utf8"):
            raise ValueError("Reimport Rei before staging Arti")
    if (tree / ".git").exists():
        dirty = subprocess.check_output(
            ["git", "status", "--porcelain", "--", "third_party/rust", ".cargo"], cwd=tree
        )
        if dirty:
            raise ValueError("Use a disposable engine with clean vendor directories")
    subprocess.run(apply, cwd=tree, check=True)
    verify_lock(tree)
    # The imported tree already contains Rei browser and utility patches.
    # Permit those edits, keeping Mozilla's license and duplication checks.
    subprocess.run([sys.executable, "mach", "vendor", "rust", "--ignore-modified"],
                   cwd=tree, check=True)
    verify_lock(tree)
    resolved = registry(tree / "Cargo.lock")
    if sqlite != {p for p in resolved if p[0] == "libsqlite3-sys"}:
        raise ValueError("Arti changed the Gecko SQLite provider")
    required = {p for p in locks if p[0] in ("arti-client", "tor-rtcompat", "tokio")}
    if len(required) != 3 or not required.issubset(resolved):
        raise ValueError("Arti and Gecko dependency pins disagree")
    subprocess.run(["cargo", "metadata", "--locked", "--offline", "--format-version", "1"],
                   cwd=tree, check=True, stdout=subprocess.DEVNULL)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("engine", type=Path)
    parser.add_argument("--stage", action="store_true", help="modify a disposable engine and re-vendor")
    args = parser.parse_args()
    check(args.engine.resolve(), args.stage)
