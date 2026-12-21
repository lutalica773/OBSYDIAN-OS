#!/usr/bin/env python3
"""Full VM verification of an OBSYDIAN OS bootc disk image (run in CI, needs qemu + ssh).

Phases: boot -> baseline suite -> reboot -> update (bootc switch) -> rollback -> power loss while staging ->
recovery + completed update -> clean shutdown. Every phase re-runs the branding/security/stability suite.
Nothing is reported as passed unless it was executed and observed.
"""
from __future__ import annotations
import argparse
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, asdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from validate_branding import parse_manifest  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "branding/logo/MANIFEST.sha256"
BOOT_ID = "cat /proc/sys/kernel/random/boot_id"

@dataclass
class Check:
    name: str
    status: str          # pass | fail | info | skip
    detail: str = ""

def parse_sha_output(out: str) -> dict[str, str]:
    """Parse lines 'HASH  /path' or 'MISSING /path'."""
    res: dict[str, str] = {}
    for line in out.splitlines():
        parts = line.split()
        if len(parts) == 2:
            res[parts[1]] = "MISSING" if parts[0] == "MISSING" else parts[0]
    return res

def installed_path(rel: str) -> str | None:
    pre = "build/image/files/"
    return "/" + rel[len(pre):] if rel.startswith(pre) else None

def booted_image(status_json: str) -> str:
    try:
        d = json.loads(status_json)
        return d["status"]["booted"]["image"]["image"]["image"]
    except (ValueError, KeyError, TypeError):
        return ""

def has_staged(status_json: str) -> bool:
    try:
        return json.loads(status_json)["status"].get("staged") is not None
    except (ValueError, KeyError, TypeError):
        return False

def overall(phases: list[dict]) -> bool:
    return all(p["status"] == "pass" for p in phases if p["status"] != "not_implemented")

class VM:
    def __init__(self, disk: str, key: str, port: int, work: Path, ovmf_code: str, ovmf_vars: str):
        self.key, self.port, self.work = key, port, work
        self.disk = work / "disk.qcow2"
        shutil.copy(disk, self.disk)
        self.vars = work / "vars.fd"
        shutil.copy(ovmf_vars, self.vars)
        self.ovmf_code = ovmf_code
        self.kvm = os.access("/dev/kvm", os.W_OK)
        self.proc: subprocess.Popen | None = None
        self.boots = 0

    def start(self) -> None:
        self.boots += 1
        accel, cpu = ("kvm", "host") if self.kvm else ("tcg", "max")
        args = ["qemu-system-x86_64", "-machine", f"q35,accel={accel}", "-cpu", cpu, "-smp", "2", "-m", "4096",
                "-drive", f"if=pflash,format=raw,readonly=on,file={self.ovmf_code}",
                "-drive", f"if=pflash,format=raw,file={self.vars}",
                "-drive", f"file={self.disk},if=virtio,format=qcow2",
                "-nic", f"user,model=virtio-net-pci,hostfwd=tcp::{self.port}-:22",
                "-display", "none", "-monitor", "none",
                "-serial", f"file:{self.work}/serial-{self.boots}.log"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=open(self.work / f"qemu-{self.boots}.err", "w"))

    def alive(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def ssh(self, user: str, cmd: str, timeout: int = 90) -> tuple[int, str]:
        a = ["ssh", "-i", self.key, "-p", str(self.port), "-o", "StrictHostKeyChecking=no",
             "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-o", "LogLevel=ERROR",
             "-o", "ConnectTimeout=5", f"{user}@127.0.0.1", cmd]
        try:
            r = subprocess.run(a, capture_output=True, text=True, timeout=timeout)
            return r.returncode, (r.stdout + (("\n" + r.stderr) if r.returncode and r.stderr else "")).strip()
        except subprocess.TimeoutExpired:
            return 255, "ssh timeout"

    def wait_ssh(self, timeout: int, not_boot_id: str | None = None) -> str:
        end = time.time() + timeout
        while time.time() < end:
            if not self.alive():
                raise RuntimeError("qemu exited unexpectedly")
            rc, out = self.ssh("obsydian", BOOT_ID, timeout=15)
            if rc == 0 and out and out != not_boot_id:
                return out
            time.sleep(4)
        raise TimeoutError(f"no SSH (new boot) within {timeout}s")

    def hard_kill(self) -> None:           # simulates sudden power loss
        if self.proc:
            self.proc.kill()
            self.proc.wait()

    def wait_exit(self, timeout: int) -> bool:
        try:
            self.proc.wait(timeout=timeout)
            return True
        except subprocess.TimeoutExpired:
            return False

def suite(vm, marker: tuple[str, ...], entries) -> list[Check]:
    c: list[Check] = []
    def add(name, ok, detail=""):
        c.append(Check(name, "pass" if ok else "fail", "" if ok else str(detail)[:300]))
    def info(name, detail):
        c.append(Check(name, "info", str(detail)[:300]))
    rc, out = vm.ssh("obsydian", "grep ^NAME= /etc/os-release")
    add("os_name", rc == 0 and out == 'NAME="OBSYDIAN OS"', out)
    rc, out = vm.ssh("obsydian", "grep ^LOGO= /etc/os-release")
    add("os_release_logo", rc == 0 and out == "LOGO=obsydian-logo", out)
    rc, out = vm.ssh("obsydian", "grep ^OBSYDIAN_UPSTREAM_BASE= /usr/lib/os-release")
    add("upstream_attribution_present", rc == 0 and "OBSYDIAN_UPSTREAM_BASE=" in out, out)
    rc, out = vm.ssh("obsydian", "getenforce")
    add("selinux_enforcing", rc == 0 and out == "Enforcing", out)
    rc, out = vm.ssh("obsydian", "grep -qw enforcing=1 /proc/cmdline && echo yes")
    add("kernel_cmdline_enforcing", out == "yes", out)
    rc, out = vm.ssh("obsydian", "findmnt -no OPTIONS -T /usr")
    add("usr_read_only", rc == 0 and "ro" in out.split(","), out)
    rc, out = vm.ssh("obsydian", "id -nG")
    add("standard_user_not_wheel", rc == 0 and "wheel" not in out.split(), out)
    rc, out = vm.ssh("obsydian", "sudo -n true")
    add("standard_user_no_sudo", rc != 0, "sudo unexpectedly succeeded")
    rc, out = vm.ssh("obsydian", "systemctl is-system-running --wait", timeout=180)
    add("system_running", out in ("running", "degraded"), out)
    rc, out = vm.ssh("obsydian", "systemctl --failed --no-legend --plain | awk '{print $1}' | tr '\\n' ' '")
    info("failed_units", out or "none")
    # brand asset integrity: installed copies must be byte-identical to the repository sources
    paths = {}
    for rel, digest, optional in entries:
        ip = installed_path(rel)
        if ip:
            paths[ip] = (digest, optional)
    cmd = "for f in " + " ".join(shlex.quote(p) for p in paths) + "; do if [ -e $f ]; then sha256sum $f; else echo MISSING $f; fi; done"
    rc, out = vm.ssh("obsydian", cmd)
    got = parse_sha_output(out)
    for ip, (digest, optional) in paths.items():
        g = got.get(ip, "MISSING")
        if g == "MISSING" and optional:
            c.append(Check(f"brand_asset:{ip}", "skip", "optional asset not in this image"))
        else:
            add(f"brand_asset:{ip}", g == digest, f"expected {digest[:12]} got {g[:12]}")
    rc, out = vm.ssh("obsydian", "test -d /usr/share/plymouth/themes/obsydian && echo yes")
    if out == "yes":
        rc, out = vm.ssh("citest", "sudo -n sh -c 'lsinitrd /usr/lib/modules/*/initramfs.img | grep -c plymouth/themes/obsydian'", timeout=120)
        add("boot_splash_in_initramfs", rc == 0 and out.strip().isdigit() and int(out.strip()) > 0, out)
        rc, out = vm.ssh("obsydian", "grep -q '^Theme=obsydian' /etc/plymouth/plymouthd.conf && echo yes")
        add("plymouth_default_theme", out == "yes", out)
    else:
        c.append(Check("boot_splash_in_initramfs", "skip", "boot splash theme not installed in this image"))
    # desktop identity defaults (look-and-feel, About page, login theme, localization)
    rc, out = vm.ssh("obsydian", "kreadconfig6 --file /etc/xdg/kdeglobals --group KDE --key LookAndFeelPackage")
    add("default_look_and_feel", out == "org.obsydian.desktop", out)
    rc, out = vm.ssh("obsydian", "test -f /usr/share/plasma/look-and-feel/org.obsydian.desktop/contents/layouts/org.kde.plasma.desktop-layout.js && echo yes")
    add("panel_layout_installed", out == "yes", out)
    rc, out = vm.ssh("obsydian", "kreadconfig6 --file /etc/xdg/kcm-about-distrorc --group General --key Name")
    add("about_page_distro_name", out == "OBSYDIAN OS", out)
    rc, out = vm.ssh("obsydian", "grep -c '^Image=file:///usr/share/wallpapers/Obsydian/$' /usr/lib/plasmalogin/defaults.conf")
    add("login_screen_wallpaper_default", out == "1", out)
    rc, out = vm.ssh("obsydian", "grep -c '^Hidden=true' /etc/xdg/autostart/org.kde.plasma-welcome.desktop")
    add("upstream_welcome_autostart_hidden", out == "1", out)
    rc, out = vm.ssh("obsydian", "systemctl cat display-manager.service 2>/dev/null | grep -o 'plasmalogin\\|sddm' | head -1")
    info("display_manager", out or "unknown")
    rc, out = vm.ssh("obsydian", "test -f /usr/share/locale/sl/LC_MESSAGES/obsydian.mo && echo yes")
    add("slovenian_catalog_installed", out == "yes", out)
    # Anaconda (Localization module) rewrites /etc/locale.conf and may quote the value: LANG="en_US.UTF-8"
    rc, out = vm.ssh("obsydian", "grep -h '^LANG=' /etc/locale.conf | tail -1 | tr -d '\"'")
    add("default_language_english", out.strip() == "LANG=en_US.UTF-8", out)
    # image identity / stability
    rc, out = vm.ssh("citest", "sudo -n bootc status --json", timeout=120)
    add("bootc_status_healthy", rc == 0 and booted_image(out) != "", out[:200])
    rc, out = vm.ssh("obsydian", "cat /usr/share/obsydian/ci-marker 2>/dev/null")
    got = out.strip() if rc == 0 else ""                 # "" = no marker file (the release image carries none)
    add("image_version_marker", got in marker, f"expected one of {marker}, got {got!r}")
    rc, out = vm.ssh("obsydian", "df -BM --output=target,size,used,avail / /var /boot /boot/efi 2>/dev/null | tr -s ' ' | tr '\\n' ';'; free -m | awk 'NR==2{print \"RAM total/used MiB:\", $2, $3}'")
    info("disk_and_memory_use", out)
    rc, out = vm.ssh("obsydian", "obsydian-recovery reinstall-help | head -1")
    add("recovery_tool_installed", rc == 0 and "Reinstall" in out, out)
    rc, out = vm.ssh("obsydian", "getent hosts ghcr.io")
    add("network_dns_resolves", rc == 0 and bool(out), out)
    rc, out = vm.ssh("citest", "sudo -n ausearch -m avc -ts boot 2>/dev/null | grep -c 'type=AVC'")
    info("selinux_avc_denials_this_boot", out or "0")
    rc, out = vm.ssh("citest", "sudo -n journalctl -b -p err --no-pager -q | wc -l")
    info("journal_errors_this_boot", out)
    return c

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--disk", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--report", default="verification-report.json")
    ap.add_argument("--registry", default="10.0.2.2:5000")
    ap.add_argument("--boot-timeout", type=int, default=600)
    ap.add_argument("--port", type=int, default=2222)
    ap.add_argument("--baseline-absent", action="store_true",
                    help="installed from the release ISO: the starting image has no ci-marker (updates to v2/v3 do)")
    ap.add_argument("--ovmf-code", default="/usr/share/OVMF/OVMF_CODE_4M.fd")
    ap.add_argument("--ovmf-vars", default="/usr/share/OVMF/OVMF_VARS_4M.fd")
    a = ap.parse_args()
    entries = parse_manifest(MANIFEST.read_text())
    work = Path(tempfile.mkdtemp(prefix="obsydian-verify-"))
    vm = VM(a.disk, a.key, a.port, work, a.ovmf_code, a.ovmf_vars)
    phases: list[dict] = []
    state = {"abort": False, "boot_id": ""}
    T = a.boot_timeout
    base = ("",) if a.baseline_absent else ("1",)
    ref = lambda tag: f"{a.registry}/obsydian-os:{tag}"

    def phase(name, fn):
        t0 = time.time()
        if state["abort"]:
            phases.append({"name": name, "status": "skipped", "note": "earlier phase failed", "checks": [], "seconds": 0})
            return
        checks, note = [], ""
        try:
            checks = fn() or []
            ok = all(ch.status != "fail" for ch in checks)
        except Exception as e:      # noqa: BLE001 - every failure must be reported, never swallowed
            ok, note = False, f"{type(e).__name__}: {e}"
        if not ok:
            state["abort"] = True
        phases.append({"name": name, "status": "pass" if ok else "fail", "note": note,
                       "checks": [asdict(x) for x in checks], "seconds": round(time.time() - t0, 1)})

    def reboot_and_wait():
        vm.ssh("citest", "sudo -n systemctl reboot", timeout=20)
        state["boot_id"] = vm.wait_ssh(T, not_boot_id=state["boot_id"])

    def p_boot():
        vm.start()
        state["boot_id"] = vm.wait_ssh(T)
        return [Check("ssh_up_after_boot", "pass"), Check("accelerator", "info", "kvm" if vm.kvm else "tcg (slow)")]

    def p_baseline(): return suite(vm, base, entries)

    def p_reboot():
        reboot_and_wait()
        return [Check("boot_id_changed", "pass")] + suite(vm, base, entries)

    def p_update():
        rc, out = vm.ssh("citest", f"sudo -n bootc switch --transport registry {ref('v2')}", timeout=900)
        chk = [Check("bootc_switch_v2", "pass" if rc == 0 else "fail", out[-300:] if rc else "")]
        if rc:
            return chk
        rc, out = vm.ssh("citest", "sudo -n bootc status --json", timeout=120)
        chk.append(Check("update_staged", "pass" if has_staged(out) else "fail", out[:200]))
        reboot_and_wait()
        chk += suite(vm, ("2",), entries)
        rc, out = vm.ssh("citest", "sudo -n bootc status --json", timeout=120)
        chk.append(Check("booted_new_image", "pass" if "v2" in booted_image(out) else "fail", booted_image(out)))
        return chk

    def p_rollback():
        rc, out = vm.ssh("citest", "sudo -n bootc rollback", timeout=300)
        chk = [Check("bootc_rollback", "pass" if rc == 0 else "fail", out[-300:] if rc else "")]
        if rc:
            return chk
        reboot_and_wait()
        return chk + suite(vm, base, entries)

    def p_power_loss():
        vm.ssh("citest", f"sudo -n sh -c 'nohup bootc switch --transport registry {ref('v3')} >/tmp/switch.log 2>&1 &'", timeout=30)
        time.sleep(1.5)
        vm.hard_kill()                          # sudden power loss while an update is being staged
        vm.start()
        state["boot_id"] = vm.wait_ssh(T)
        chk = [Check("boots_after_power_loss_during_update", "pass")] + suite(vm, base, entries)
        return chk

    def p_recovery_update():
        rc, out = vm.ssh("citest", f"sudo -n bootc switch --transport registry {ref('v3')}", timeout=900)
        chk = [Check("update_completes_after_interruption", "pass" if rc == 0 else "fail", out[-300:] if rc else "")]
        if rc:
            return chk
        reboot_and_wait()
        return chk + suite(vm, ("3",), entries)

    def p_shutdown():
        vm.ssh("citest", "sudo -n systemctl poweroff", timeout=20)
        ok = vm.wait_exit(180)
        if not ok:
            vm.hard_kill()
        return [Check("clean_poweroff_within_180s", "pass" if ok else "fail")]

    phase("1_boot", p_boot)
    phase("2_baseline_branding_security_stability", p_baseline)
    phase("3_reboot", p_reboot)
    phase("4_update_to_v2", p_update)
    phase("5_rollback_to_v1", p_rollback)
    phase("6_power_loss_during_update", p_power_loss)
    phase("7_recovery_then_update_to_v3", p_recovery_update)
    phase("8_shutdown", p_shutdown)
    phases.append({"name": "recovery_environment", "status": "not_implemented", "checks": [], "seconds": 0,
                   "note": "OBSYDIAN Recovery is a Phase 7 deliverable. Rollback + power-loss recovery above are the substitutes."})
    if vm.alive():
        vm.hard_kill()
    report = {"passed": overall(phases), "accelerator": "kvm" if vm.kvm else "tcg", "phases": phases}
    Path(a.report).write_text(json.dumps(report, indent=2))
    for i in range(1, vm.boots + 1):
        s = work / f"serial-{i}.log"
        if s.exists():
            shutil.copy(s, Path(a.report).with_name(f"serial-boot{i}.log"))
    lines = ["| Phase | Result | Seconds |", "|---|---|---|"] + [f"| {p['name']} | {p['status']} | {p['seconds']} |" for p in phases]
    fails = [f"- {p['name']}: {c['name']} - {c['detail']}" for p in phases for c in p["checks"] if c["status"] == "fail"]
    fails += [f"- {p['name']}: {p['note']}" for p in phases if p.get("note") and p["status"] == "fail"]
    summary = "\n".join(lines + ([""] + ["Failures:"] + fails if fails else []))
    print(summary)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        Path(os.environ["GITHUB_STEP_SUMMARY"]).write_text("## OBSYDIAN OS VM verification\n\n" + summary + "\n")
    return 0 if report["passed"] else 1

if __name__ == "__main__":
    sys.exit(main())
