"""Loopback-only HTTPS origin. No system certificate store or public endpoints."""
import hashlib
import http.server
import json
import shutil
import ssl
import sys
from pathlib import Path


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def serve(root, port):
    good = root / ((root / "target").read_text() + ".zip")
    bad = root / "corrupt.zip"
    shutil.copyfile(good, bad)
    with bad.open("r+b") as f:
        offset = good.stat().st_size // 2
        f.seek(offset)
        value = f.read(1)[0]
        f.seek(offset)
        f.write(bytes([value ^ 1]))
    (root / "packages.json").write_text(json.dumps(
        dict(size=good.stat().st_size, offset=offset, original=digest(good), modified=digest(bad))))
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    envelope = bytearray((root / "manifest").read_bytes())
    pos = envelope.index(10) + 1
    envelope[pos] = ord("B") if envelope[pos] == ord("A") else ord("A")
    (root / "bad-manifest").write_bytes(envelope)
    key = root / "transport.pem"
    try:
        context.load_cert_chain(root / "leaf.pem", key)
    finally:
        key.unlink(missing_ok=True)

    class Origin(http.server.BaseHTTPRequestHandler):
        interrupted = False

        def do_GET(self):
            mode = (root / "scenario").read_text()
            if self.path == "/manifest":
                path = root / ("bad-manifest" if mode == "metadata" else "manifest")
            elif self.path == "/complete.zip":
                path = bad if mode == "tamper" else good
            else:
                self.send_error(404)
                return
            size = path.stat().st_size
            self.send_response(200)
            self.send_header("Content-Length", str(size))
            self.end_headers()
            stop = mode == "interrupt" and path == good and not Origin.interrupted
            with path.open("rb") as f:
                if stop:
                    Origin.interrupted = True
                    self.wfile.write(f.read(1048576))
                else:
                    shutil.copyfileobj(f, self.wfile)
            print(mode, self.path, 1048576 if stop else size, flush=True)

    with http.server.ThreadingHTTPServer(("127.0.0.1", port), Origin) as server:
        server.socket = context.wrap_socket(server.socket, server_side=True)
        print("ready", flush=True)
        server.serve_forever()


if __name__ == "__main__":
    serve(Path(sys.argv[1]), int(sys.argv[2]))
