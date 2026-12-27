"""Fail-closed DNS regression. Local failure responder and a disposable resolver profile."""
import argparse
import importlib.util
import os
import shutil
import socketserver
import ssl
import subprocess
import tempfile
import threading
import time
from pathlib import Path

spec = importlib.util.spec_from_file_location("rei_dns", Path(__file__).with_name("test-rei-dns.py"))
dns = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dns)


class Failure(socketserver.BaseRequestHandler):
    def handle(self):
        self.server.contact.set()
        if self.server.mode == "timeout":
            time.sleep(12)
        elif self.server.mode == "certificate":
            try:
                with self.server.ctx.wrap_socket(self.request, server_side=True) as client:
                    client.settimeout(2)
                    client.recv(1024)
            except OSError:
                self.server.rejected.set()


def run(exe):
    with tempfile.TemporaryDirectory() as td, socketserver.ThreadingTCPServer(("127.0.0.1",0),Failure) as server:
        server.daemon_threads=True
        server.contact=threading.Event()
        server.rejected=threading.Event()
        server.ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        cert,key=Path(td)/"cert.pem",Path(td)/"key.pem"
        subprocess.run([shutil.which("openssl") or r"C:\Program Files\Git\usr\bin\openssl.exe",
                        "req","-new","-x509","-newkey","rsa:2048","-nodes","-days","1",
                        "-subj","/CN=localhost","-keyout",key,"-out",cert],
                       stderr=subprocess.PIPE,check=True)
        server.ctx.load_cert_chain(cert,key)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        try:
            if dns.probe(exe,control=True)!="native lookup observed":
                raise RuntimeError("Native control unavailable")
            failed=False
            for mode in ("reset","timeout","certificate"):
                server.mode=mode
                server.contact.clear()
                result=dns.probe(exe,strict_port=server.server_address[1])
                verified=server.contact.is_set() and result=="failed without native lookup"
                if mode=="certificate":
                    verified &= server.rejected.is_set()
                print(mode,result,"confirmed" if verified else "unverified",flush=True)
                failed |= not verified
            return failed
        finally:
            server.shutdown()


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("exe",type=Path)
    raise SystemExit(int(run(parser.parse_args().exe)))
