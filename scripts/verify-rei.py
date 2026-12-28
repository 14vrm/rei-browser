"""Verify the compiled browser's user-facing version and offline first run."""
import json
import re
import sys
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
from verify_package import check_package

config = json.loads(Path("surfer.json").read_text())
firefox = config["version"]["version"]
display = config["brands"]["release"]["release"]["displayVersion"]
with ZipFile(sys.argv[1]) as package:
    def read(suffix):
        name, = [n for n in package.namelist() if n.partition("/")[2] == suffix]
        return package.read(name)

    check_package(BytesIO(read("omni.ja")), BytesIO(read("browser/omni.ja")), package.namelist(), display)
    assert "rei/rei.exe" in package.namelist()
    assert not any(n.lower().endswith(("/maintenanceservice.exe", "/maintenanceservice_installer.exe"))
                   for n in package.namelist()), "Unexpected elevated updater"
    assert not any(n.lower().endswith("/zen.exe") for n in package.namelist())
    with ZipFile(BytesIO(read("browser/omni.ja"))) as browser:
        actor = "actors/ReiContentHandlerParent.sys.mjs"
        assert browser.namelist().count(actor) == 1, "Missing or duplicate content handler"
        assert browser.read(actor).decode("utf8").replace("\r\n", "\n") == (
            Path("src/rei/common") / actor
        ).read_text(encoding="utf8"), "Packaged parent actor differs from tested source"
        assert "actors/ZenContentHandlerParent.sys.mjs" not in browser.namelist()
        base = "chrome/browser/content/browser/rei/"
        windows = "chrome/browser/content/browser/rei-components/windows/"
        for required in (
            "modules/ReiMemoryManager.sys.mjs",
            "modules/ReiMemoryPolicy.sys.mjs",
            "actors/ReiTabSafetyChild.sys.mjs",
            "modules/rei/settings/ReiSettings.sys.mjs",
            windows + "settings/sections/ReiSettingsPerformance.mjs",
            windows + "rei-settings-window.xhtml",
            "localization/en-US/browser/rei-settings.ftl",
        ):
            assert required in browser.namelist(), required
        for module in ("ReiReleaseKey.sys.mjs", "ReiReleases.sys.mjs"):
            assert browser.read(windows + module).replace(b"\r\n", b"\n") == (
                Path("src/rei/about") / module
            ).read_bytes().replace(b"\r\n", b"\n"), module
        assert any(b"rei.privacy.expireSensitiveGrants" in browser.read(n)
                   for n in browser.namelist() if n.endswith("/SitePermissions.sys.mjs"))
        for file in ("index.html", "style.css", "fuji.svg", "rei.svg"):
            assert browser.read(base + file).replace(b"\r\n", b"\n") == (
                Path("src/rei/welcome/rei") / file
            ).read_bytes().replace(b"\r\n", b"\n"), file
        prefs = next(browser.read(n) for n in browser.namelist() if n.endswith("/firefox-branding.js"))
        assert b'pref("startup.homepage_welcome_url", "resource:///chrome/browser/content/browser/rei/index.html");' in prefs
        assert b'pref("startup.homepage_welcome_url.additional", "");' in prefs
    with ZipFile(BytesIO(read("omni.ja"))) as toolkit:
        assert any(b"rei.privacy.strictInitialized" in toolkit.read(n)
                   for n in toolkit.namelist() if n.endswith("/ContentBlockingPrefs.sys.mjs"))
        assert "moz-src/rei/library/ReiLibrary.mjs" in toolkit.namelist()
        constants = next(toolkit.read(n).decode() for n in toolkit.namelist() if n.endswith("/AppConstants.sys.mjs"))
        assert re.search(r'MOZ_APP_VERSION_DISPLAY:\s*"' + re.escape(display) + '"', constants)
        assert f'ZEN_FIREFOX_VERSION: "{firefox}"' in constants
print("Verified Rei " + display + f", Firefox {firefox} and the offline welcome tab")
