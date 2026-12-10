"""OBSYDIAN shell (launcher, AI sidebar prototype, top bar, dock): static consistency + behaviour + render tests."""
import json
import os
import re
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
QML = ROOT / "applications/shell/qml/ObsydianShell"
POT = (ROOT / "i18n/obsydian.pot").read_text(encoding="utf-8")
sys.path.insert(0, str(ROOT / "applications/shell/tools"))

def qml_files():
    return sorted(QML.glob("*.qml"))

def code(f):
    """QML source without // comments."""
    return re.sub(r"//[^\n]*", "", f.read_text())

def pot_ids():
    import i18n_tool
    return {e.msgid for e in i18n_tool.parse_po(POT) if e.msgid}

class StaticTests(unittest.TestCase):
    def test_qmldir_lists_every_component(self):
        listed = set(re.findall(r"^(?:singleton )?(\w+) 1\.0 \1\.qml$", (QML / "qmldir").read_text(), re.M))
        self.assertEqual(listed, {p.stem for p in qml_files()})

    def test_every_user_visible_string_is_in_the_catalog(self):
        ids, missing = pot_ids(), []
        for f in qml_files():
            t = code(f)
            lits = re.findall(r'Loc\.t\("([^"]+)"\)', t) + re.findall(r'\b(?:k|key|subtitle): "([^"]+)"', t)
            m = re.search(r"property var menus: \[([^\]]*)\]", t)
            if m:
                lits += re.findall(r'"([^"]+)"', m.group(1))
            for lit in lits:
                if lit not in ids:
                    missing.append(f"{f.name}: {lit}")
        self.assertEqual(missing, [])

    def test_no_hardcoded_visible_english_outside_catalog_or_brand_names(self):
        # Text items must use Loc.t(...), a model value, or a brand/fixed identity string.
        allowed = {"OBSYDIAN OS", "OBSYDI AI", "OBSYDIAN OS  •  OBSYDI AI", "—"}
        bad = []
        for f in qml_files():
            if f.name in ("Theme.qml", "Loc.qml"):
                continue
            for lit in re.findall(r'\btext: "([^"]*)"', code(f)):
                if lit and lit not in allowed:
                    bad.append(f"{f.name}: {lit}")
        self.assertEqual(bad, [])

    def test_theme_colors_match_palette(self):
        pal = json.loads((ROOT / "branding/palette.json").read_text())
        theme = (QML / "Theme.qml").read_text()
        for key, val in pal.items():
            camel = re.sub(r"_(\w)", lambda m: m.group(1).upper(), key)
            m = re.search(rf'readonly property color {camel}: "(#[0-9A-Fa-f]{{6}})"', theme)
            self.assertIsNotNone(m, camel)
            self.assertEqual(m.group(1).upper(), val.upper(), camel)

    def test_all_referenced_icons_exist_and_are_valid_svg(self):
        used = set()
        for f in qml_files():
            t = f.read_text()
            used |= set(re.findall(r'\b(?:glyph|g|name): "([a-z]+)"', t))
            used |= set(re.findall(r'name: "([a-z]+)"', t))
            m = re.search(r'model: \[((?:"[a-z]+",? ?)+)\]', t)
            if m:
                used |= set(re.findall(r'"([a-z]+)"', m.group(1)))
        self.assertTrue(used)
        for name in used:
            p = QML / "icons" / f"{name}.svg"
            self.assertTrue(p.is_file(), name)
            ET.parse(p)

    def test_ai_prototype_is_labelled_and_honest(self):
        t = (QML / "AiSidebar.qml").read_text()
        self.assertIn("Visual prototype - not connected to an AI service", t)
        self.assertIn("property bool connected: false", t)

try:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("QT_QUICK_BACKEND", "software")
    from PySide6.QtCore import QMetaObject, Qt, Q_ARG, QUrl
    from PySide6.QtGui import QGuiApplication
    from PySide6.QtQml import QQmlComponent, QQmlEngine
    import render_preview
    HAVE_QT = True
except Exception:       # noqa: BLE001 - Qt is optional for the test suite
    HAVE_QT = False

@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class BehaviourTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
        cls.engine = QQmlEngine()
        cls.engine.addImportPath(str(ROOT / "applications/shell/qml"))
        cls.keep = []

    def make(self, name, **props):
        comp = QQmlComponent(self.engine, QUrl.fromLocalFile(str(QML / f"{name}.qml")))
        obj = comp.create()
        self.keep += [comp, obj]                      # QML objects are owned by Python here; keep them alive
        self.assertIsNotNone(obj, [e.toString() for e in comp.errors()])
        for k, v in props.items():
            obj.setProperty(k, v)
        return obj

    APPS = [
        {"id": "a", "name": "Alpha Tool", "subtitle": "Terminal", "glyph": "terminal", "favorite": True, "categories": ["Development"]},
        {"id": "b", "name": "Beta Game", "subtitle": "Games", "glyph": "gamepad", "favorite": False, "categories": ["Games"]},
        {"id": "c", "name": "Gamma Web", "subtitle": "Web browser", "glyph": "globe", "favorite": True, "categories": ["Internet"]},
    ]

    def ids(self, launcher):
        return [a["id"] for a in launcher.property("shown").toVariant()] if hasattr(launcher.property("shown"), "toVariant") \
            else [a["id"] for a in launcher.property("shown")]

    def test_launcher_filters_by_category_and_search(self):
        L = self.make("Launcher", apps=self.APPS)
        self.assertEqual(self.ids(L), ["a", "c"])                       # Favorites
        L.setProperty("currentCategory", "All Applications"); self.assertEqual(self.ids(L), ["a", "b", "c"])
        L.setProperty("currentCategory", "Games"); self.assertEqual(self.ids(L), ["b"])
        L.setProperty("searchText", "web"); self.assertEqual(self.ids(L), ["c"])         # search overrides category
        L.setProperty("searchText", "TERMINAL"); self.assertEqual(self.ids(L), ["a"])    # matches subtitle, case-insensitive
        L.setProperty("searchText", "zzz"); self.assertEqual(self.ids(L), [])

    def test_ai_sidebar_never_forwards_requests_while_not_connected(self):
        A = self.make("AiSidebar")
        self.assertFalse(A.property("connected"))
        QMetaObject.invokeMethod(A, "request", Qt.DirectConnection, Q_ARG("QVariant", "optimize"))
        self.assertEqual(A.property("lastRequest"), "")
        self.assertEqual(A.property("toastText"), "Not connected")

    def test_ai_sidebar_forwards_requests_only_when_connected(self):
        A = self.make("AiSidebar", connected=True)
        QMetaObject.invokeMethod(A, "request", Qt.DirectConnection, Q_ARG("QVariant", "check"))
        self.assertEqual(A.property("lastRequest"), "check")
        self.assertEqual(A.property("toastText"), "")

@unittest.skipUnless(HAVE_QT, "PySide6 not installed")
class RenderTests(unittest.TestCase):
    def render(self, **kw):
        out = Path(tempfile.mkdtemp()) / "o.png"
        msgs = render_preview.render(out=out, **kw)
        self.assertEqual(msgs, [], msgs)
        from PIL import Image
        return Image.open(out).convert("RGB")

    def test_desktop_preview_renders_without_qml_errors_in_english_and_slovenian(self):
        en = self.render(component="DesktopPreview", lang="en")
        sl = self.render(component="DesktopPreview", lang="sl")
        self.assertEqual(en.size, (1672, 941))
        from PIL import ImageChops
        launcher_box = (20, 350, 560, 866)
        self.assertIsNotNone(ImageChops.difference(en.crop(launcher_box), sl.crop(launcher_box)).getbbox())   # text changed
        self.assertEqual(sum(en.getpixel((x, 4)) [0] for x in range(0, 1672, 200)) < 8 * 60, True)            # dark top bar

    def test_each_component_renders_alone(self):
        for comp, size in (("Launcher", (540, 516)), ("AiSidebar", (390, 735))):
            self.assertEqual(self.render(component=comp).size, size)

    def test_connected_state_changes_header(self):
        a = self.render(component="AiSidebar")
        b = self.render(component="AiSidebar", props={"connected": True})
        from PIL import ImageChops
        self.assertIsNotNone(ImageChops.difference(a.crop((0, 60, 390, 110)), b.crop((0, 60, 390, 110))).getbbox())  # prototype banner gone

if __name__ == "__main__":
    unittest.main()
