"""MPL-2.0. Select the test trust anchors only for the Windows reimar channel."""
import ssl
import sys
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
        (" MOZ_APPUPDATE_HOST=updates.rei.invalid", "127.0.0.1:48973", 1),
    ]:
        if config.count(key) != count:
            raise ValueError(f"Unexpected Surfer configuration for {key}")
        config = config.replace(key, key.split("=")[0] + "=" + value)
    path.write_text(config + "\nac_add_options --enable-updater\n")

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


def verify(executable):
    binary = executable.read_bytes()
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
        verify(Path(sys.argv[1]))
