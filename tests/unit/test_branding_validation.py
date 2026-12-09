import shutil
import tempfile
import unittest
from pathlib import Path

import validate_branding as vb

ROOT = Path(__file__).resolve().parents[2]

class BrandingValidationTests(unittest.TestCase):
    def test_repository_assets_are_valid(self):
        self.assertEqual(vb.check(ROOT), [])

    def _copy(self):
        d = Path(tempfile.mkdtemp())
        for rel, _h, _o in vb.parse_manifest((ROOT / "branding/logo/MANIFEST.sha256").read_text()):
            if (ROOT / rel).is_file():
                (d / rel).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(ROOT / rel, d / rel)
        (d / "branding/logo").mkdir(parents=True, exist_ok=True)
        shutil.copy(ROOT / "branding/logo/MANIFEST.sha256", d / "branding/logo/MANIFEST.sha256")
        return d

    def test_modified_asset_detected(self):
        d = self._copy()
        p = d / "build/image/files/usr/share/pixmaps/obsydian-logo.png"
        p.write_bytes(p.read_bytes() + b"x")
        self.assertTrue(any("hash mismatch" in e for e in vb.check(d)))

    def test_missing_required_asset_detected(self):
        d = self._copy()
        (d / "branding/logo/obsydian-logo-1024.png").unlink()
        self.assertTrue(any("missing asset" in e for e in vb.check(d)))

    def test_non_png_detected(self):
        d = self._copy()
        p = d / "build/image/files/usr/share/pixmaps/obsydian-logo.png"
        p.write_bytes(b"not a png")
        errs = vb.check(d)
        self.assertTrue(any("not a PNG" in e for e in errs))

    def test_optional_asset_absence_is_allowed(self):
        d = self._copy()
        opt = d / "build/image/files/usr/share/plymouth/themes/obsydian/logo.png"
        if opt.exists():
            opt.unlink()
        self.assertEqual(vb.check(d), [])

    def test_logo_has_transparent_corners(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        im = Image.open(ROOT / "branding/logo/obsydian-logo-1024.png").convert("RGBA")
        for xy in ((0, 0), (1023, 0), (0, 1023), (1023, 1023)):
            self.assertEqual(im.getpixel(xy)[3], 0)
        self.assertGreater(sum(1 for a in im.getchannel("A").tobytes() if a > 128), 50000)

if __name__ == "__main__":
    unittest.main()
