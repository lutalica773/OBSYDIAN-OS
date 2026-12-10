#!/usr/bin/env python3
"""OBSYDIAN localization tooling: gettext PO catalogs (single source of truth), checker and .mo compiler.

Catalog format: gettext PO, domain "obsydian". English msgids are the source text (default language).
Consumers: C++/QML apps via KDE ki18n, Python services via the stdlib gettext module.
Commands:  check            validate every language against i18n/obsydian.pot
           compile --out D  write D/<lang>/LC_MESSAGES/obsydian.mo for every language
"""
from __future__ import annotations
import argparse
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
I18N = ROOT / "i18n"
DOMAIN = "obsydian"
PLACEHOLDER = re.compile(r"%\d+|%[sd]|\{[A-Za-z_][A-Za-z0-9_]*\}")
BRAND = re.compile(r"OBSYDIAN(?: [A-Z][A-Za-z]*)*|OBSYDI AI")
SHORTENED = re.compile(r"\bOBSYDI\b(?! AI)")

@dataclass
class Entry:
    msgid: str
    msgstr: str
    fuzzy: bool = False

def _unquote(s: str) -> str:
    s = s.strip()
    if not (s.startswith('"') and s.endswith('"')):
        raise ValueError(f"bad PO string: {s!r}")
    return re.sub(r'\\(["\\nt])', lambda m: {"n": "\n", "t": "\t"}.get(m.group(1), m.group(1)), s[1:-1])

def parse_po(text: str) -> list[Entry]:
    entries: list[Entry] = []
    cur: dict | None = None
    field = None
    flags_fuzzy = False
    def flush():
        nonlocal cur, flags_fuzzy
        if cur is not None:                      # only reset the flag when an entry was actually closed
            entries.append(Entry(cur["msgid"], cur.get("msgstr", ""), flags_fuzzy))
            cur, flags_fuzzy = None, False
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            flush(); field = None
            continue
        if line.startswith("#") and cur is not None and field == "msgstr":
            flush(); field = None                # comments after a msgstr start the next entry
        if line.startswith("#,"):
            flags_fuzzy = "fuzzy" in line
            continue
        if line.startswith("#"):
            continue
        if line.startswith("msgid_plural") or line.startswith("msgstr["):
            raise ValueError("plural forms are not used in this catalog yet")
        if line.startswith("msgctxt"):
            raise ValueError("msgctxt is not supported by this tool")
        if line.startswith("msgid "):
            flush(); cur = {"msgid": _unquote(line[6:])}; field = "msgid"
        elif line.startswith("msgstr "):
            if cur is None:
                raise ValueError("msgstr before msgid")
            cur["msgstr"] = _unquote(line[7:]); field = "msgstr"
        elif line.startswith('"'):
            if cur is None or field is None:
                raise ValueError("string continuation outside an entry")
            cur[field] += _unquote(line)
        else:
            raise ValueError(f"unrecognised PO line: {line!r}")
    flush()
    return entries

def check_language(pot: list[Entry], po: list[Entry], lang: str) -> list[str]:
    errs: list[str] = []
    src = {e.msgid for e in pot if e.msgid}
    got = {e.msgid: e for e in po if e.msgid}
    for mid in sorted(src - got.keys()):
        errs.append(f"{lang}: missing translation for {mid!r}")
    for mid in sorted(got.keys() - src):
        errs.append(f"{lang}: stale entry not in template: {mid!r}")
    for mid, e in got.items():
        if mid not in src:
            continue
        if not e.msgstr.strip():
            errs.append(f"{lang}: empty translation for {mid!r}")
            continue
        if e.fuzzy:
            errs.append(f"{lang}: fuzzy translation for {mid!r}")
        if sorted(PLACEHOLDER.findall(mid)) != sorted(PLACEHOLDER.findall(e.msgstr)):
            errs.append(f"{lang}: placeholders differ in {mid!r}")
        if BRAND.findall(mid) != BRAND.findall(e.msgstr):
            errs.append(f"{lang}: brand names must stay unchanged in {mid!r}")
        if SHORTENED.search(e.msgstr):
            errs.append(f"{lang}: 'OBSYDI' is not a permitted short name ({mid!r})")
    return errs

def languages(i18n: Path = I18N) -> dict[str, Path]:
    return {p.stem: p for p in sorted(i18n.glob("*.po"))}

def check(i18n: Path = I18N) -> list[str]:
    pot_path = i18n / f"{DOMAIN}.pot"
    if not pot_path.is_file():
        return [f"missing template {pot_path.name}"]
    pot = parse_po(pot_path.read_text(encoding="utf-8"))
    errs: list[str] = []
    for lang, path in languages(i18n).items():
        errs += check_language(pot, parse_po(path.read_text(encoding="utf-8")), lang)
    return errs

def compile_mo(entries: list[Entry]) -> bytes:
    """Serialise a catalog to the GNU .mo format (little endian, no hash table)."""
    msgs = sorted(((e.msgid.encode(), e.msgstr.encode()) for e in entries if e.msgstr and not e.fuzzy), key=lambda x: x[0])
    n = len(msgs)
    keys = b"\0".join(k for k, _ in msgs) + b"\0"
    vals = b"\0".join(v for _, v in msgs) + b"\0"
    ko, vo, ks, vs = 7 * 4 + 16 * n, 0, [], []
    off = 0
    for k, _ in msgs:
        ks.append((len(k), ko + off)); off += len(k) + 1
    vo = ko + len(keys)
    off = 0
    for _, v in msgs:
        vs.append((len(v), vo + off)); off += len(v) + 1
    out = struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + n * 8, 0, 0)
    out += b"".join(struct.pack("<2I", *x) for x in ks) + b"".join(struct.pack("<2I", *x) for x in vs)
    return out + keys + vals

def compile_all(out: Path, i18n: Path = I18N) -> list[Path]:
    written = []
    for lang, path in languages(i18n).items():
        dest = out / lang / "LC_MESSAGES" / f"{DOMAIN}.mo"
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(compile_mo(parse_po(path.read_text(encoding="utf-8"))))
        written.append(dest)
    return written

def main() -> int:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    c = sub.add_parser("compile"); c.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "check":
        errs = check()
        for e in errs:
            print("FAIL:", e)
        print("i18n check:", "FAILED" if errs else f"OK ({', '.join(languages())})")
        return 1 if errs else 0
    for p in compile_all(Path(a.out)):
        print("wrote", p)
    return 0

if __name__ == "__main__":
    sys.exit(main())
