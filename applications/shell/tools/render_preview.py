#!/usr/bin/env python3
"""Render OBSYDIAN shell QML to a PNG (offscreen, software). Fails (exit 1) on any QML warning/error.

  python3 render_preview.py --out preview.png [--component DesktopPreview|Launcher|AiSidebar] [--lang sl] [--po-dir DIR]
Requires PySide6. Used for design review and by tests/unit/test_shell_qml.py.
"""
from __future__ import annotations
import argparse
import gettext
import json
import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QObject, QTimer, QUrl, Slot, qInstallMessageHandler  # noqa: E402
from PySide6.QtGui import QGuiApplication  # noqa: E402
from PySide6.QtQuick import QQuickView  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
QML_DIR = HERE.parent / "qml"
sys.path.insert(0, str(ROOT / "scripts"))

class Translator(QObject):
    def __init__(self, tr):
        super().__init__()
        self._tr = tr

    @Slot(str, result=str)
    def tr(self, s: str) -> str:
        return self._tr(s)

def load_translator(lang: str):
    if lang == "en":
        return lambda s: s
    import i18n_tool
    d = Path(tempfile.mkdtemp())
    i18n_tool.compile_all(d)
    return gettext.translation("obsydian", localedir=d, languages=[lang]).gettext

def render(component: str, out: Path, lang: str = "en", size: tuple[int, int] | None = None, props: dict | None = None) -> list[str]:
    messages: list[str] = []
    def handler(mode, ctx, msg):
        messages.append(str(msg))
    qInstallMessageHandler(handler)
    app = QGuiApplication.instance() or QGuiApplication(sys.argv[:1])
    view = QQuickView()
    view.engine().addImportPath(str(QML_DIR))
    tr = Translator(load_translator(lang))
    view.rootContext().setContextProperty("pyTranslator", tr)
    assign = "; ".join(f"{k}: {json.dumps(v)}" for k, v in (props or {}).items())
    if component == "DesktopPreview":
        qml = f"import ObsydianShell\nDesktopPreview {{ {assign} }}\n"
    else:
        qml = (f"import QtQuick\nimport ObsydianShell\nItem {{ id: host\n  width: child.width; height: child.height\n"
               f"  {component} {{ id: child; {assign} }}\n"
               f"  Component.onCompleted: {{ Loc.translator = function (s) {{ return pyTranslator.tr(s) }} }} }}\n")
    tmp = Path(tempfile.mkdtemp()) / "host.qml"
    tmp.write_text(qml)
    view.setSource(QUrl.fromLocalFile(str(tmp)))
    if view.status() != QQuickView.Ready:
        return messages + ["QQuickView status: " + str(view.status())]
    root = view.rootObject()
    view.resize(int(root.width()), int(root.height()))
    view.show()
    def grab():
        view.grabWindow().save(str(out))
        app.quit()
    QTimer.singleShot(900, grab)
    app.exec()
    view.setSource(QUrl())
    return messages

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--component", default="DesktopPreview")
    ap.add_argument("--lang", default="en")
    a = ap.parse_args()
    msgs = render(a.component, Path(a.out), a.lang)
    for m in msgs:
        print("QML:", m)
    print("rendered", a.out, "with", len(msgs), "QML messages")
    return 1 if msgs else 0

if __name__ == "__main__":
    sys.exit(main())
