"""Small Marionette client. Only a freshly spawned loopback test profile is used."""
import configparser
import hashlib
import json
import socket
import os
import psutil
import subprocess
import time
from pathlib import Path


class Browser:
    def __init__(self, exe, profile, prefs=None, headless=False):
        self.profile = Path(profile)
        self.profile.mkdir(exist_ok=True)
        exe = Path(exe).resolve(strict=True)
        config = configparser.ConfigParser(interpolation=None)
        config.read(exe.with_name("application.ini"), encoding="utf8")
        self.identity = {k: config["App"][k] for k in ("Name", "Version", "BuildID")}
        self.identity["sha256"] = hashlib.sha256(exe.read_bytes()).hexdigest()
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        options = {"marionette.port": port, "browser.shell.checkDefaultBrowser": False,
                   "zen.welcome-screen.seen": True, "startup.homepage_welcome_url": "",
                   "startup.homepage_welcome_url.additional": "", "browser.aboutwelcome.enabled": False,
                   "browser.startup.page": 0, **(prefs or {})}
        (self.profile/"user.js").write_text("".join(
            f'user_pref("{k}", {json.dumps(v)});\n' for k,v in options.items()))
        self.started = time.monotonic()
        self.proc = subprocess.Popen([exe, "-no-remote", "-profile", self.profile,
            "--marionette", "--remote-allow-system-access", *(["-headless"] if headless else [])],
            env=dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.seq = 0
        try:
            while True:
                try:
                    self.sock = socket.create_connection(("127.0.0.1", port), 1)
                    break
                except OSError:
                    if self.proc.poll() is not None or time.monotonic()-self.started > 65:
                        raise
            self.sock.settimeout(90)
            self.stream = self.sock.makefile("rb")
            assert self.read()["applicationType"] == "gecko"
            caps = self.call("WebDriver:NewSession", {"capabilities":{"alwaysMatch":{}}})
            self.root = psutil.Process(self.proc.pid)
            self.pid = caps["capabilities"]["moz:processID"]
            if self.pid not in [self.proc.pid, *[c.pid for c in self.root.children(recursive=True)]]:
                raise RuntimeError("Unexpected browser PID")
            self.call("Marionette:SetContext", {"value":"chrome"})
            self.identity["display"] = self.js('return ChromeUtils.importESModule("resource://gre/modules/AppConstants.sys.mjs").AppConstants.MOZ_APP_VERSION_DISPLAY')
            self.latency = round((time.monotonic()-self.started)*1000)
        except BaseException:
            self.close()
            raise

    def read(self):
        header = b""
        while (b := self.stream.read(1)) != b":":
            if not b or len(header)>10:
                raise EOFError("Marionette")
            header += b
        return json.loads(self.stream.read(int(header)))

    def call(self, method, args=None):
        self.seq += 1
        raw = json.dumps([0,self.seq,method,args or {}]).encode()
        self.sock.sendall(str(len(raw)).encode()+b":"+raw)
        while True:
            row = self.read()
            if row[:2] == [1,self.seq]:
                if row[2]:
                    raise RuntimeError(str(row[2])[:420])
                return row[3]

    def js(self, script, *args, wait=False):
        method = "WebDriver:ExecuteAsyncScript" if wait else "WebDriver:ExecuteScript"
        return self.call(method, {"script":script,"args":args,"newSandbox":True})["value"]

    def close(self):
        try:
            self.call("Marionette:Quit", {"flags":["eAttemptQuit"]})
        except Exception:
            self.proc.terminate()
        try:
            self.proc.wait(15)
        except subprocess.TimeoutExpired:
            self.proc.kill()
            self.proc.wait()
        if hasattr(self, "stream"):
            self.stream.close()
            self.sock.close()
        time.sleep(1)
