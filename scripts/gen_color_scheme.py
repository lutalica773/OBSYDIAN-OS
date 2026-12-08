#!/usr/bin/env python3
"""Generate the KDE color scheme from branding/palette.json (single source of truth)."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/image/files/usr/share/color-schemes/ObsydianDark.colors"

def rgb(h: str) -> str:
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))

def generate() -> str:
    p = json.loads((ROOT / "branding/palette.json").read_text())
    def sect(name, bg, bg_alt, fg=None):
        fg = fg or p["text"]
        return (f"[Colors:{name}]\nBackgroundNormal={rgb(bg)}\nBackgroundAlternate={rgb(bg_alt)}\n"
                f"ForegroundNormal={rgb(fg)}\nForegroundInactive={rgb(p['text_muted'])}\n"
                f"ForegroundActive={rgb(p['accent'])}\nForegroundLink={rgb(p['accent_alt'])}\n"
                f"ForegroundVisited={rgb(p['accent'])}\nForegroundNegative={rgb(p['danger'])}\n"
                f"ForegroundNeutral={rgb(p['warning'])}\nForegroundPositive={rgb(p['success'])}\n"
                f"DecorationFocus={rgb(p['accent'])}\nDecorationHover={rgb(p['accent_alt'])}\n")
    parts = ["[General]\nColorScheme=ObsydianDark\nName=OBSYDIAN Dark\n",
             sect("Window", p["background"], p["surface"]),
             sect("View", p["surface"], p["surface_raised"]),
             sect("Button", p["surface_raised"], p["border"]),
             sect("Tooltip", p["surface_raised"], p["surface"]),
             sect("Complementary", p["surface"], p["background"]),
             sect("Selection", p["accent"], p["accent"], fg="#FFFFFF")]
    return "\n".join(parts)

if __name__ == "__main__":
    if "--check" in sys.argv:
        sys.exit(0 if OUT.exists() and OUT.read_text() == generate() else 1)
    OUT.write_text(generate())
