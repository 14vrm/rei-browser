"""Offline checks for the Firefox update proposal and source lock."""
import json
import hashlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import firefox_source as source


class FirefoxUpdate(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name in ["README.md", "src/rei/welcome/rei/index.html", "surfer.json", source.LOCK]:
            path = self.root/name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((source.ROOT/name).read_bytes())

    def test_update_preserves_brand_and_rejects_downgrades(self):
        before, pin = source.check(self.root)
        release = str(source.version(pin["version"])[0]+1)+".0"
        source.propose(self.root,release,"a"*128)
        after, lock = source.check(self.root)
        self.assertEqual(lock["version"],release)
        self.assertEqual(after.pop("version")["candidate"],release)
        before.pop("version")
        self.assertEqual(before,after)
        with self.assertRaises(ValueError):
            source.propose(self.root,pin["version"],pin["sha512"])

    def test_stable_only(self):
        for value in ["162.0b1","162.0esr","../162.0","162.0\n","162.0;echo",None]:
            with self.assertRaises(ValueError):
                source.version(value)
        self.assertGreater(source.version("163.0"), source.version("162.0.10"))

    def test_security_page(self):
        self.assertEqual(source.advisory_versions("<h3>Fixed in Firefox 164</h3>"),["164.0"])
        with self.assertRaises(ValueError):
            source.advisory_versions("unavailable")

    def test_tampered_cache(self):
        _, pin = source.check(self.root)
        path = self.root/".surfer"/"engine"/("firefox-"+pin["version"]+".source.tar.xz")
        path.parent.mkdir(parents=True)
        path.write_bytes(b"invalid")
        with self.assertRaises(ValueError):
            source.download(self.root,pin)

    def test_valid_multiblock_cache(self):
        _, pin = source.check(self.root)
        path = self.root/".surfer"/"engine"/("firefox-"+pin["version"]+".source.tar.xz")
        path.parent.mkdir(parents=True)
        data = b"a" * (1024 * 1024) + b"tail"
        path.write_bytes(data)
        pin["sha512"] = hashlib.sha512(data).hexdigest()
        with patch.object(source, "urlopen") as request:
            source.download(self.root, pin)
            request.assert_not_called()

    def test_wrong_or_duplicate_hash(self):
        line = "f"*128+"  source/firefox-162.0.source.tar.xz\n"
        with patch.object(source,"fetch",return_value=line*2):
            with self.assertRaises(ValueError):
                source.digest_for("162.0")
        with patch.object(source,"fetch",return_value=line):
            with self.assertRaises(ValueError):
                source.digest_for("162.0.1")

    def test_stale_lock(self):
        lock = self.root/source.LOCK
        data = json.loads(lock.read_text())
        data["version"] = "1.0"
        source.write(lock,data)
        with self.assertRaises(ValueError):
            source.check(self.root)

class WatchTests(unittest.TestCase):
    def test_review_means_newer_upstream_only(self):
        index = 'Fixed in Firefox 163</h3><a href="/security/advisories/mfsa2027-1/">'
        page = 'Announced</dt><dd>January 1</dd><span class="level high">high</span>'
        for pin, expected in [("162.0", True), ("163.0", False)]:
            report = source.advisory_report(index, pin, "163.0", lambda url: page)
            self.assertEqual(expected, report["advisories"][0]["review"])
        with self.assertRaises(ValueError):
            source.advisory_report(index, "162.0", "163.0", lambda url: "")
