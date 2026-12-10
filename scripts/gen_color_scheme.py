#!/usr/bin/env python3
"""Generate the KDE color scheme and the Plasma desktop-theme colors from branding/palette.json."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_SCHEME = ROOT / "build/image/files/usr/share/color-schemes/ObsydianDark.colors"
OUT_THEME = ROOT / "build/image/files/usr/share/plasma/desktoptheme/obsydian/colors"

def rgb(h: str) -> str:
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))

def sections() -> list[str]:
    p = json.loads((ROOT / "branding/palette.json").read_text())
    def sect(name, bg, bg_alt, fg=None):
        fg = fg or p["text"]
        return (f"[Colors:{name}]\nBackgroundNormal={rgb(bg)}\nBackgroundAlternate={rgb(bg_alt)}\n"
                f"ForegroundNormal={rgb(fg)}\nForegroundInactive={rgb(p['text_muted'])}\n"
                f"ForegroundActive={rgb(p['accent'])}\nForegroundLink={rgb(p['accent_alt'])}\n"
                f"ForegroundVisited={rgb(p['accent'])}\nForegroundNegative={rgb(p['danger'])}\n"
                f"ForegroundNeutral={rgb(p['warning'])}\nForegroundPositive={rgb(p['success'])}\n"
                f"DecorationFocus={rgb(p['accent'])}\nDecorationHover={rgb(p['accent_alt'])}\n")
    return [sect("Window", p["background"], p["surface"]),
            sect("View", p["surface"], p["surface_raised"]),
            sect("Button", p["surface_raised"], p["border"]),
            sect("Tooltip", p["surface_raised"], p["surface"]),
            sect("Complementary", p["surface"], p["background"]),
            sect("Header", p["surface"], p["surface_raised"]),
            sect("Selection", p["accent"], p["accent"], fg="#FFFFFF")]

def scheme_text() -> str:
    p = json.loads((ROOT / "branding/palette.json").read_text())
    gen = f"[General]\nColorScheme=ObsydianDark\nName=OBSYDIAN Dark\n\n[ColorEffects:Disabled]\nColor={rgb(p['surface'])}\n\n"
    return gen + "\n".join(sections())

def theme_text() -> str:
    return "\n".join(sections())

if __name__ == "__main__":
    if "--check" in sys.argv:
        ok = OUT_SCHEME.exists() and OUT_SCHEME.read_text() == scheme_text() and OUT_THEME.exists() and OUT_THEME.read_text() == theme_text()
        sys.exit(0 if ok else 1)
    OUT_SCHEME.parent.mkdir(parents=True, exist_ok=True); OUT_THEME.parent.mkdir(parents=True, exist_ok=True)
    OUT_SCHEME.write_text(scheme_text()); OUT_THEME.write_text(theme_text())
