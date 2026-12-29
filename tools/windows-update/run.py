"""Compile, sign and exercise an isolated pair of Rei b8 applications on Windows."""
import argparse
import os
from pathlib import Path
import socket
import subprocess
import sys
import uuid

HERE = Path(__file__).resolve().parent


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("base_zip", "dictionary_xpi", "extension_xpi"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    run = "run-" + uuid.uuid4().hex
    root = Path(os.environ["LOCALAPPDATA"]) / "ReiB8Lab" / run
    print(root, flush=True)
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])
    try:
        subprocess.run(["pwsh", "-NoProfile", "-File", HERE / "build.ps1", run,
                        args.base_zip.resolve(strict=True), port], check=True)
        with (root / "server.log").open("w") as log:
            server = subprocess.Popen([sys.executable, HERE / "fixture.py", root, port],
                                      stdout=log, stderr=subprocess.STDOUT)
            try:
                import time
                for _ in range(150):
                    if server.poll() is not None:
                        raise RuntimeError("HTTPS fixture failed, see server.log")
                    if "ready" in (root / "server.log").read_text():
                        break
                    time.sleep(.1)
                else:
                    raise TimeoutError("HTTPS fixture did not start")
                with (root / "test.log").open("w", encoding="utf8") as output:
                    subprocess.run([sys.executable, "-X", "utf8", HERE / "accept.py", root,
                                    args.dictionary_xpi, args.extension_xpi],
                                   stdout=output, stderr=subprocess.STDOUT, check=True)
            finally:
                server.terminate()
                server.wait(10)
        requests = (root / "server.log").read_text()
        if "metadata /complete.zip" in requests or "current /complete.zip" in requests:
            raise RuntimeError("Unexpected package request")
        print((root / "test.log").read_text(encoding="utf8").splitlines()[-1])
    finally:
        (root / "transport.pem").unlink(missing_ok=True)


if __name__ == "__main__":
    main()
