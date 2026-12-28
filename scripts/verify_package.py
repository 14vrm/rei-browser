"""Verify packaged browser resources without launching the application."""
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile


def check_package(toolkit, browser, names, display):
    helpers = {"arti", "rei-tor", "tor", "arti.exe", "rei-tor.exe", "tor.exe"}
    if any(Path(name).name.lower() in helpers for name in names):
        raise ValueError("Unexpected standalone Tor executable")
    with ZipFile(toolkit) as modules:
        constants, = (n for n in modules.namelist() if n.endswith("/AppConstants.sys.mjs"))
        source = modules.read(constants).decode()
        if not re.search(r'MOZ_APP_VERSION_DISPLAY:\s*"' + re.escape(display) + '"', source):
            raise ValueError(f"Expected display version {display}")
    with ZipFile(browser) as chrome:
        tor = chrome.read("chrome/browser/content/browser/rei-components/ReiTorWindow.mjs")
        if not re.search(rb"(?m)^export const TOR_WINDOW_AVAILABLE = false;\r?$", tor):
            raise ValueError("Packaged Tor gate is missing or enabled")
    print(f"Verified display version {display} and disabled Tor window in package")


if __name__ == "__main__":
    resource = Path(sys.argv[1])
    app = resource.parent if resource.name == "Resources" else resource
    config = json.loads(Path("surfer.json").read_text(encoding="utf8"))
    check_package(resource / "omni.ja", resource / "browser/omni.ja",
                  (p.name for p in app.rglob("*") if p.is_file()),
                  config["brands"]["release"]["release"]["displayVersion"])
