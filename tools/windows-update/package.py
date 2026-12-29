"""Assemble two x64 Rei applications using a fixed, verified Gecko runtime."""
from datetime import datetime, timezone, timedelta
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import json
import os
import subprocess
import sys

SOURCE = Path(__file__).resolve().parent
BASE = "9df0617fcfbb662251470ed38c7caf117e4fc97b73f5450997b614a2eedd324e"
CSC = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"


def customize(folder, build):
    ini = folder / "application.ini"
    data = ini.read_text().replace("1.28b7", "1.28b8").replace("20261229135323", build)
    data = data[data.index("[App]"):].replace("Profile=zen", "Profile=ReiB8Lab")
    ini.write_text(data, encoding="ascii")
    (folder / "browser/application.ini").write_text(data, encoding="ascii")
    for path in [folder / "omni.ja", folder / "browser/omni.ja"]:
        with ZipFile(path) as src, ZipFile(path.with_suffix(".tmp"), "w", ZIP_DEFLATED) as dst:
            for name in src.namelist():
                data = src.read(name)
                if name == "modules/AppConstants.sys.mjs":
                    data = data.replace(b'"1.28b7"', b'"1.28b8"').replace(b'"b7"', b'"b8"')
                if name == "chrome/browser/content/browser/browser-init.js":
                    point = b'Services.obs.notifyObservers(window, "browser-delayed-startup-finished");'
                    if data.count(point) != 1:
                        raise ValueError("Unknown startup hook")
                    data = data.replace(point, point + b"\n" + (SOURCE / "lab-ui.js").read_bytes())
                dst.writestr(name, data)
        path.with_suffix(".tmp").replace(path)


def build(root, base, config):
    if sha256(base.read_bytes()).hexdigest() != BASE:
        raise ValueError("Expected Windows x64 ThinLTO input e71c41c")
    now = datetime.now(timezone.utc)
    for i in range(2):
        stamp = (now + timedelta(seconds=i)).strftime("%Y%m%d%H%M%S")
        with ZipFile(base) as archive:
            archive.extractall(root)
        folder = root / "rei"
        customize(folder, stamp)
        constants = dict(config, Id=stamp, Run=root.name)
        source = "class Config {\n" + "".join(
            f"public const string {key} = {json.dumps(value)};\n" for key, value in constants.items()
        ) + "}\n"
        cs = root / "Config.cs"
        cs.write_text(source)
        subprocess.run([CSC, "/nologo", "/platform:x64", "/optimize+", "/target:winexe",
                        "/r:System.IO.Compression.dll", "/r:System.IO.Compression.FileSystem.dll",
                        "/out:" + str(folder / "ReiB8.exe"), SOURCE / "ReiB8.cs", cs], check=True)
        with ZipFile(root / (stamp + ".zip"), "w", ZIP_DEFLATED, compresslevel=1) as out:
            for file in sorted(folder.rglob("*")):
                if file.is_file():
                    out.write(file, file.relative_to(folder).as_posix())
        folder.rename(root / (stamp if i == 0 else "reference"))
        (root / ("current" if i == 0 else "target")).write_text(stamp, encoding="ascii")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]), json.loads(sys.stdin.readline()))
