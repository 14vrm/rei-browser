"""MPL-2.0. Select the test trust anchors only for the Windows reimar channel."""
import ssl
import sys
from configparser import ConfigParser
from pathlib import Path

UPDATER = Path("engine/toolkit/mozapps/update/updater")
CERTS = {
    name: ssl.PEM_cert_to_DER_cert(Path(__file__).with_name(name + ".pem").read_text())
    for name in ("primary", "secondary")
}


def configure():
    # Keep Surfer's release branding, but separate the update channel and URL.
    path = Path("engine/mozconfig")
    config = path.read_text()
    for key, value, count in [
        ("--enable-update-channel=release", "reimar", 1),
        (" ACCEPTED_MAR_CHANNEL_IDS=release", "reimar", 2),
        (" MAR_CHANNEL_ID=release", "reimar", 1),
    ]:
        if config.count(key) != count:
            raise ValueError(f"Unexpected Surfer configuration for {key}")
        config = config.replace(key, key.split("=")[0] + "=" + value)
    path.write_text(config + "\nac_add_options --enable-updater\n")

    # Firefox 162 reads CONFIG["MOZ_APPUPDATE_HOST"], not the environment
    # export. Bind the URL before both application.ini and its header are built.
    template = Path("engine/build/application.ini.in")
    ini = template.read_text()
    host = "URL=https://@MOZ_APPUPDATE_HOST@/"
    if ini.count(host) != 1:
        raise ValueError("Unexpected application update URL template")
    template.write_text(ini.replace(host, "URL=https://127.0.0.1:48973/"))

    build = UPDATER / "moz.build"
    text = build.read_text()
    match = 'if CONFIG["MOZ_UPDATE_CHANNEL"] in ("beta", "release", "esr"):'
    if text.count(match) != 1:
        raise ValueError("Review upstream certificate selection")
    for slot, der in CERTS.items():
        (UPDATER / f"rei_{slot}.der").write_bytes(der)
    branch = '''if CONFIG["MOZ_UPDATE_CHANNEL"] == "reimar":
    primary_cert.inputs += ["rei_primary.der"]
    secondary_cert.inputs += ["rei_secondary.der"]
'''
    build.write_text(text.replace(match, branch + "el" + match))


def verify(app, build_id):
    ini = ConfigParser(interpolation=None)
    for name in ("application.ini", "update-settings.ini"):
        with (app / name).open(encoding="utf-8-sig") as stream:
            ini.read_file(stream)
    for section, key, expected in [
        ("App", "BuildID", build_id),
        ("App", "Version", "1.28b8"),
        ("Gecko", "MaxVersion", "162.0.2"),
        ("Settings", "ACCEPTED_MAR_CHANNEL_IDS", "reimar"),
        ("AppUpdate", "URL", "https://127.0.0.1:48973/updates/browser/%BUILD_TARGET%/%CHANNEL%/update.xml"),
    ]:
        actual = ini.get(section, key, fallback=None)
        print(f"{section}.{key} = {actual!r}", flush=True)
        if actual != expected:
            raise ValueError(f"{section}.{key}: expected {expected!r}, found {actual!r}")

    prefs = (app / "defaults/pref/channel-prefs.js").read_text()
    if 'pref("app.update.channel", "reimar");' not in prefs.splitlines():
        raise ValueError(f"Expected reimar channel in channel-prefs.js: {prefs}")
    binary = (app / "updater.exe").read_bytes()
    embedded = {p.name for p in UPDATER.glob("*.der") if p.read_bytes() in binary}
    if embedded != {"rei_primary.der", "rei_secondary.der"}:
        raise ValueError(f"Unexpected updater certificates: {embedded}")
    for der in CERTS.values():
        if der not in binary:
            raise ValueError("Missing test certificate in packaged updater")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        configure()
    else:
        verify(Path(sys.argv[1]), sys.argv[2])
