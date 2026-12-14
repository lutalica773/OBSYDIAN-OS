#!/usr/bin/env python3
"""OBSYDIAN Recovery (command line): inspect and repair an OBSYDIAN OS installation without touching user data.

  obsydian-recovery status                 show booted / staged / rollback deployments
  obsydian-recovery rollback [--yes]       boot the previous deployment next time (needs root; shows what changes first)
  obsydian-recovery diagnostics [--out D]  collect a support bundle (system state only, never home directories)
  obsydian-recovery check-boot             inspect the boot partitions and firmware entries (read-only)
  obsydian-recovery reinstall-help         how to reinstall from the installer ISO while keeping /var (user data)

Only fixed, allow-listed commands are run (no shell). Output is English; localization follows the shared i18n catalog.
"""
from __future__ import annotations
import argparse
import json
import os
import subprocess
import sys
import tarfile
import tempfile
import time
from pathlib import Path

DIAG_COMMANDS: dict[str, list[str]] = {
    "bootc-status.json": ["bootc", "status", "--json"],
    "ostree-admin-status.txt": ["ostree", "admin", "status"],
    "os-release.txt": ["cat", "/usr/lib/os-release"],
    "failed-units.txt": ["systemctl", "--failed", "--no-pager"],
    "journal-errors-this-boot.txt": ["journalctl", "-b", "-p", "err", "--no-pager", "-q"],
    "journal-errors-previous-boot.txt": ["journalctl", "-b", "-1", "-p", "err", "--no-pager", "-q"],
    "block-devices.txt": ["lsblk", "-o", "NAME,SIZE,FSTYPE,TYPE,MOUNTPOINTS,LABEL"],
    "mounts.txt": ["findmnt", "--real"],
    "selinux.txt": ["getenforce"],
    "kernel-cmdline.txt": ["cat", "/proc/cmdline"],
    "efi-entries.txt": ["efibootmgr", "-v"],
    "network.txt": ["ip", "-brief", "address"],
}

class Runner:
    def run(self, cmd: list[str], timeout: int = 60) -> tuple[int, str]:
        try:
            r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            return r.returncode, (r.stdout + (r.stderr if r.returncode else "")).strip()
        except FileNotFoundError:
            return 127, f"{cmd[0]}: not installed"
        except subprocess.TimeoutExpired:
            return 124, f"{cmd[0]}: timed out"

def parse_status(raw: str) -> dict:
    d = json.loads(raw)["status"]
    def ref(x):
        if not x:
            return None
        img = x.get("image", {}).get("image", {})
        return {"image": img.get("image"), "version": x.get("image", {}).get("version"),
                "digest": x.get("image", {}).get("imageDigest")}
    return {"booted": ref(d.get("booted")), "staged": ref(d.get("staged")), "rollback": ref(d.get("rollback"))}

def cmd_status(run: Runner, out) -> int:
    rc, raw = run.run(["bootc", "status", "--json"])
    if rc != 0:
        print(f"Cannot read deployment status ({raw}). Run as root: sudo obsydian-recovery status", file=out)
        return 1
    try:
        st = parse_status(raw)
    except (ValueError, KeyError) as e:
        print(f"Unexpected bootc output: {e}", file=out)
        return 1
    for k in ("booted", "staged", "rollback"):
        v = st[k]
        print(f"{k:9}: " + (f"{v['image']} ({v['digest'] or 'no digest'})" if v else "none"), file=out)
    print("Rollback available: " + ("yes" if st["rollback"] else "no (no previous deployment is kept)"), file=out)
    return 0

def cmd_rollback(run: Runner, out, yes: bool, is_root: bool) -> int:
    rc, raw = run.run(["bootc", "status", "--json"])
    if rc != 0:
        print(f"Cannot read deployment status: {raw}", file=out)
        return 1
    st = parse_status(raw)
    if not st["rollback"]:
        print("Nothing to roll back to: there is no previous deployment.", file=out)
        return 1
    print("This will make the next boot use the previous deployment:", file=out)
    print(f"  current : {st['booted']['image'] if st['booted'] else 'unknown'}", file=out)
    print(f"  rollback: {st['rollback']['image']}", file=out)
    print("Your files in /home and /var are not changed.", file=out)
    if not yes:
        print("Re-run with --yes to apply.", file=out)
        return 2
    if not is_root:
        print("Root is required. Use OBSYDIAN Administrative Mode or: sudo obsydian-recovery rollback --yes", file=out)
        return 1
    rc, o = run.run(["bootc", "rollback"], timeout=300)
    print(o or ("Rollback staged. Reboot to use the previous deployment." if rc == 0 else "bootc rollback failed"), file=out)
    return 0 if rc == 0 else 1

def cmd_diagnostics(run: Runner, out, outdir: Path, now: float | None = None) -> int:
    outdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S", time.gmtime(now if now is not None else time.time()))
    bundle = outdir / f"obsydian-diagnostics-{stamp}.tar.gz"
    with tempfile.TemporaryDirectory() as td:
        for name, cmd in DIAG_COMMANDS.items():
            rc, text = run.run(cmd)
            (Path(td) / name).write_text(f"$ {' '.join(cmd)}\n[exit {rc}]\n{text}\n")
        with tarfile.open(bundle, "w:gz") as tf:
            for p in sorted(Path(td).iterdir()):
                tf.add(p, arcname=f"obsydian-diagnostics/{p.name}")
    print(f"Diagnostics written to {bundle}", file=out)
    print("Contains system state and logs only; review before sharing (logs can contain hostnames and usernames).", file=out)
    return 0

def cmd_check_boot(run: Runner, out) -> int:
    problems = 0
    for mp in ("/boot", "/boot/efi"):
        rc, o = run.run(["findmnt", "-no", "SOURCE,FSTYPE,OPTIONS", mp])
        print(f"{mp}: " + (o if rc == 0 else "NOT MOUNTED"), file=out)
        problems += rc != 0
    rc, o = run.run(["efibootmgr", "-v"])
    print("Firmware boot entries:\n" + (o if rc == 0 else f"  unavailable ({o})"), file=out)
    print("Result: " + ("boot partitions look mounted" if problems == 0 else f"{problems} problem(s) found: boot partitions missing"), file=out)
    return 0 if problems == 0 else 1

REINSTALL_HELP = """\
Reinstall from the OBSYDIAN OS installer ISO without losing user data:
  1. Boot the installer ISO (UEFI) and choose the installation destination.
  2. Select the existing disk and choose "Custom" storage. Keep the existing /home or /var data volume and reformat only the
     system (boot + root) partitions. Never choose "Erase all" if you want to keep your files.
  3. Back up first when possible: reinstalling is a destructive operation on whatever you mark for formatting.
Encrypted disks: unlock the volume in the installer's storage screen (it asks for the passphrase) before assigning mount points.
This tool does not repartition or format anything.
"""

def main(argv: list[str] | None = None, run: Runner | None = None, out=None) -> int:
    run, out = run or Runner(), out or sys.stdout
    ap = argparse.ArgumentParser(prog="obsydian-recovery", description="OBSYDIAN Recovery")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    r = sub.add_parser("rollback"); r.add_argument("--yes", action="store_true")
    d = sub.add_parser("diagnostics"); d.add_argument("--out", default="/var/tmp")
    sub.add_parser("check-boot")
    sub.add_parser("reinstall-help")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        return cmd_status(run, out)
    if a.cmd == "rollback":
        return cmd_rollback(run, out, a.yes, os.geteuid() == 0)
    if a.cmd == "diagnostics":
        return cmd_diagnostics(run, out, Path(a.out))
    if a.cmd == "check-boot":
        return cmd_check_boot(run, out)
    print(REINSTALL_HELP, file=out)
    return 0

if __name__ == "__main__":
    sys.exit(main())
