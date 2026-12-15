#!/usr/bin/env python3
"""Verify that a file is a genuine bootable installer ISO (ISO9660 + El Torito, UEFI-bootable) and write its SHA256 + manifest.

Checks (all structural; booting is verified separately by iso_install_test.py):
  ISO9660 primary volume, volume label, El Torito boot catalog, a UEFI (0xEF) boot entry, kernel + initrd for network-less
  installer boot, plausible size. Never reports success for a non-ISO (e.g. a renamed qcow2/vdi).
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from pathlib import Path

import pycdlib

MIN_ISO_BYTES = 64 * 1024 * 1024           # a real installer with an embedded OS image is gigabytes; this only rejects stubs
PLATFORM = {0: "BIOS", 1: "PowerPC", 2: "Mac", 0xEF: "UEFI"}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def _all_paths(iso: pycdlib.PyCdlib) -> set[str]:
    out = set()
    use_rr = iso.has_rock_ridge()
    kw = {"rr_path": "/"} if use_rr else {"iso_path": "/"}
    for dirpath, dirs, files in iso.walk(**kw):
        for n in files:
            out.add(f"{dirpath.rstrip('/')}/{n}".lower())
    return out

def inspect(path: Path, expect_label_prefix: str = "OBSYDIAN") -> dict:
    rep: dict = {"file": path.name, "size_bytes": path.stat().st_size, "checks": {}, "errors": []}
    def check(name, ok, detail=""):
        rep["checks"][name] = {"ok": bool(ok), "detail": str(detail)}
        if not ok:
            rep["errors"].append(f"{name}: {detail}")
    with path.open("rb") as f:
        magic = f.read(4)
    check("not_a_disk_image_in_disguise", magic not in (b"QFI\xfb", b"<<< ", b"KDMV") and not magic.startswith(b"conectix"),
          f"first bytes {magic!r}")
    check("size_plausible", rep["size_bytes"] >= MIN_ISO_BYTES, f"{rep['size_bytes']} bytes")
    iso = pycdlib.PyCdlib()
    try:
        iso.open(str(path))
    except Exception as e:                                  # noqa: BLE001 - any parse failure means "not a valid ISO9660"
        check("iso9660_parses", False, f"{type(e).__name__}: {e}")
        return rep
    try:
        check("iso9660_parses", True)
        label = iso.pvd.volume_identifier.decode(errors="replace").strip()
        rep["volume_label"] = label
        check("volume_label_valid", 0 < len(label) <= 32, label)
        # The label is chosen by bootc-image-builder; branding it is desirable but must not fail the build.
        rep["label_branded"] = label.upper().startswith(expect_label_prefix)
        bc = iso.eltorito_boot_catalog
        check("el_torito_boot_catalog_present", bc is not None, "no boot catalog")
        platforms = []
        if bc is not None:
            platforms.append(PLATFORM.get(bc.validation_entry.platform_id, hex(bc.validation_entry.platform_id)))
            for sec in bc.sections:
                platforms.append(PLATFORM.get(sec.platform_id, hex(sec.platform_id)))
        rep["boot_platforms"] = platforms
        check("uefi_boot_entry_present", "UEFI" in platforms, f"platforms: {platforms}")
        paths = _all_paths(iso)
        for want in ("/images/pxeboot/vmlinuz", "/images/pxeboot/initrd.img"):
            check(f"has{want}", want in paths, "missing")
        rep["has_efi_dir"] = any(p.startswith("/efi/boot/") for p in paths)
    finally:
        iso.close()
    return rep

def write_outputs(iso_path: Path, report: dict, out_dir: Path, version: str, extra: dict | None = None) -> None:
    digest = sha256_file(iso_path)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / f"{iso_path.name}.sha256").write_text(f"{digest}  {iso_path.name}\n")
    manifest = {"name": "OBSYDIAN OS installer ISO", "version": version, "file": iso_path.name,
                "size_bytes": report["size_bytes"], "sha256": digest, "volume_label": report.get("volume_label"), "label_branded": report.get("label_branded"),
                "boot_platforms": report.get("boot_platforms"), **(extra or {})}
    (out_dir / "iso-manifest.json").write_text(json.dumps(manifest, indent=2) + "\n")
    report["sha256"] = digest
    (out_dir / "iso-structure-report.json").write_text(json.dumps(report, indent=2) + "\n")

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("iso")
    ap.add_argument("--out-dir", default="iso-report")
    ap.add_argument("--version", default="0.0.0-dev")
    ap.add_argument("--extra", default="{}", help="JSON object merged into the manifest (base image digest, commit, ...)")
    a = ap.parse_args()
    p = Path(a.iso)
    rep = inspect(p)
    write_outputs(p, rep, Path(a.out_dir), a.version, json.loads(a.extra))
    for k, v in rep["checks"].items():
        print(("PASS " if v["ok"] else "FAIL ") + k, "" if v["ok"] else v["detail"])
    print("ISO structure:", "OK" if not rep["errors"] else "FAILED", "| sha256", rep["sha256"][:16])
    return 1 if rep["errors"] else 0

if __name__ == "__main__":
    sys.exit(main())
