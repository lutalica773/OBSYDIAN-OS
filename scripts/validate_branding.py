#!/usr/bin/env python3
"""Static brand-asset validation: PNG structure and sha256 manifest (integrity of source and installed copies)."""
from __future__ import annotations
import hashlib
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "branding/logo/MANIFEST.sha256"

def parse_manifest(text: str) -> list[tuple[str, str, bool]]:
    out = []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        digest, path = line.split(None, 1)
        optional = digest.startswith("?")
        out.append((path.strip(), digest.lstrip("?"), optional))
    return out

def png_info(data: bytes) -> tuple[int, int, int]:
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    w, h, _depth, ctype = struct.unpack(">IIBB", data[16:26])
    return w, h, ctype

def check(root: Path = ROOT) -> list[str]:
    errs: list[str] = []
    mf = root / "branding/logo/MANIFEST.sha256"
    if not mf.is_file():
        return ["branding/logo/MANIFEST.sha256 missing"]
    for rel, digest, optional in parse_manifest(mf.read_text()):
        p = root / rel
        if not p.is_file():
            if not optional:
                errs.append(f"missing asset: {rel}")
            continue
        data = p.read_bytes()
        if hashlib.sha256(data).hexdigest() != digest:
            errs.append(f"hash mismatch (asset changed without manifest update): {rel}")
        try:
            w, h, ctype = png_info(data)
        except ValueError as e:
            errs.append(f"{rel}: {e}")
            continue
        if w != h:
            errs.append(f"{rel}: not square ({w}x{h})")
        if "hicolor/" in rel:
            size = int(rel.split("hicolor/")[1].split("x")[0])
            if (w, h) != (size, size):
                errs.append(f"{rel}: size {w}x{h} does not match directory {size}")
        if "on-dark" not in rel and ctype != 6:
            errs.append(f"{rel}: expected RGBA PNG")
    return errs

def update(root: Path = ROOT) -> None:
    lines = ["# sha256 manifest of OBSYDIAN brand assets. \"?\" = optional (present only after boot-splash step)."]
    for rel, _d, optional in parse_manifest((root / "branding/logo/MANIFEST.sha256").read_text()):
        p = root / rel
        if p.is_file():
            lines.append(f"{'?' if optional else ''}{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    (root / "branding/logo/MANIFEST.sha256").write_text("\n".join(lines) + "\n")

if __name__ == "__main__":
    if "--update" in sys.argv:
        update()
    errs = check()
    for e in errs:
        print("FAIL:", e)
    print("branding validation:", "FAILED" if errs else "OK")
    sys.exit(1 if errs else 0)
