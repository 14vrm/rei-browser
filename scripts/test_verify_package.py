import unittest
from io import BytesIO
from zipfile import ZipFile

from verify_package import check_package


def archive(path, text):
    out = BytesIO()
    with ZipFile(out, "w") as jar:
        jar.writestr(path, text)
    return out


class PackageTests(unittest.TestCase):
    def verify(self, version="b7", gate="false", files=()):
        toolkit = archive("modules/AppConstants.sys.mjs", 'MOZ_APP_VERSION_DISPLAY: "b7"')
        chrome = archive("chrome/browser/content/browser/rei-components/ReiTorWindow.mjs",
                         f"export const TOR_WINDOW_AVAILABLE = {gate};\r\n")
        check_package(toolkit, chrome, files, version)

    def test_gated(self):
        self.verify()

    def test_wrong_version(self):
        with self.assertRaisesRegex(ValueError, "display version"):
            self.verify(version="b6")

    def test_availability(self):
        with self.assertRaisesRegex(ValueError, "gate"):
            self.verify(gate="true")

    def test_helper(self):
        for filename in ["rei/ARTI.EXE", "rei/tor", "Contents/MacOS/rei-tor"]:
            with self.subTest(filename), self.assertRaisesRegex(ValueError, "executable"):
                self.verify(files=[filename])
