import struct
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

def png_info(p: Path):
    b = p.read_bytes()
    assert b[:8] == b"\x89PNG\r\n\x1a\n", f"{p} is not a PNG"
    w, h, depth, ctype = struct.unpack(">IIBB", b[16:26])
    return w, h, ctype

class BrandingAssetTests(unittest.TestCase):
    def test_master_logo_is_square_with_alpha(self):
        w, h, ctype = png_info(ROOT / "branding/logo/obsydian-logo-1024.png")
        self.assertEqual((w, h), (1024, 1024))
        self.assertEqual(ctype, 6)  # RGBA

    def test_icon_sizes_match_directories(self):
        for s in (48, 64, 128, 256, 512):
            p = ROOT / f"build/image/files/usr/share/icons/hicolor/{s}x{s}/apps/obsydian-logo.png"
            self.assertEqual(png_info(p)[:2], (s, s), p)

    def test_pixmap_installed(self):
        self.assertTrue((ROOT / "build/image/files/usr/share/pixmaps/obsydian-logo.png").is_file())

    def test_os_release_references_logo_icon(self):
        import render_os_release as osr
        out = osr.parse(osr.render({"ID": "fedora", "VERSION_ID": "44"}, "obsydian", "1", "c"))
        self.assertEqual(out["LOGO"], "obsydian-logo")

if __name__ == "__main__":
    unittest.main()
