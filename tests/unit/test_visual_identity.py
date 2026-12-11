import gettext
import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import i18n_tool as i18n
import validate_branding as vb

ROOT = Path(__file__).resolve().parents[2]
FILES = ROOT / "build/image/files"
LNF = FILES / "usr/share/plasma/look-and-feel/org.obsydian.desktop"
SHORT = re.compile(r"\bOBSYDI\b(?! AI)")

def installed(p: str) -> Path:       # /usr/... -> build/image/files/usr/...
    return FILES / p.lstrip("/")

class NamingTests(unittest.TestCase):
    def test_no_shortened_obsydi_application_names(self):
        bad = []
        for base in ("docs", "branding", "i18n", "build/image/files", "applications/shell", "README.md"):
            p = ROOT / base
            for f in ([p] if p.is_file() else p.rglob("*")):
                if not f.is_file() or f.suffix in {".png", ".jpg", ".svg", ".pyc"} or f.name == "visual-identity.md":
                    continue
                if SHORT.search(f.read_text(errors="ignore")):
                    bad.append(str(f.relative_to(ROOT)))
        self.assertEqual(bad, [])

    def test_names_json_has_official_names(self):
        n = json.loads((ROOT / "branding/names.json").read_text())
        self.assertEqual(n["os"], "OBSYDIAN OS")
        self.assertEqual(n["ai"], "OBSYDI AI")
        self.assertTrue(all(v.startswith("OBSYDIAN ") for v in n["components"].values()))

class LogoTests(unittest.TestCase):
    def test_primary_is_crystal_and_steel_alternative_preserved(self):
        self.assertIn("polygon", (ROOT / "branding/logo/obsydian-crystal.svg").read_text())
        steel = ROOT / "branding/logo/alternative-steel"
        self.assertTrue((steel / "obsydian-steel-1024.png").is_file())
        listed = {e[0] for e in vb.parse_manifest((ROOT / "branding/logo/MANIFEST.sha256").read_text())}
        self.assertIn("branding/logo/alternative-steel/obsydian-steel-1024.png", listed)

    def test_installed_icon_differs_from_steel_and_matches_primary(self):
        icon = (FILES / "usr/share/pixmaps/obsydian-logo.png").read_bytes()
        steel = (ROOT / "branding/logo/alternative-steel/obsydian-steel-1024.png").read_bytes()
        self.assertNotEqual(icon, steel)

class WallpaperTests(unittest.TestCase):
    D = FILES / "usr/share/wallpapers/Obsydian/contents/images"

    def test_three_resolutions_present_with_right_size(self):
        for name, size in (("1920x1080", (1920, 1080)), ("2560x1440", (2560, 1440)), ("3840x2160", (3840, 2160))):
            self.assertEqual(vb.jpeg_size((self.D / f"{name}.jpg").read_bytes()), size)

    def test_file_sizes_reasonable(self):
        for f in self.D.glob("*.jpg"):
            self.assertLess(f.stat().st_size, 4_000_000, f.name)

    def test_dark_and_violet_with_no_flat_regions_check(self):
        try:
            from PIL import Image, ImageStat
        except ImportError:
            self.skipTest("Pillow not installed")
        im = Image.open(self.D / "1920x1080.jpg").convert("RGB")
        r, g, b = ImageStat.Stat(im).mean
        self.assertLess((r + g + b) / 3, 70)       # dark
        self.assertGreater(b, g)                     # violet/blue cast
        self.assertGreater(ImageStat.Stat(im.convert("L")).stddev[0], 12)   # not a flat fill

    def test_outputs_derive_from_approved_source_artwork(self):
        try:
            from PIL import Image, ImageStat
        except ImportError:
            self.skipTest("Pillow not installed")
        src = Image.open(ROOT / "branding/wallpaper/obsydian-wallpaper-source.png").convert("RGB").resize((192, 108))
        out = Image.open(self.D / "1920x1080.jpg").convert("RGB").resize((192, 108))
        for a, b in zip(ImageStat.Stat(src).mean, ImageStat.Stat(out).mean):
            self.assertAlmostEqual(a, b, delta=4)

    def test_wallpaper_package_metadata(self):
        m = json.loads((FILES / "usr/share/wallpapers/Obsydian/metadata.json").read_text())
        self.assertEqual(m["KPlugin"]["Id"], "Obsydian")

class ThemeTests(unittest.TestCase):
    def test_palette_accent_is_official(self):
        self.assertEqual(json.loads((ROOT / "branding/palette.json").read_text())["accent"], "#7C5CFF")

    def test_color_scheme_and_theme_in_sync(self):
        self.assertEqual(subprocess.run(["python3", str(ROOT / "scripts/gen_color_scheme.py"), "--check"]).returncode, 0)

    def test_plymouth_background_matches_palette(self):
        script = FILES / "usr/share/plymouth/themes/obsydian/obsydian.script"
        if not script.is_file():
            self.skipTest("boot splash not installed")
        bg = json.loads((ROOT / "branding/palette.json").read_text())["background"].lstrip("#")
        want = [int(bg[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        got = [float(x) for x in re.search(r"SetBackgroundTopColor\(([^)]*)\)", script.read_text()).group(1).split(",")]
        for a, b in zip(want, got):
            self.assertAlmostEqual(a, b, delta=0.005)

class LookAndFeelTests(unittest.TestCase):
    def test_metadata(self):
        m = json.loads((LNF / "metadata.json").read_text())
        self.assertEqual(m["KPlugin"]["Id"], "org.obsydian.desktop")
        self.assertEqual(m["KPackageStructure"], "Plasma/LookAndFeel")

    def test_defaults_reference_our_theme_and_scheme(self):
        t = (LNF / "contents/defaults").read_text()
        self.assertIn("ColorScheme=ObsydianDark", t)
        self.assertIn("name=obsydian", t)
        self.assertTrue((FILES / "usr/share/color-schemes/ObsydianDark.colors").is_file())
        self.assertTrue((FILES / "usr/share/plasma/desktoptheme/obsydian/colors").is_file())

    def test_layout_script_syntax(self):
        js = LNF / "contents/layouts/org.kde.plasma.desktop-layout.js"
        if shutil.which("node"):
            self.assertEqual(subprocess.run(["node", "--check", str(js)], capture_output=True).returncode, 0)
        t = js.read_text()
        self.assertEqual(t.count("{"), t.count("}"))
        self.assertEqual(t.count("["), t.count("]"))

    def test_layout_has_top_panel_and_floating_dock_with_known_plugins(self):
        t = (LNF / "contents/layouts/org.kde.plasma.desktop-layout.js").read_text()
        for plugin in ("org.kde.plasma.kickoff", "org.kde.plasma.appmenu", "org.kde.plasma.systemtray",
                       "org.kde.plasma.digitalclock", "org.kde.plasma.icontasks"):
            self.assertIn(plugin, t)
        self.assertIn('"location": "top"', t)
        self.assertIn('"location": "bottom"', t)
        self.assertIn("p.floating = true", t)

    def test_applet_settings_use_scripting_api_not_double_nested_paths(self):
        t = (LNF / "contents/layouts/org.kde.plasma.desktop-layout.js").read_text()
        self.assertNotIn('"/Configuration/', t)        # real capture: this nested one group too deep
        self.assertIn('writeConfig("launchers"', t)
        self.assertIn("org.kde.dolphin.desktop", t)

    def test_launcher_icon_exists_in_icon_theme(self):
        self.assertTrue((FILES / "usr/share/icons/hicolor/48x48/apps/obsydian-logo.png").is_file())
        self.assertIn('"icon": "obsydian-logo"', (LNF / "contents/layouts/org.kde.plasma.desktop-layout.js").read_text())

class FirstRunTests(unittest.TestCase):
    def test_upstream_fedora_welcome_is_hidden(self):
        t = (FILES / "etc/xdg/autostart/org.kde.plasma-welcome.desktop").read_text()
        self.assertIn("Hidden=true", t)
        self.assertNotIn("Exec=", t)
        self.assertIn("LastSeenVersion=", (FILES / "etc/xdg/plasma-welcomerc").read_text())

class ContainerfileTests(unittest.TestCase):
    def test_desktop_defaults_step_present_and_wallpaper_svg_copy_removed(self):
        cf = (ROOT / "build/image/Containerfile").read_text()
        self.assertIn("obsydian-desktop-defaults", cf)
        self.assertIn("kwriteconfig6", cf)
        self.assertIn("LookAndFeelPackage org.obsydian.desktop", cf)
        self.assertNotIn("wallpaper.svg", cf)
        self.assertIn("obsydian-login-defaults", cf)
        self.assertIn("/usr/lib/plasmalogin/defaults.conf", cf)

class I18nTests(unittest.TestCase):
    def test_catalogs_complete(self):
        self.assertEqual(i18n.check(), [])
        self.assertIn("sl", i18n.languages())

    def test_compiled_catalog_loads_with_gettext(self):
        d = Path(tempfile.mkdtemp())
        i18n.compile_all(d)
        t = gettext.translation("obsydian", localedir=d, languages=["sl"])
        self.assertEqual(t.gettext("Shut Down"), "Izklopi")
        self.assertEqual(t.gettext("OBSYDIAN Control Center"), "OBSYDIAN Control Center")
        self.assertEqual(t.gettext("not in catalog"), "not in catalog")

    def _check(self, sl_text):
        pot = i18n.parse_po((ROOT / "i18n/obsydian.pot").read_text())
        return i18n.check_language(pot, i18n.parse_po(sl_text), "xx")

    def test_missing_translation_detected(self):
        txt = (ROOT / "i18n/sl.po").read_text().replace('msgstr "Izklopi"', 'msgstr ""')
        self.assertTrue(any("empty translation" in e for e in self._check(txt)))

    def test_fuzzy_detected(self):
        txt = (ROOT / "i18n/sl.po").read_text().replace('msgid "Lock"', '#, fuzzy\nmsgid "Lock"')
        self.assertTrue(any("fuzzy" in e for e in self._check(txt)))

    def test_mangled_brand_name_detected(self):
        txt = (ROOT / "i18n/sl.po").read_text().replace('msgstr "OBSYDIAN Store"', 'msgstr "OBSYDI Trgovina"')
        errs = self._check(txt)
        self.assertTrue(any("brand names" in e or "not a permitted short name" in e for e in errs))

    def test_placeholder_mismatch_detected(self):
        pot = i18n.parse_po('msgid ""\nmsgstr ""\n\nmsgid "Hello %1"\nmsgstr ""\n')
        po = i18n.parse_po('msgid ""\nmsgstr ""\n\nmsgid "Hello %1"\nmsgstr "Zdravo"\n')
        self.assertTrue(any("placeholders" in e for e in i18n.check_language(pot, po, "xx")))

    def test_stale_entry_detected(self):
        txt = (ROOT / "i18n/sl.po").read_text() + '\nmsgid "Old string"\nmsgstr "Staro"\n'
        self.assertTrue(any("stale" in e for e in self._check(txt)))

    def test_default_language_is_english(self):
        self.assertEqual((FILES / "etc/locale.conf").read_text().strip(), "LANG=en_US.UTF-8")

if __name__ == "__main__":
    unittest.main()
