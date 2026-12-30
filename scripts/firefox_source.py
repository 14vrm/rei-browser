"""Track stable Firefox releases without changing Rei's product version."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
LOCK = "build/firefox-source.json"
STABLE = "https://product-details.mozilla.org/1.0/firefox_versions.json"
ADVISORIES = "https://www.mozilla.org/en-US/security/known-vulnerabilities/firefox/"
ARCHIVE = "https://archive.mozilla.org/pub/firefox/releases/"


def version(value):
    if not isinstance(value, str) or not re.fullmatch(r"[1-9][0-9]{0,3}\.[0-9]{1,3}(?:\.[0-9]{1,3})?", value):
        raise ValueError("Expected a stable Firefox version")
    numbers = tuple(map(int, value.split(".")))
    return numbers + (0,) * (3-len(numbers))


def fetch(url):
    with urlopen(url, timeout=60) as response:
        if not response.geturl().startswith("https://"):
            raise ValueError("Refusing an insecure redirect")
        return response.read().decode("utf8")


def advisory_versions(html):
    matches = re.findall(r"Fixed in Firefox\s+([0-9]+(?:\.[0-9]+){0,2})(?=\s*<)", html)
    if not matches:
        raise ValueError("Mozilla advisory format changed")
    return [s if "." in s else s+".0" for s in matches]


def digest_for(release):
    version(release)
    manifest = fetch(ARCHIVE + release + "/SHA512SUMS")
    target = f"source/firefox-{release}.source.tar.xz"
    matches = [row.split()[0] for row in manifest.splitlines() if row.split()[1:] == [target]]
    if len(matches) != 1 or not re.fullmatch("[0-9a-f]{128}", matches[0]):
        raise ValueError("Missing or ambiguous source checksum")
    return matches[0]


def write(path, data):
    path.write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")


def check(root):
    config = json.loads((root/"surfer.json").read_text(encoding="utf8"))
    pin = json.loads((root/LOCK).read_text(encoding="utf8"))
    current = config["version"]["version"]
    version(current)
    if pin["version"] != current or not re.fullmatch("[0-9a-f]{128}", pin["sha512"]):
        raise ValueError("Firefox source lock does not match surfer.json")
    for name in ("README.md", "src/rei/welcome/rei/index.html"):
        if ("Firefox "+current+".") not in (root/name).read_text(encoding="utf8"):
            raise ValueError(f"Firefox version mismatch in {name}")
    return config, pin


def propose(root, release, sha):
    config, pin = check(root)
    old = pin["version"]
    if version(release) <= version(old) or not re.fullmatch("[0-9a-f]{128}", sha):
        raise ValueError("Refusing a downgrade, unchanged version or invalid checksum")
    config["version"].update(version=release, candidate=release, candidateBuild=1)
    for name in ("README.md", "src/rei/welcome/rei/index.html"):
        path = root/name
        path.write_text(path.read_text(encoding="utf8").replace("Firefox "+old+".", "Firefox "+release+"."), encoding="utf8")
    write(root/"surfer.json", config)
    write(root/LOCK, dict(version=release, sha512=sha))
    check(root)


def hash_file(path):
    digest = hashlib.sha512()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def download(root, pin):
    release = pin["version"]
    version(release)
    filename = f"firefox-{release}.source.tar.xz"
    path = root/".surfer"/"engine"/filename
    if not path.exists():
        import shutil
        import tempfile
        path.parent.mkdir(exist_ok=True,parents=True)
        with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
            part = Path(tmp)/filename
            with urlopen(ARCHIVE+release+"/source/"+filename, timeout=120) as response, part.open("wb") as f:
                if not response.geturl().startswith("https://"):
                    raise ValueError("Refusing an insecure redirect")
                shutil.copyfileobj(response, f, 1024*1024)
            if hash_file(part) != pin["sha512"]:
                raise ValueError("Firefox download checksum mismatch")
            part.replace(path)
    elif hash_file(path) != pin["sha512"]:
        raise ValueError("Cached Firefox source checksum mismatch")
    print("Verified Firefox", release, "source SHA-512")


def advisory_report(index, current, latest, fetch_page=fetch):
    blocks = re.split(r"Fixed in Firefox\s+([0-9]+(?:\.[0-9]+){0,2})(?=\s*<)", index)
    records = []
    for fixed, body in zip(blocks[1::2], blocks[2::2]):
        fixed = fixed if "." in fixed else fixed + ".0"
        if version(fixed) < version(current) and records:
            continue
        for advisory in dict.fromkeys(re.findall(r'/advisories/(mfsa\d{4}-\d+)/', body)):
            page = fetch_page("https://www.mozilla.org/en-US/security/advisories/" + advisory + "/")
            date = re.search(r"Announced</dt>\s*<dd>([^<]+)", page)
            impact = re.search(r'class="level (critical|high|moderate|low)"', page)
            if not date or not impact:
                raise ValueError("Unrecognized Mozilla advisory " + advisory)
            records.append(dict(id=advisory, fixed=fixed, date=date[1], severity=impact[1],
                                review=version(fixed) > version(current),
                                issues=re.findall(r'>(CVE-\d{4}-\d+:[^<]+)</a>', page)))
    if not records:
        raise ValueError("No Firefox security advisories parsed")
    return dict(pinned=current, stable=latest, update=version(latest) > version(current),
                advisories=records)


def main():
    args = argparse.ArgumentParser()
    args.add_argument("command", choices=["check","download","update"])
    command = args.parse_args().command
    _, pin = check(ROOT)
    if command == "download":
        download(ROOT,pin)
    elif command == "update":
        latest = json.loads(fetch(STABLE))["LATEST_FIREFOX_VERSION"]
        current = version(pin["version"])
        target = version(latest)
        if target < current:
            raise ValueError("Unexpected rollback in Mozilla metadata")
        security = None
        try:
            index = fetch(ADVISORIES)
            security = max(map(version, advisory_versions(index)))
            report = advisory_report(index, pin["version"], latest)
            write(Path("firefox-advisories.json"), report)
            if os.environ.get("GITHUB_STEP_SUMMARY"):
                with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf8") as summary:
                    print("Pinned Firefox", pin["version"], "Stable", latest, file=summary)
                    for item in report["advisories"]:
                        print("-", item["id"], item["severity"], item["fixed"],
                              "review required" if item["review"] else "at or below pin", file=summary)
        except (OSError, ValueError) as error:
            print("::warning::Could not classify the release.", type(error).__name__)
        if security and security > target:
            raise ValueError("A security fix is listed ahead of stable. Check Mozilla release availability.")
        changed = target > current
        if changed:
            propose(ROOT, latest, digest_for(latest))
        kind = "security" if security and security > current else "stable"
        print("Pinned",pin["version"],"Latest",latest,"Update",changed,"Classification",kind)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf8") as out:
                print(f"version={latest}\nchanged={str(changed).lower()}\nkind={kind}",file=out)
        if security is None and not changed:
            raise ValueError("Advisory check incomplete")


if __name__ == "__main__":
    main()
