#!/usr/bin/env python3
"""Boot the image with a virtual display and capture real screenshots: boot splash frames, login screen,
desktop (panels, dock, wallpaper) and the open application launcher. Also records environment facts (recon).

CI-only runtime changes (autologin) are written to /etc of the throw-away VM copy; the image is not modified.
"""
from __future__ import annotations
import argparse
import json
import shlex
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from vm_verify import VM  # noqa: E402

RECON = [
    ("packages", "rpm -q plasma-desktop plasma-workspace sddm plasma-login-manager kwin breeze-icon-theme kf6-kconfig-core 2>&1"),
    ("display_manager_unit", "systemctl cat display-manager.service 2>&1 | head -20"),
    ("themes_dirs", "ls /usr/share/sddm/themes /usr/share/plasma/look-and-feel /usr/share/plasma/desktoptheme 2>&1"),
    ("sessions", "ls /usr/share/wayland-sessions /usr/share/xsessions 2>&1"),
    ("kdeglobals", "cat /etc/xdg/kdeglobals 2>&1"),
    ("launcher_apps", "ls /usr/share/applications | grep -iE 'dolphin|firefox|konsole|systemsettings|discover|steam'"),
    ("plasma_version", "plasmashell --version 2>&1"),
    ("locale", "locale 2>&1 | head -3; localectl status 2>&1 | head -4"),
    ("failed_units", "systemctl --failed --no-legend --plain 2>&1"),
    ("login_manager_files", "rpm -ql plasma-login-manager 2>&1 | head -80"),
    ("login_manager_dirs", "ls -R /etc/plasmalogin* /usr/lib/plasmalogin* /usr/share/plasmalogin* 2>&1 | head -80"),
    ("login_manager_conf", "cat /etc/plasmalogin.conf /usr/lib/plasmalogin/defaults.conf 2>&1 | head -150"),
    ("login_manager_readme", "head -150 /usr/share/doc/plasma-login-manager/README.md 2>&1"),
    ("login_manager_state", "sudo -n ls -laR /var/lib/plasmalogin 2>&1 | head -60"),
    ("login_wallpaper_service", "cat /usr/lib/systemd/user/plasma-wallpaper.service 2>&1; plasma-login-wallpaper --help 2>&1 | head -30"),
    ("setup_units", "systemctl list-unit-files 2>&1 | grep -iE 'setup|initial|plasmalogin|sddm'"),
]
AUTOLOGIN = r"[Autologin]\nUser=obsydian\nSession=plasma\n"
CONF_DIRS = ["/etc/plasmalogin.conf.d", "/usr/lib/plasmalogin.conf.d", "/etc/sddm.conf.d"]

class DesktopVM(VM):
    def start(self) -> None:
        self.boots += 1
        accel, cpu = ("kvm", "host") if self.kvm else ("tcg", "max")
        self.mon = self.work / f"mon{self.boots}.sock"
        args = ["qemu-system-x86_64", "-machine", f"q35,accel={accel}", "-cpu", cpu, "-smp", "2", "-m", "4096",
                "-drive", f"if=pflash,format=raw,readonly=on,file={self.ovmf_code}",
                "-drive", f"if=pflash,format=raw,file={self.vars}",
                "-drive", f"file={self.disk},if=virtio,format=qcow2",
                "-nic", f"user,model=virtio-net-pci,hostfwd=tcp::{self.port}-:22",
                "-device", "virtio-vga", "-display", "none", "-usb", "-device", "usb-kbd",
                "-monitor", f"unix:{self.mon},server,nowait",
                "-serial", f"file:{self.work}/serial-{self.boots}.log"]
        self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=open(self.work / f"qemu-{self.boots}.err", "w"))
        for _ in range(50):
            if self.mon.exists():
                break
            time.sleep(0.1)

    def hmp(self, cmd: str, settle: float = 1.0) -> None:
        s = socket.socket(socket.AF_UNIX)
        s.settimeout(5)
        s.connect(str(self.mon))
        try:
            s.recv(4096)
            s.sendall((cmd + "\n").encode())
            time.sleep(settle)
            s.settimeout(1)
            try:
                s.recv(4096)
            except socket.timeout:
                pass
        finally:
            s.close()

    def shot(self, path: Path) -> bool:
        try:
            self.hmp(f"screendump {path} -f png", 2.0)
        except OSError:
            return False
        return path.is_file() and path.stat().st_size > 1000

def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--disk", required=True)
    ap.add_argument("--key", required=True)
    ap.add_argument("--outdir", default="screenshots")
    ap.add_argument("--port", type=int, default=2223)
    ap.add_argument("--boot-timeout", type=int, default=600)
    ap.add_argument("--ovmf-code", default="/usr/share/OVMF/OVMF_CODE_4M.fd")
    ap.add_argument("--ovmf-vars", default="/usr/share/OVMF/OVMF_VARS_4M.fd")
    a = ap.parse_args()
    out = Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
    work = Path(tempfile.mkdtemp(prefix="obsydian-shots-"))
    vm = DesktopVM(a.disk, a.key, a.port, work, a.ovmf_code, a.ovmf_vars)
    steps: list[dict] = []
    def rec(name, ok, detail=""):
        steps.append({"step": name, "ok": bool(ok), "detail": str(detail)[:300]})
        print(("PASS " if ok else "FAIL ") + name, detail if not ok else "")
    try:
        vm.start()
        t0, n, up = time.time(), 0, False
        while time.time() - t0 < a.boot_timeout:                    # boot-splash frames while waiting for SSH
            if vm.shot(out / f"boot-{n:02d}.png"):
                n += 1
            rc, _ = vm.ssh("obsydian", "true", timeout=10)
            if rc == 0:
                up = True
                break
            time.sleep(2)
        rec("boot_frames_captured", n > 0, f"{n} frames")
        rec("ssh_up", up)
        if not up:
            return 1
        recon = []
        for name, cmd in RECON:
            rc, o = vm.ssh("obsydian", cmd, timeout=60)
            recon.append(f"### {name} (rc={rc})\n{o}\n")
        (out / "recon.txt").write_text("\n".join(recon))
        time.sleep(20)
        rec("login_screen_initial", vm.shot(out / "login-initial.png"))
        dirs = " ".join(CONF_DIRS)
        cmd = ("for d in " + dirs + "; do mkdir -p $d; printf '" + AUTOLOGIN + "' > $d/zz-ci-autologin.conf; done; "
               "systemctl restart display-manager")
        rc, o = vm.ssh("citest", "sudo -n sh -c " + shlex.quote(cmd), timeout=90)
        rec("login_manager_autologin_enabled_for_capture", rc == 0, o)
        started = False
        for _ in range(60):
            rc, o = vm.ssh("obsydian", "pgrep -u obsydian -x plasmashell", timeout=10)
            if rc == 0:
                started = True
                break
            time.sleep(4)
        rec("plasmashell_running", started)
        diag = []
        rc3, o3 = vm.ssh("obsydian", "cat ~/.config/plasma-org.kde.plasma.desktop-appletsrc 2>&1 | head -220", timeout=60)
        diag.append(f"### appletsrc (what Plasma actually stored from our layout script)\n{o3}\n")
        rc3, o3 = vm.ssh("obsydian", "ps -eo pid,ppid,etime,cmd | grep -i '[w]elcome'; echo; systemctl --user list-units --no-legend 2>&1 | grep -iE 'welcome|setup'; echo; journalctl --user -b --no-pager 2>&1 | grep -i welcome | tail -15; echo; cat ~/.config/plasma-welcomerc /etc/xdg/plasma-welcomerc 2>&1", timeout=60)
        diag.append(f"### what launched the welcome app\n{o3}\n")
        rc3, o3 = vm.ssh("obsydian", "ls ~/.config/autostart /etc/xdg/autostart 2>&1; cat /etc/xdg/autostart/org.kde.plasma-welcome.desktop 2>&1", timeout=30)
        diag.append(f"### autostart\n{o3}\n")
        for name, c in (("loginctl", "loginctl list-sessions --no-legend 2>&1"),
                        ("login_manager_journal", "sudo -n journalctl -b -u display-manager --no-pager 2>&1 | tail -80"),
                        ("session_journal", "sudo -n journalctl -b --no-pager 2>&1 | grep -iE 'plasma|kwin|autologin|session' | tail -60")):
            rc2, o2 = vm.ssh("citest" if "sudo" in c else "obsydian", c, timeout=60)
            diag.append(f"### {name}\n{o2}\n")
        (out / "diagnostics.txt").write_text("\n".join(diag))
        time.sleep(45 if started else 5)
        rec("desktop_screenshot", vm.shot(out / "desktop.png"))
        vm.hmp("sendkey meta_l", 0.5)
        time.sleep(6)
        rec("launcher_screenshot", vm.shot(out / "launcher-open.png"))
        vm.hmp("sendkey esc", 0.5)
        cleanup = ("rm -f " + " ".join(d + "/zz-ci-autologin.conf" for d in CONF_DIRS)
                   + "; loginctl terminate-user obsydian; systemctl restart display-manager")
        vm.ssh("citest", "sudo -n sh -c " + shlex.quote(cleanup), timeout=60)
        time.sleep(30)
        rec("login_screen_after_logout", vm.shot(out / "login-after-logout.png"))
        vm.ssh("citest", "sudo -n systemctl poweroff", timeout=20)
        vm.wait_exit(120)
    finally:
        if vm.alive():
            vm.hard_kill()
        (out / "capture-report.json").write_text(json.dumps({"steps": steps}, indent=2))
    return 0 if all(s["ok"] for s in steps) else 1

if __name__ == "__main__":
    sys.exit(main())
