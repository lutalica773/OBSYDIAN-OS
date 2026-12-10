#!/usr/bin/env python3
"""Static brand-asset validation: image structure and sha256 manifest (integrity of source and installed copies)."""
from __future__ import annotations
import hashlib
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILES = "build/image/files/usr/share"
REQUIRED = [
    "branding/logo/obsydian-logo-1024.png", "branding/logo/obsydian-logo-ring-1024.png",
    "branding/logo/obsydian-logo-on-dark-1024.png", "branding/logo/obsydian-crystal.svg", "branding/logo/obsydian-crystal-ring.svg",
    "branding/logo/alternative-steel/obsydian-steel-1024.png", "branding/logo/alternative-steel/obsydian-steel-on-dark-1024.png",
    f"{FILES}/pixmaps/obsydian-logo.png",
    *[f"{FILES}/icons/hicolor/{s}x{s}/apps/obsydian-logo.png" for s in (48, 64, 128, 256, 512)],
    *[f"{FILES}/wallpapers/Obsydian/contents/images/{n}.jpg" for n in ("1920x1080", "2560x1440", "3840x2160")],
    f"{FILES}/wallpapers/Obsydian/contents/screenshot.jpg",
    "branding/wallpaper/obsydian-wallpaper-source.png",
]
OPTIONAL = [f"{FILES}/plymouth/themes/obsydian/logo.png"]
HEADER = '# sha256 manifest of OBSYDIAN brand assets. "?" = optional (present only after boot-splash step).'

def parse_manifest(text: str) -> list[tuple[str, str, bool]]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, path = line.split(None, 1)
        out.append((path.strip(), digest.lstrip("?"), digest.startswith("?")))
    return out

def png_info(data: bytes) -> tuple[int, int, int]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    w, h, _depth, ctype = struct.unpack(">IIBB", data[16:26])
    return w, h, ctype

def jpeg_size(data: bytes) -> tuple[int, int]:
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG")
    i = 2
    while i + 9 < len(data):
        if data[i] != 0xFF:
            i += 1
            continue
        m = data[i + 1]
        if m in (0xC0, 0xC1, 0xC2):
            h, w = struct.unpack(">HH", data[i + 5:i + 9])
            return w, h
        i += 2 + struct.unpack(">H", data[i + 2:i + 4])[0]
    raise ValueError("no JPEG frame header")

def generate(root: Path = ROOT) -> None:
    lines = [HEADER]
    for rel in REQUIRED:
        lines.append(f"{hashlib.sha256((root / rel).read_bytes()).hexdigest()}  {rel}")
    for rel in OPTIONAL:
        if (root / rel).is_file():
            lines.append(f"?{hashlib.sha256((root / rel).read_bytes()).hexdigest()}  {rel}")
    (root / "branding/logo/MANIFEST.sha256").write_text("\n".join(lines) + "\n")

def check(root: Path = ROOT) -> list[str]:
    errs: list[str] = []
    mf = root / "branding/logo/MANIFEST.sha256"
    if not mf.is_file():
        return ["branding/logo/MANIFEST.sha256 missing"]
    entries = parse_manifest(mf.read_text())
    listed = {e[0] for e in entries}
    for rel in REQUIRED:
        if rel not in listed:
            errs.append(f"manifest does not list required asset: {rel}")
    for rel, digest, optional in entries:
        p = root / rel
        if not p.is_file():
            if not optional:
                errs.append(f"missing asset: {rel}")
            continue
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            errs.append(f"hash mismatch (asset changed without manifest update): {rel}")
        try:
            if rel.endswith(".png"):
                w, h, ctype = png_info(data)
                if w != h and "wallpaper" not in rel:
                    errs.append(f"{rel}: not square ({w}x{h})")
                if "hicolor/" in rel and (w, h) != (int(rel.split("hicolor/")[1].split("x")[0]),) * 2:
                    errs.append(f"{rel}: size {w}x{h} does not match its directory")
                needs_alpha = ("/logo/" in rel and "on-dark" not in rel) or any(k in rel for k in ("hicolor/", "pixmaps/", "plymouth"))
                if needs_alpha and ctype != 6:
                    errs.append(f"{rel}: expected RGBA PNG")
            elif rel.endswith(".jpg"):
                w, h = jpeg_size(data)
                m = re.search(r"(\d+)x(\d+)\.jpg$", rel)
                if m and (w, h) != (int(m.group(1)), int(m.group(2))):
                    errs.append(f"{rel}: size {w}x{h} does not match its name")
            elif rel.endswith(".svg") and b"<svg" not in data:
                errs.append(f"{rel}: not an SVG")
        except ValueError as e:
            errs.append(f"{rel}: {e}")
    return errs

if __name__ == "__main__":
    if "--update" in sys.argv:
        generate()
    errs = check()
    for e in errs:
        print("FAIL:", e)
    print("branding validation:", "FAILED" if errs else "OK")
    sys.exit(1 if errs else 0)
