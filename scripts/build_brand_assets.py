#!/usr/bin/env python3
"""Generate the primary (violet crystal) brand assets from the geometry in brand_art.py."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_art as art

ROOT = Path(__file__).resolve().parent.parent

def main() -> None:
    logo = ROOT / "branding/logo"; logo.mkdir(parents=True, exist_ok=True)
    files = ROOT / "build/image/files/usr/share"
    (ROOT / "branding/logo.svg").write_text(art.crystal_svg())
    (logo / "obsydian-crystal.svg").write_text(art.crystal_svg())
    (logo / "obsydian-crystal-ring.svg").write_text(art.crystal_svg(ring=True))
    art.render_icon(1024).save(logo / "obsydian-logo-1024.png")
    art.render_icon(1024, ring=True).save(logo / "obsydian-logo-ring-1024.png")
    from PIL import Image
    bg = Image.new("RGBA", (1024, 1024), (12, 10, 22, 255)); bg.alpha_composite(art.render_icon(1024, ring=True))
    bg.convert("RGB").save(logo / "obsydian-logo-on-dark-1024.png")
    art.render_icon(512).save(files / "pixmaps/obsydian-logo.png")
    for s in (48, 64, 128, 256, 512):
        d = files / f"icons/hicolor/{s}x{s}/apps"; d.mkdir(parents=True, exist_ok=True)
        art.render_icon(s).save(d / "obsydian-logo.png")
    ply = files / "plymouth/themes/obsydian"
    if ply.is_dir():
        art.render_icon(512, ring=True).save(ply / "logo.png")

if __name__ == "__main__":
    main()
