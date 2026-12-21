"""Logic tests for the VM verification harness using a scripted fake VM (no QEMU needed)."""
import hashlib
import json
import unittest
from pathlib import Path

import vm_verify as vv
from validate_branding import parse_manifest

ROOT = Path(__file__).resolve().parents[2]
ENTRIES = parse_manifest((ROOT / "branding/logo/MANIFEST.sha256").read_text())

class FakeVM:
    """Answers ssh commands like a healthy OBSYDIAN OS guest; overrides simulate faults."""
    def __init__(self, overrides=None, tamper=False, plymouth=True, marker="1"):
        self.o, self.tamper, self.plymouth, self.marker = overrides or {}, tamper, plymouth, marker
    def ssh(self, user, cmd, timeout=90):
        for k, v in self.o.items():
            if k in cmd:
                return v
        if "grep ^NAME=" in cmd: return 0, 'NAME="OBSYDIAN OS"'
        if "grep ^LOGO=" in cmd: return 0, "LOGO=obsydian-logo"
        if "OBSYDIAN_UPSTREAM_BASE" in cmd: return 0, 'OBSYDIAN_UPSTREAM_BASE="Fedora Linux 44"'
        if cmd == "getenforce": return 0, "Enforcing"
        if "/proc/cmdline" in cmd: return 0, "yes"
        if "findmnt" in cmd: return 0, "ro,relatime"
        if cmd == "id -nG": return 0, "obsydian"
        if "sudo -n true" in cmd: return 1, "sudo: a password is required"
        if "is-system-running" in cmd: return 0, "running"
        if "--failed" in cmd: return 0, ""
        if cmd.startswith("for f in"):
            lines = []
            for rel, digest, opt in ENTRIES:
                ip = vv.installed_path(rel)
                if not ip: continue
                if opt and not self.plymouth: lines.append(f"MISSING {ip}")
                else: lines.append(f"{'0'*64 if self.tamper else digest}  {ip}")
            return 0, "\n".join(lines)
        if "test -d /usr/share/plymouth" in cmd: return 0, "yes" if self.plymouth else ""
        if "lsinitrd" in cmd: return 0, "3"
        if "plymouthd.conf" in cmd: return 0, "yes"
        if "bootc status" in cmd:
            return 0, json.dumps({"status": {"booted": {"image": {"image": {"image": "10.0.2.2:5000/obsydian-os:v2"}}}, "staged": None}})
        if "ci-marker" in cmd: return 0, self.marker
        if "obsydian-recovery" in cmd: return 0, "Reinstall from the OBSYDIAN OS installer ISO"
        if "org.kde.plasma-welcome.desktop" in cmd: return 0, "1"
        if "plasmalogin/defaults.conf" in cmd: return 0, "1"
        if "kreadconfig6 --file /etc/xdg/kdeglobals" in cmd: return 0, "org.obsydian.desktop"
        if "desktop-layout.js" in cmd: return 0, "yes"
        if "kcm-about-distrorc" in cmd: return 0, "OBSYDIAN OS"
        if "zz-obsydian.conf" in cmd: return 0, "yes"
        if "obsydian.mo" in cmd: return 0, "yes"
        if "locale.conf" in cmd: return 0, "LANG=en_US.UTF-8"
        return 0, "0"

def by_name(checks): return {c.name: c for c in checks}

class SuiteTests(unittest.TestCase):
    def test_healthy_guest_passes_everything(self):
        c = vv.suite(FakeVM(), ("1",), ENTRIES)
        self.assertEqual([x.name for x in c if x.status == "fail"], [])
        self.assertIn("brand_asset:/usr/share/pixmaps/obsydian-logo.png", by_name(c))

    def test_tampered_logo_detected(self):
        c = by_name(vv.suite(FakeVM(tamper=True), ("1",), ENTRIES))
        self.assertEqual(c["brand_asset:/usr/share/pixmaps/obsydian-logo.png"].status, "fail")

    def test_selinux_permissive_detected(self):
        c = by_name(vv.suite(FakeVM({"getenforce": (0, "Permissive")}), ("1",), ENTRIES))
        self.assertEqual(c["selinux_enforcing"].status, "fail")

    def test_sudo_for_standard_user_detected(self):
        c = by_name(vv.suite(FakeVM({"sudo -n true": (0, "")}), ("1",), ENTRIES))
        self.assertEqual(c["standard_user_no_sudo"].status, "fail")

    def test_wheel_membership_detected(self):
        c = by_name(vv.suite(FakeVM({"id -nG": (0, "obsydian wheel")}), ("1",), ENTRIES))
        self.assertEqual(c["standard_user_not_wheel"].status, "fail")

    def test_writable_usr_detected(self):
        c = by_name(vv.suite(FakeVM({"findmnt": (0, "rw,relatime")}), ("1",), ENTRIES))
        self.assertEqual(c["usr_read_only"].status, "fail")

    def test_wrong_image_marker_detected(self):
        c = by_name(vv.suite(FakeVM(marker="2"), ("1",), ENTRIES))
        self.assertEqual(c["image_version_marker"].status, "fail")

    def test_missing_splash_is_reported_as_skip_not_pass(self):
        c = by_name(vv.suite(FakeVM(plymouth=False), ("1",), ENTRIES))
        self.assertEqual(c["boot_splash_in_initramfs"].status, "skip")

    def test_ssh_failure_is_failure(self):
        c = by_name(vv.suite(FakeVM({"getenforce": (255, "ssh timeout")}), ("1",), ENTRIES))
        self.assertEqual(c["selinux_enforcing"].status, "fail")

class DesktopDefaultsTests(unittest.TestCase):
    def test_wrong_default_look_and_feel_detected(self):
        c = by_name(vv.suite(FakeVM({"kreadconfig6 --file /etc/xdg/kdeglobals": (0, "org.kde.breeze.desktop")}), ("1",), ENTRIES))
        self.assertEqual(c["default_look_and_feel"].status, "fail")

    def test_missing_slovenian_catalog_detected(self):
        c = by_name(vv.suite(FakeVM({"obsydian.mo": (1, "")}), ("1",), ENTRIES))
        self.assertEqual(c["slovenian_catalog_installed"].status, "fail")

    def test_non_english_default_detected(self):
        c = by_name(vv.suite(FakeVM({"locale.conf": (0, "LANG=sl_SI.UTF-8")}), ("1",), ENTRIES))
        self.assertEqual(c["default_language_english"].status, "fail")

class LocaleFormatTests(unittest.TestCase):
    def test_remote_command_strips_quotes_so_anaconda_written_value_passes(self):
        # real ISO run: Anaconda wrote LANG="en_US.UTF-8"; the command must normalise it (checked against the real shell here)
        import subprocess, tempfile
        captured = {}
        class Cap(FakeVM):
            def ssh(self, user, cmd, timeout=90):
                if "locale.conf" in cmd:
                    captured["cmd"] = cmd
                return super().ssh(user, cmd, timeout)
        vv.suite(Cap(), ("1",), ENTRIES)
        f = tempfile.NamedTemporaryFile("w", suffix=".conf", delete=False); f.write('LANG="en_US.UTF-8"\n'); f.close()
        out = subprocess.run(["bash", "-c", captured["cmd"].replace("/etc/locale.conf", f.name)], capture_output=True, text=True).stdout.strip()
        self.assertEqual(out, "LANG=en_US.UTF-8")

class IsoInstallModeTests(unittest.TestCase):
    def test_release_image_without_marker_accepted_only_in_baseline_absent_mode(self):
        c = by_name(vv.suite(FakeVM(marker=""), ("",), ENTRIES))
        self.assertEqual(c["image_version_marker"].status, "pass")
        c = by_name(vv.suite(FakeVM(marker=""), ("1",), ENTRIES))
        self.assertEqual(c["image_version_marker"].status, "fail")

    def test_missing_recovery_tool_detected(self):
        c = by_name(vv.suite(FakeVM({"obsydian-recovery": (127, "not found")}), ("1",), ENTRIES))
        self.assertEqual(c["recovery_tool_installed"].status, "fail")

    def test_dns_failure_detected(self):
        c = by_name(vv.suite(FakeVM({"getent hosts": (2, "")}), ("1",), ENTRIES))
        self.assertEqual(c["network_dns_resolves"].status, "fail")

class LoginWallpaperTests(unittest.TestCase):
    def test_stock_login_wallpaper_detected(self):
        c = by_name(vv.suite(FakeVM({"plasmalogin/defaults.conf": (0, "0")}), ("1",), ENTRIES))
        self.assertEqual(c["login_screen_wallpaper_default"].status, "fail")

class WelcomeTests(unittest.TestCase):
    def test_visible_upstream_welcome_detected(self):
        c = by_name(vv.suite(FakeVM({"org.kde.plasma-welcome.desktop": (1, "0")}), ("1",), ENTRIES))
        self.assertEqual(c["upstream_welcome_autostart_hidden"].status, "fail")

class HelperTests(unittest.TestCase):
    def test_parse_sha_output(self):
        self.assertEqual(vv.parse_sha_output("ab  /x\nMISSING /y\njunk"), {"/x": "ab", "/y": "MISSING"})

    def test_installed_path_mapping(self):
        self.assertEqual(vv.installed_path("build/image/files/usr/share/pixmaps/a.png"), "/usr/share/pixmaps/a.png")
        self.assertIsNone(vv.installed_path("branding/logo/x.png"))

    def test_booted_image_and_staged(self):
        j = json.dumps({"status": {"booted": {"image": {"image": {"image": "r/i:v2"}}}, "staged": {"x": 1}}})
        self.assertEqual(vv.booted_image(j), "r/i:v2")
        self.assertTrue(vv.has_staged(j))
        self.assertEqual(vv.booted_image("not json"), "")
        self.assertFalse(vv.has_staged("{}"))

    def test_overall_requires_all_pass_ignores_not_implemented(self):
        self.assertTrue(vv.overall([{"status": "pass"}, {"status": "not_implemented"}]))
        self.assertFalse(vv.overall([{"status": "pass"}, {"status": "skipped"}]))
        self.assertFalse(vv.overall([{"status": "fail"}]))

if __name__ == "__main__":
    unittest.main()
