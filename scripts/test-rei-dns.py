"""Check Rei resolver choices using private temporary logs, without changing OS DNS."""
import argparse
import json
import os
import re
import secrets
import subprocess
import tempfile
import time
from pathlib import Path

REGIONS = ("br", "cn", "de", "in", "ng", "ru", "us")
PROVIDERS = {"Cloudflare": "1.1.1.1", "Google": "8.8.8.8",
             "Quad9": "9.9.9.9", "Comodo": "8.26.56.26"}


def probe(exe, region=None, control=False, strict_port=None):
    with tempfile.TemporaryDirectory() as tmp:
        p = Path(tmp)
        host = secrets.token_hex(16) + ".privacytests3.org"
        prefs = {"zen.welcome-screen.seen": True, "browser.shell.checkDefaultBrowser": False,
                 "browser.aboutwelcome.enabled": False, "browser.startup.page": 0,
                 "startup.homepage_welcome_url": "", "startup.homepage_welcome_url.additional": ""}
        if strict_port:
            prefs.update({"network.trr.mode": 3,
                          "network.trr.uri": f"https://127.0.0.1:{strict_port}/dns-query",
                          "network.trr.request_timeout_mode_trronly_ms": 3000})
        if region:
            prefs["doh-rollout.home-region"] = region.upper()
        if control:
            prefs["network.trr.mode"] = 5
        (p / "user.js").write_text("".join(
            f'user_pref("{k}", {json.dumps(v)});\n' for k, v in prefs.items()))
        page = p / "start.html"
        page.write_text(f'<script>setTimeout(()=>location.href="http://{host}/",20000)</script>')
        env = dict(os.environ, MOZ_LOG="nsHostResolver:5,sync", MOZ_LOG_FILE=str(p / "dns"))
        proc = subprocess.Popen([exe, "-headless", "-no-remote", "-profile", p, page.as_uri()],
                                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            proc.wait(timeout=50 if os.name == "nt" else 38)
            raise RuntimeError("Rei exited before completing DNS probe")
        except subprocess.TimeoutExpired:
            pass
        finally:
            proc.terminate()
            try:
                proc.wait(10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        if os.name == "nt":
            time.sleep(3)  # Child processes may still hold log handles.
        lines = [line for file in p.glob("dns*.moz_log")
                 for line in file.read_text(errors="replace").splitlines() if host in line]
        if any("NativeLookup host:" in line or "Calling getaddrinfo" in line for line in lines):
            return "native lookup observed"
        if any(re.search(r"::CompleteLookup .* 0 resolver=1 ", line) for line in lines):
            return "encrypted resolver"
        if strict_port and any(re.search(r"::CompleteLookup .* [89A-F][0-9A-F]+ resolver=1 ", line)
                               for line in lines):
            return "failed without native lookup"
        return "inconclusive"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("exe", type=Path)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--regions", action="store_true")
    mode.add_argument("--provider", choices=PROVIDERS)
    args = parser.parse_args()
    if args.provider:
        ns = re.findall(r"^nameserver\s+(\S+)", Path("/etc/resolv.conf").read_text(), re.M)
        if ns != [PROVIDERS[args.provider]]:
            parser.error("Run inside an isolated Linux environment with the requested resolver")
    if probe(args.exe, control=True) != "native lookup observed":
        raise SystemExit("Native DNS control failed")
    failed = False
    for country in REGIONS if args.regions else ["aq" if args.provider else None]:
        result = probe(args.exe, country)
        label = args.provider or country or "default"
        if result == "inconclusive":
            print(label, "inconclusive, repeating once with a fresh profile", flush=True)
            result = probe(args.exe, country)
        print(label, result, flush=True)
        failed |= result != "encrypted resolver"
    raise SystemExit(int(failed))
