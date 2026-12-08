import tempfile
import unittest
from pathlib import Path

import render_bib_config as bib
import render_os_release as osr
import validate_repo

ROOT = Path(__file__).resolve().parents[2]
UPSTREAM = 'NAME="Fedora Linux"\nVERSION="42 (Kinoite)"\nID=fedora\nVERSION_ID=42\nPRETTY_NAME="Fedora Linux 42 (Kinoite)"\n'
KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAM ci@test"

class OsReleaseTests(unittest.TestCase):
    def test_identity_and_upstream_transparency(self):
        out = osr.render(osr.parse(UPSTREAM), "obsydian", "0.1.0-dev", "abc123")
        r = osr.parse(out)
        self.assertEqual(r["NAME"], "OBSYDIAN OS")
        self.assertEqual(r["ID"], "obsydian")
        self.assertEqual(r["ID_LIKE"], "fedora")
        self.assertEqual(r["VERSION_ID"], "42")
        self.assertIn("Fedora", r["OBSYDIAN_UPSTREAM_BASE"])
        self.assertNotIn("Kinoite", r["NAME"])

    def test_fallback_id_keeps_user_facing_name(self):
        r = osr.parse(osr.render(osr.parse(UPSTREAM), "fedora", "0.1.0", "x"))
        self.assertEqual(r["ID"], "fedora")
        self.assertEqual(r["NAME"], "OBSYDIAN OS")

    def test_rejects_injection(self):
        for kw in ({"os_id": 'a"\nX=1'}, {"version": "1\nX=1"}, {"commit": "a b"}):
            args = dict(os_id="obsydian", version="1", commit="c"); args.update(kw)
            with self.assertRaises(ValueError):
                osr.render(osr.parse(UPSTREAM), **args)

class BibConfigTests(unittest.TestCase):
    def test_standard_user_has_no_wheel(self):
        out = bib.render(KEY, dev_admin=False)
        self.assertIn('name = "obsydian"', out)
        code = "\n".join(l for l in out.splitlines() if not l.lstrip().startswith("#"))
        self.assertNotIn("wheel", code)
        self.assertIn("groups = []", out)

    def test_dev_admin_adds_wheel(self):
        self.assertIn('groups = ["wheel"]', bib.render(KEY, dev_admin=True))

    def test_rejects_bad_keys(self):
        for bad in ("", "password123", KEY + '"\n[[customizations.user]]', "ssh-ed25519 a\nssh-ed25519 b"):
            with self.assertRaises(ValueError):
                bib.render(bad, False)

class RepoTests(unittest.TestCase):
    def test_repo_validation_clean(self):
        self.assertEqual(validate_repo.check(), [])

    def test_palette_is_dark(self):
        import json
        bg = json.loads((ROOT / "branding/palette.json").read_text())["background"].lstrip("#")
        self.assertLess(sum(int(bg[i:i+2], 16) for i in (0, 2, 4)) / 3, 40)

if __name__ == "__main__":
    unittest.main()
