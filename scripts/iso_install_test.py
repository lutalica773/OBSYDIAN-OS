#!/usr/bin/env python3
"""End-to-end test of the installer ISO in QEMU/OVMF (UEFI):

  1. uefi_boot_iso       boot the ISO as a UEFI CD-ROM, capture screenshots of what the installer shows
  2. unattended_install  boot the ISO's own kernel/initrd with a CI kickstart (wipes the blank virtual disk), wait for power-off
  3. boot_installed      boot the installed disk and run the full vm_verify suite (branding, security, reboot, update, rollback,
                         power loss, shutdown) against the system that Anaconda actually installed

Nothing is faked: each phase reports what it observed. The interactive installer UI is NOT driven here (only screenshots of it).
"""
from __future__ import annotations
import argparse
import http.server
import json
import re
import shlex
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import pycdlib

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render_iso_config as ric  # noqa: E402
from capture_desktop import DesktopVM  # noqa: E402  (QEMU monitor + screendump helper)

HERE = Path(__file__).resolve().parent

def read_from_iso(iso_path: Path, inner: str) -> bytes | None:
    """Read a file from the ISO (Rock Ridge name first, then ISO9660 name)."""
    iso = pycdlib.PyCdlib()
    iso.open(str(iso_path))
    try:
        import io
        for kw in ({"rr_path": inner}, {"iso_path": inner.upper() + ";1"}, {"iso_path": inner.upper() + ".;1"}):
            try:
                buf = io.BytesIO()
                iso.get_file_from_iso_fp(buf, **kw)
                return buf.getvalue()
            except Exception:                                    # noqa: BLE001 - try the next naming scheme
                continue
        return None
    finally:
        iso.close()

def volume_label(iso_path: Path) -> str:
    iso = pycdlib.PyCdlib()
    iso.open(str(iso_path))
    try:
        return iso.pvd.volume_identifier.decode().strip()
    finally:
        iso.close()

def find_ostreecontainer(ks_text: str, resolver=None, seen=None) -> str | None:
    """Find the `ostreecontainer` line, following %include files (bootc-image-builder puts it in /osbuild-base.ks)."""
    seen = set() if seen is None else seen
    for line in ks_text.splitlines():
        if re.match(r"^\s*ostreecontainer\b", line):
            return line.strip()
    if resolver is None:
        return None
    for line in ks_text.splitlines():
        match = re.match(r"^\s*%include\s+(\S+)", line)
        if not match:
            continue
        include = match.group(1)
        for candidate in (include, "/" + Path(include).name):
            if candidate in seen:
                continue
            seen.add(candidate)
            data = resolver(candidate)
            if data is not None:
                found = find_ostreecontainer(data.decode(errors="replace"), resolver, seen)
                if found:
                    return found
    return None

def compose_test_kickstart(embedded_ks: str, registry: str, pubkey: str, local_registry: str, resolver=None, autopart: str = "plain") -> str:
    """CI kickstart = our unattended commands + the `ostreecontainer` line that bootc-image-builder generated for this ISO."""
    line = find_ostreecontainer(embedded_ks, resolver)
    if not line:
        raise RuntimeError("the ISO's embedded kickstart has no ostreecontainer line")
    base = ric.kickstart("test", registry, pubkey, local_registry, autopart)
    first, _, rest = base.partition("\n")
    ks = f"{first}\n{line}\n{rest}"
    ric.validate(ks.replace(line, "# (ostreecontainer line added by bootc-image-builder)"))
    return ks

def kernel_cmdline(label: str, port: int) -> str:
    return (f"inst.stage2=hd:LABEL={label} inst.ks=http://10.0.2.2:{port}/ks.cfg inst.text inst.noverifyssl "
            f"console=ttyS0,115200 rd.live.check=0")

def screen_activity(png: Path) -> float:
    """Fraction of non-black pixels (0..1). Used only to tell 'something is displayed' from a black screen."""
    try:
        from PIL import Image
        im = Image.open(png).convert("L").resize((160, 100))
        px = im.tobytes()
        return sum(1 for p in px if p > 24) / len(px)
    except Exception:                                            # noqa: BLE001
        return 0.0

class _Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a):                                   # keep CI logs short
        pass

def serve(directory: Path) -> tuple[socketserver.TCPServer, int]:
    handler = lambda *a, **k: _Quiet(*a, directory=str(directory), **k)    # noqa: E731
    srv = socketserver.TCPServer(("0.0.0.0", 0), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, srv.server_address[1]

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--iso", required=True)
    ap.add_argument("--key", required=True, help="private key; <key>.pub must exist")
    ap.add_argument("--registry", required=True, help="registry ref baked into the release ISO (used for the interactive kickstart)")
    ap.add_argument("--local-registry", default="10.0.2.2:5000")
    ap.add_argument("--outdir", default="iso-test")
    ap.add_argument("--install-timeout", type=int, default=3000)
    ap.add_argument("--skip-verify", action="store_true")
    ap.add_argument("--skip-uefi", action="store_true", help="skip the screenshot boot (resource probes only need the install)")
    ap.add_argument("--memory-mb", type=int, default=6144, help="RAM of the installer VM (CI default 6144, the tested value)")
    ap.add_argument("--disk-gb", type=int, default=24, help="size of the blank target disk")
    ap.add_argument("--autopart", default="plain", choices=ric.AUTOPART_TYPES, help="partitioning scheme of the CI kickstart (the graphical installer defaults to LVM/btrfs)")
    ap.add_argument("--ovmf-code", default="/usr/share/OVMF/OVMF_CODE_4M.fd")
    ap.add_argument("--ovmf-vars", default="/usr/share/OVMF/OVMF_VARS_4M.fd")
    a = ap.parse_args()
    work = Path(tempfile.mkdtemp(prefix="obsydian-isotest-"))
    try:
        return _run(a, work)
    finally:
        shutil.rmtree(work, ignore_errors=True)          # each run leaves several GB of disk images otherwise

def _run(a, work: Path) -> int:
    iso, out = Path(a.iso), Path(a.outdir)
    out.mkdir(parents=True, exist_ok=True)
    report: dict = {"config": {"memory_mb": a.memory_mb, "disk_gb": a.disk_gb, "autopart": a.autopart}, "phases": []}
    def phase(name, ok, detail="", **extra):
        report["phases"].append({"name": name, "status": "pass" if ok else "fail", "detail": str(detail)[:500], **extra})
        print(("PASS " if ok else "FAIL ") + name, "" if ok else detail)
        (out / "iso-install-report.json").write_text(json.dumps(report, indent=2))
        return ok
    pubkey = Path(a.key + ".pub").read_text()
    label = volume_label(iso)

    # ---- 1. UEFI boot of the ISO itself
    if not a.skip_uefi:
        blank = work / "uefi-probe.qcow2"
        subprocess.run(["qemu-img", "create", "-f", "qcow2", str(blank), "8G"], check=True, capture_output=True)
        vm = DesktopVM(str(blank), a.key, 2224, work, a.ovmf_code, a.ovmf_vars)
        vm.cdrom = iso
        _orig = vm.start
        def start_with_cdrom():
            vm.boots += 1
            accel, cpu = ("kvm", "host") if vm.kvm else ("tcg", "max")
            vm.mon = vm.work / f"mon{vm.boots}.sock"
            args = ["qemu-system-x86_64", "-machine", f"q35,accel={accel}", "-cpu", cpu, "-smp", "2", "-m", "4096",
                    "-drive", f"if=pflash,format=raw,readonly=on,file={vm.ovmf_code}", "-drive", f"if=pflash,format=raw,file={vm.vars}",
                    "-drive", f"file={vm.disk},if=virtio,format=qcow2", "-cdrom", str(iso), "-boot", "order=dc",
                    "-device", "virtio-vga", "-display", "none", "-monitor", f"unix:{vm.mon},server,nowait",
                    "-serial", f"file:{vm.work}/serial-uefi.log"]
            vm.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=open(vm.work / "qemu-uefi.err", "w"))
            for _ in range(50):
                if vm.mon.exists():
                    break
                time.sleep(0.1)
        start_with_cdrom()
        best = 0.0
        for i in range(12):                                           # ~4 minutes of screenshots
            time.sleep(20)
            if not vm.alive():
                break
            png = out / f"installer-uefi-{i:02d}.png"
            if vm.shot(png):
                best = max(best, screen_activity(png))
        alive = vm.alive()
        vm.hard_kill()
        try:
            (out / "installer-uefi-serial.log").write_bytes((vm.work / "serial-uefi.log").read_bytes())
        except OSError:
            pass
        phase("uefi_boot_iso", alive and best > 0.05, f"qemu alive={alive}, max non-black fraction={best:.2f} (review installer-uefi-*.png)")

    # ---- 2. unattended install into a blank disk using the ISO's own kernel + initrd
    emb = read_from_iso(iso, "/osbuild.ks")
    if emb is None:
        phase("embedded_kickstart_found", False, "no /osbuild.ks in the ISO")
        return 1
    (out / "embedded-osbuild.ks").write_bytes(emb)
    try:
        def resolve_include(inner: str):
            data = read_from_iso(iso, inner)
            return data if data is not None else read_from_iso(iso, "/" + Path(inner).name)
        ks = compose_test_kickstart(emb.decode(), a.registry, pubkey, a.local_registry, resolve_include, a.autopart)
    except Exception as e:                                        # noqa: BLE001
        phase("embedded_kickstart_found", False, e)
        return 1
    srvdir = work / "http"; srvdir.mkdir()
    (srvdir / "ks.cfg").write_text(ks)
    (out / "test-kickstart.ks").write_text(ks)
    srv, port = serve(srvdir)
    kern, initrd = work / "vmlinuz", work / "initrd.img"
    for name, dest in (("/images/pxeboot/vmlinuz", kern), ("/images/pxeboot/initrd.img", initrd)):
        data = read_from_iso(iso, name)
        if data is None:
            phase("kernel_initrd_in_iso", False, f"missing {name}")
            return 1
        dest.write_bytes(data)
    disk = work / "installed.qcow2"
    subprocess.run(["qemu-img", "create", "-f", "qcow2", str(disk), f"{a.disk_gb}G"], check=True, capture_output=True)
    vars_copy = work / "install-vars.fd"
    vars_copy.write_bytes(Path(a.ovmf_vars).read_bytes())
    kvm = Path("/dev/kvm").exists() and __import__("os").access("/dev/kvm", __import__("os").W_OK)
    args = ["qemu-system-x86_64", "-machine", f"q35,accel={'kvm' if kvm else 'tcg'}", "-cpu", "host" if kvm else "max",
            "-smp", "4", "-m", str(a.memory_mb),
            "-drive", f"if=pflash,format=raw,readonly=on,file={a.ovmf_code}", "-drive", f"if=pflash,format=raw,file={vars_copy}",
            "-drive", f"file={disk},if=virtio,format=qcow2", "-cdrom", str(iso),
            "-kernel", str(kern), "-initrd", str(initrd), "-append", kernel_cmdline(label, port),
            "-nic", "user,model=virtio-net-pci", "-display", "none", "-monitor", "none", "-serial", f"file:{out}/install-serial.log", "-no-reboot"]
    t0 = time.time()
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=open(out / "install-qemu.err", "w"))
    try:
        rc = proc.wait(timeout=a.install_timeout)
        finished = True
    except subprocess.TimeoutExpired:
        proc.kill(); proc.wait(); rc, finished = -1, False
    srv.shutdown()
    serial = (out / "install-serial.log").read_text(errors="replace") if (out / "install-serial.log").exists() else ""
    crashed = bool(re.search(r"Traceback \(most recent call last\)|anaconda.*(fatal|critical)", serial, re.I))
    nospace = bool(re.search(r"no space left on device|not enough (free )?space|insufficient (disk )?space", serial, re.I))
    phase("unattended_install", finished and rc == 0 and not crashed and not nospace,
          f"finished={finished} exit={rc} seconds={int(time.time()-t0)} crashed_in_log={crashed} out_of_space_in_log={nospace} "
          f"memory_mb={a.memory_mb} disk_gb={a.disk_gb} autopart={a.autopart} (see install-serial.log)")
    if not (finished and rc == 0):
        return 1

    # ---- 3. boot the installed disk and run the full verification suite
    if a.skip_verify:
        return 0
    r = subprocess.run([sys.executable, str(HERE / "vm_verify.py"), "--disk", str(disk), "--key", a.key,
                        "--report", str(out / "installed-system-verification.json"), "--baseline-absent",
                        "--registry", a.local_registry, "--boot-timeout", "900", "--port", "2225"])
    phase("installed_system_verification", r.returncode == 0, f"vm_verify exit {r.returncode} (installed-system-verification.json)")
    return 0 if all(p["status"] == "pass" for p in report["phases"]) else 1

if __name__ == "__main__":
    sys.exit(main())
