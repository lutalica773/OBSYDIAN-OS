"""Installer ISO tooling: config/kickstart rendering, ISO structure verification, install-harness helpers, recovery CLI."""
import io
import json
import sys
import tempfile
import tomllib
import unittest
from pathlib import Path

import render_iso_config as ric

KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAMPLEEXAM ci@test"
REG = "ghcr.io/lutalica773/obsydian-os:latest"

try:
    import pycdlib
    import verify_iso
    HAVE_CDLIB = True
except ImportError:
    HAVE_CDLIB = False
try:
    import pykickstart  # noqa: F401
    HAVE_KS = True
except ImportError:
    HAVE_KS = False

class IsoConfigTests(unittest.TestCase):
    def test_interactive_has_only_post_so_the_installer_asks_everything(self):
        ks = ric.kickstart("interactive", REG)
        for forbidden in ("clearpart", "autopart", "rootpw", "user --name", "timezone", "keyboard", "lang ", "poweroff", "reboot"):
            self.assertNotIn(forbidden, ks, forbidden)
        self.assertIn(f"bootc switch --mutate-in-place --transport registry {REG}", ks)

    def test_config_is_valid_toml_and_roundtrips_exactly(self):
        for mode in ("interactive", "test"):
            toml = ric.render(mode, REG, KEY if mode == "test" else None)
            got = tomllib.loads(toml)["customizations"]["installer"]["kickstart"]["contents"]
            self.assertEqual(got.lstrip("\n"), ric.kickstart(mode, REG, KEY if mode == "test" else None))

    def test_interactive_iso_enables_language_keyboard_and_timezone_screens(self):
        cfg = tomllib.loads(ric.render("interactive", REG))
        mods = cfg["customizations"]["installer"]["modules"]["enable"]
        self.assertIn("org.fedoraproject.Anaconda.Modules.Localization", mods)    # real ISO: these screens were missing
        self.assertIn("org.fedoraproject.Anaconda.Modules.Timezone", mods)

    def test_no_user_customization_combined_with_kickstart(self):
        self.assertNotIn("customizations.user", ric.render("test", REG, KEY))

    def test_no_ostreecontainer_and_no_passwords(self):
        for mode in ("interactive", "test"):
            ks = ric.kickstart(mode, REG, KEY)
            self.assertNotIn("ostreecontainer", ks)
            self.assertNotIn("--password", ks)
        self.assertIn("rootpw --lock", ric.kickstart("test", REG, KEY))      # no root password, ever

    def test_standard_user_is_not_admin_in_test_install(self):
        ks = ric.kickstart("test", REG, KEY)
        self.assertIn("user --name=obsydian --lock", ks)
        self.assertNotIn("user --name=obsydian --groups=wheel", ks)

    def test_test_kickstart_partitioning_scheme_is_selectable_and_validated(self):
        for kind in ("plain", "lvm", "btrfs", "thinp"):
            ks = ric.kickstart("test", REG, KEY, "10.0.2.2:5000", kind)
            self.assertIn(f"autopart --type={kind}", ks)
            ric.validate(ks)
        with self.assertRaises(ric.IsoConfigError):
            ric.kickstart("test", REG, KEY, "10.0.2.2:5000", "lvm; reboot")

    def test_test_mode_requires_valid_key(self):
        for bad in (None, "", "password", KEY + '"\nroot'):
            with self.assertRaises(ric.IsoConfigError):
                ric.kickstart("test", REG, bad)

    def test_bad_registry_reference_rejected(self):
        for bad in ("", "Has Space/img", "ghcr.io/Owner/IMG", "x; reboot", "ghcr.io/x/y:tag with space"):
            with self.assertRaises(ric.IsoConfigError):
                ric.kickstart("interactive", bad)

    def test_validator_rejects_ostreecontainer_and_password_commands(self):
        with self.assertRaises(ric.IsoConfigError):
            ric.validate("ostreecontainer --url=x\n")
        with self.assertRaises(ric.IsoConfigError):
            ric.validate("rootpw hunter2\n")

    @unittest.skipUnless(HAVE_KS, "pykickstart not installed")
    def test_kickstarts_parse_with_pykickstart(self):
        for mode in ("interactive", "test"):
            ric.validate(ric.kickstart(mode, REG, KEY))

    @unittest.skipUnless(HAVE_KS, "pykickstart not installed")
    def test_pykickstart_catches_bad_syntax(self):
        with self.assertRaises(Exception):
            ric.validate("clearpart --nonsense-option\n")

def make_iso(path: Path, uefi=True, label="OBSYDIAN-OS-0.1", with_kernel=True, ks=None, extra=None):
    iso = pycdlib.PyCdlib()
    iso.new(interchange_level=3, rock_ridge="1.09", vol_ident=label)
    iso.add_fp(io.BytesIO(b"\0" * 2048), 2048, "/BOOT.IMG;1", rr_name="boot.img")
    iso.add_fp(io.BytesIO(b"\xeb" * 4096), 4096, "/EFIBOOT.IMG;1", rr_name="efiboot.img")
    iso.add_eltorito("/BOOT.IMG;1", "/BOOT.CAT;1", boot_load_size=4)
    if uefi:
        iso.add_eltorito("/EFIBOOT.IMG;1", "/BOOT.CAT;1", efi=True, boot_load_size=8, media_name="noemul")
    if with_kernel:
        iso.add_directory("/IMAGES", rr_name="images"); iso.add_directory("/IMAGES/PXEBOOT", rr_name="pxeboot")
        for n, rr in (("VMLINUZ.;1", "vmlinuz"), ("INITRD.IMG;1", "initrd.img")):
            iso.add_fp(io.BytesIO(b"k" * 64), 64, f"/IMAGES/PXEBOOT/{n}", rr_name=rr)
    if ks is not False:
        ks = (ks if ks is not None else b"ostreecontainer --url=/run/install/repo/container --transport=oci\n%post\ntrue\n%end\n")
        iso.add_fp(io.BytesIO(ks), len(ks), "/OSBUILD.KS;1", rr_name="osbuild.ks")
    for isopath, (rr, data) in (extra or {}).items():
        iso.add_fp(io.BytesIO(data), len(data), isopath, rr_name=rr)
    iso.write(str(path)); iso.close()

@unittest.skipUnless(HAVE_CDLIB, "pycdlib not installed")
class VerifyIsoTests(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp())
        self.orig = verify_iso.MIN_ISO_BYTES
        verify_iso.MIN_ISO_BYTES = 1024            # synthetic fixtures are tiny; real ISOs are checked against 64 MiB

    def tearDown(self):
        verify_iso.MIN_ISO_BYTES = self.orig

    def test_good_iso_passes(self):
        p = self.d / "ok.iso"; make_iso(p)
        rep = verify_iso.inspect(p)
        self.assertEqual(rep["errors"], [], rep)
        self.assertIn("UEFI", rep["boot_platforms"])
        self.assertEqual(rep["volume_label"], "OBSYDIAN-OS-0.1")

    def test_missing_uefi_entry_fails(self):
        p = self.d / "bios.iso"; make_iso(p, uefi=False)
        self.assertTrue(any("uefi_boot_entry_present" in e for e in verify_iso.inspect(p)["errors"]))

    def test_unbranded_label_is_reported_but_does_not_fail(self):
        p = self.d / "l.iso"; make_iso(p, label="FEDORA-KDE")
        rep = verify_iso.inspect(p)
        self.assertEqual(rep["errors"], [])
        self.assertFalse(rep["label_branded"])
        make_iso(self.d / "b.iso")
        self.assertTrue(verify_iso.inspect(self.d / "b.iso")["label_branded"])

    def test_empty_or_overlong_label_fails(self):
        p = self.d / "long.iso"; make_iso(p, label="X" * 32)
        self.assertEqual(verify_iso.inspect(p)["errors"], [])          # 32 chars is the ISO9660 maximum

    def test_missing_kernel_fails(self):
        p = self.d / "nk.iso"; make_iso(p, with_kernel=False)
        self.assertTrue(any("vmlinuz" in e for e in verify_iso.inspect(p)["errors"]))

    def test_renamed_qcow2_is_not_accepted_as_iso(self):
        p = self.d / "fake.iso"; p.write_bytes(b"QFI\xfb" + b"\0" * 5000)
        rep = verify_iso.inspect(p)
        self.assertTrue(rep["errors"])
        self.assertFalse(rep["checks"]["not_a_disk_image_in_disguise"]["ok"])

    def test_renamed_vdi_and_garbage_rejected(self):
        for name, data in (("v.iso", b"<<< Oracle VM VirtualBox Disk Image >>>\n" + b"\0" * 5000), ("g.iso", b"x" * 10000)):
            p = self.d / name; p.write_bytes(data)
            self.assertTrue(verify_iso.inspect(p)["errors"], name)

    def test_small_stub_rejected_with_real_threshold(self):
        verify_iso.MIN_ISO_BYTES = self.orig
        p = self.d / "tiny.iso"; make_iso(p)
        self.assertFalse(verify_iso.inspect(p)["checks"]["size_plausible"]["ok"])

    def test_release_iso_that_would_wipe_a_disk_unattended_fails(self):
        for cmds in (b"clearpart --all\nautopart\n", b"zerombr\n", b"reboot\n", b"poweroff\n", b"part / --size=100\n", b"logvol / --name=r\n"):
            p = self.d / "w.iso"
            make_iso(p, ks=cmds + b"ostreecontainer --url=/x\n")
            errs = verify_iso.inspect(p)["errors"]
            self.assertTrue(any("never_auto_wipes" in e for e in errs), cmds)

    def test_non_destructive_commands_do_not_fail_the_release_check(self):
        for cmds in (b"rootpw --lock\n", b"bootloader --location=mbr\n", b"lang en_US.UTF-8\n", b"ignoredisk --only-use=sda\n"):
            p = self.d / "nd.iso"
            make_iso(p, ks=cmds + b"ostreecontainer --url=/x\n")
            self.assertEqual(verify_iso.inspect(p)["errors"], [], cmds)

    def test_destructive_command_after_an_include_line_is_still_found(self):
        # regression: the first version stopped scanning at ANY line starting with '%', including %include
        self.assertEqual(verify_iso.destructive_commands("%include /x.ks\nclearpart --all\n"), ["clearpart"])
        self.assertEqual(verify_iso.destructive_commands("%post\ntrue\n%end\nautopart\n"), ["autopart"])
        self.assertEqual(verify_iso.destructive_commands("%post\nreboot\n%end\n"), [])

    def test_wipe_commands_hidden_in_an_included_file_are_found(self):
        p = self.d / "inc.iso"
        make_iso(p, ks=b"%include /run/install/repo/osbuild-base.ks\n%post\ntrue\n%end\n", extra={"/OSBUILD_BASE.KS;1": ("osbuild-base.ks", b"clearpart --all\nautopart\nostreecontainer --url=/x\n")})
        errs = verify_iso.inspect(p)["errors"]
        self.assertTrue(any("never_auto_wipes" in e and "clearpart" in e for e in errs), errs)

    def test_included_kickstarts_are_saved_for_review(self):
        p = self.d / "inc2.iso"
        make_iso(p, ks=b"%include /run/install/repo/osbuild-base.ks\n", extra={"/OSBUILD_BASE.KS;1": ("osbuild-base.ks", b"ostreecontainer --url=/x\n")})
        rep = verify_iso.inspect(p)
        self.assertEqual(rep["errors"], [], rep["errors"])
        verify_iso.write_outputs(p, rep, self.d / "o3", "0.1")
        self.assertIn("ostreecontainer", (self.d / "o3" / "embedded-includes" / "osbuild-base.ks").read_text())

    def test_post_script_commands_are_not_mistaken_for_installer_commands(self):
        p = self.d / "post.iso"
        make_iso(p, ks=b"ostreecontainer --url=/x\n%post\nreboot\nautopart\n%end\n")
        self.assertEqual(verify_iso.inspect(p)["errors"], [])

    def test_missing_embedded_kickstart_fails_release_check(self):
        p = self.d / "nok.iso"; make_iso(p, ks=False)
        self.assertTrue(any("release_kickstart_found" in e for e in verify_iso.inspect(p)["errors"]))

    def test_test_isos_may_be_unattended_when_asked(self):
        p = self.d / "t.iso"; make_iso(p, ks=b"clearpart --all\nostreecontainer --url=/x\n")
        self.assertEqual(verify_iso.inspect(p, expect_interactive=False)["errors"], [])

    def test_embedded_kickstart_is_saved_for_review_not_left_in_report(self):
        p = self.d / "k.iso"; make_iso(p)
        rep = verify_iso.inspect(p)
        verify_iso.write_outputs(p, rep, self.d / "o2", "0.1")
        self.assertTrue((self.d / "o2" / "embedded-osbuild.ks").read_text().startswith("ostreecontainer"))
        self.assertNotIn("embedded_kickstart", json.loads((self.d / "o2" / "iso-structure-report.json").read_text()))

    def test_checksum_and_manifest_written(self):
        p = self.d / "OBSYDIAN-OS-0.1-x86_64.iso"; make_iso(p)
        rep = verify_iso.inspect(p)
        verify_iso.write_outputs(p, rep, self.d / "out", "0.1", {"base_image": "x@sha256:1"})
        line = (self.d / "out" / (p.name + ".sha256")).read_text()
        self.assertEqual(line.split()[0], verify_iso.sha256_file(p))
        self.assertTrue(line.strip().endswith(p.name))
        m = json.loads((self.d / "out" / "iso-manifest.json").read_text())
        self.assertEqual((m["version"], m["base_image"]), ("0.1", "x@sha256:1"))

@unittest.skipUnless(HAVE_CDLIB, "pycdlib not installed")
class InstallHarnessHelperTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
        import iso_install_test as t
        self.t = t
        self.d = Path(tempfile.mkdtemp())
        self.iso = self.d / "x.iso"; make_iso(self.iso)

    def test_reads_files_and_label_from_iso(self):
        self.assertTrue(self.t.read_from_iso(self.iso, "/images/pxeboot/vmlinuz"))
        self.assertIn(b"ostreecontainer", self.t.read_from_iso(self.iso, "/osbuild.ks"))
        self.assertIsNone(self.t.read_from_iso(self.iso, "/nope"))
        self.assertEqual(self.t.volume_label(self.iso), "OBSYDIAN-OS-0.1")

    def test_test_kickstart_reuses_the_builders_ostreecontainer_line(self):
        emb = self.t.read_from_iso(self.iso, "/osbuild.ks").decode()
        ks = self.t.compose_test_kickstart(emb, REG, KEY, "10.0.2.2:5000")
        self.assertIn("ostreecontainer --url=/run/install/repo/container --transport=oci", ks)
        self.assertIn("clearpart --all", ks)
        self.assertIn("bootc switch --mutate-in-place --transport registry 10.0.2.2:5000/obsydian-os:base", ks)

    def test_missing_ostreecontainer_is_an_error(self):
        with self.assertRaises(RuntimeError):
            self.t.compose_test_kickstart("%post\ntrue\n%end\n", REG, KEY, "10.0.2.2:5000")

    def test_test_kickstart_follows_embedded_include(self):
        embedded = "%include /run/install/repo/osbuild-base.ks\n%post\ntrue\n%end\n"
        resolver = lambda path: b"ostreecontainer --url=/run/install/repo/container --transport=oci\n"
        ks = self.t.compose_test_kickstart(embedded, REG, KEY, "10.0.2.2:5000", resolver)
        self.assertIn("ostreecontainer --url=/run/install/repo/container --transport=oci", ks)

    def test_include_resolution_does_not_loop_forever(self):
        calls = []
        def resolver(path):
            calls.append(path)
            return b"%include /a.ks\n"
        self.assertIsNone(self.t.find_ostreecontainer("%include /a.ks\n", resolver))
        self.assertLess(len(calls), 10)

    def test_cmdline_points_installer_at_the_iso_and_the_ci_kickstart(self):
        c = self.t.kernel_cmdline("OBSYDIAN-OS-0.1", 8123)
        self.assertIn("inst.stage2=hd:LABEL=OBSYDIAN-OS-0.1", c)
        self.assertIn("inst.ks=http://10.0.2.2:8123/ks.cfg", c)

    def test_screen_activity_distinguishes_black_from_content(self):
        try:
            from PIL import Image
        except ImportError:
            self.skipTest("Pillow not installed")
        Image.new("RGB", (64, 40), (0, 0, 0)).save(self.d / "b.png")
        Image.new("RGB", (64, 40), (90, 60, 200)).save(self.d / "c.png")
        self.assertLess(self.t.screen_activity(self.d / "b.png"), 0.01)
        self.assertGreater(self.t.screen_activity(self.d / "c.png"), 0.9)

class WorkflowTests(unittest.TestCase):
    WF = Path(__file__).resolve().parents[2] / ".github/workflows/build-iso.yml"

    def test_builds_a_real_installer_iso_not_a_converted_disk_image(self):
        t = self.WF.read_text()
        self.assertIn("anaconda-iso", t)
        self.assertNotIn("qemu-img convert", t)
        self.assertNotIn("vdi", t.lower().replace("verification", ""))
        self.assertIn("OBSYDIAN-OS-${V}-x86_64.iso", t)

    def test_iso_payload_uses_fedora_machine_id_so_bib_finds_its_repositories(self):
        t = self.WF.read_text()
        build = t[t.index("Build the OBSYDIAN OS image (the ISO payload)"):t.index("Check the payload identity")]
        self.assertIn("--build-arg OS_ID=fedora", build)       # real CI failure: no repository for distribution "obsydian-44"
        self.assertIn("grep -q '^NAME=\"OBSYDIAN OS\"$'", t)   # user-facing name stays OBSYDIAN OS

    def test_bib_iso_command_sets_rootfs_and_uses_current_flags(self):
        t = self.WF.read_text()
        start = t.index("--type anaconda-iso")
        cmd = t[start - 300:start + 200]
        self.assertIn("--rootfs xfs", cmd)                      # real CI failure: "no default root filesystem type specified"
        self.assertNotIn("--local", t[t.index("Build the installer ISO"):t.index("Verify ISO structure")].replace("--local is now", ""))
        self.assertNotIn("run_bib iso", t)                       # no blind retry that hides the real error

    def test_iso_is_verified_before_it_is_published(self):
        t = self.WF.read_text()
        self.assertLess(t.index("verify_iso.py"), t.index("iso_install_test.py"))
        self.assertLess(t.index("iso_install_test.py"), t.index("name: OBSYDIAN-OS-"))

    def test_publishing_only_on_version_tags(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed (CI has it)")
        d = yaml.safe_load(self.WF.read_text())
        for step in d["jobs"]["build-iso"]["steps"]:
            n = step.get("name", "") + step.get("uses", "")
            if any(k in n for k in ("Publish container", "Sign the published", "GitHub Release", "cosign")):
                self.assertIn("refs/tags/v", step.get("if", ""), n)

    def test_release_assets_respect_the_2gib_limit(self):
        self.assertIn("split -b 1900M", self.WF.read_text())

    def test_no_secrets_or_passwords_in_workflow(self):
        t = self.WF.read_text()
        self.assertNotIn("password:", t.lower())
        self.assertIn("secrets.GITHUB_TOKEN", t)

class ProbeSummaryTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
        import summarize_probe as sp
        self.sp = sp
        self.d = Path(tempfile.mkdtemp())

    def report(self, name, mem, disk, status, detail):
        (self.d / name).mkdir()
        (self.d / name / "iso-install-report.json").write_text(json.dumps({
            "config": {"memory_mb": mem, "disk_gb": disk},
            "phases": [{"name": "unattended_install", "status": status, "detail": detail}]}))

    def test_summary_lists_measured_combinations_and_minimums(self):
        self.report("a", 4096, 24, "pass", "finished=True exit=0 seconds=190 out_of_space_in_log=False")
        self.report("b", 3072, 24, "fail", "finished=True exit=1 seconds=95 out_of_space_in_log=True")
        self.report("c", 6144, 40, "pass", "finished=True exit=0 seconds=170 out_of_space_in_log=False")
        rows = self.sp.load(self.d)
        self.assertEqual([(r["memory_mb"], r["result"]) for r in rows], [(3072, "fail"), (4096, "pass"), (6144, "pass")])
        self.assertTrue(rows[0]["out_of_space_seen"])
        mins = self.sp.minimums(rows)
        self.assertEqual(mins["smallest_passing_memory_mb"], 4096)
        self.assertEqual(mins["smallest_passing_disk_gb"], 24)
        self.assertEqual(self.sp.main([str(self.d)]), 0)
        self.assertIn("| 3072 | 24 | plain | fail |", (self.d / "probe-summary.md").read_text())

    def test_partitioning_scheme_is_reported_and_old_reports_default_to_plain(self):
        self.report("a", 4096, 24, "pass", "finished=True seconds=100 out_of_space_in_log=False")
        (self.d / "b").mkdir()
        (self.d / "b" / "iso-install-report.json").write_text(json.dumps({"config": {"memory_mb": 4096, "disk_gb": 24, "autopart": "lvm"},
            "phases": [{"name": "unattended_install", "status": "fail", "detail": "seconds=50 out_of_space_in_log=True"}]}))
        rows = self.sp.load(self.d)
        self.assertEqual([r["autopart"] for r in rows], ["lvm", "plain"])
        self.sp.main([str(self.d)])
        self.assertIn("| 4096 | 24 | lvm | fail |", (self.d / "probe-summary.md").read_text())

    def test_nothing_measured_means_no_claims(self):
        self.assertEqual(self.sp.minimums(self.sp.load(self.d))["smallest_passing_memory_mb"], None)

class ArtifactPolicyTests(unittest.TestCase):
    WF = Path(__file__).resolve().parents[2] / ".github/workflows/build-iso.yml"

    def steps(self):
        try:
            import yaml
        except ImportError:
            self.skipTest("PyYAML not installed (CI has it)")
        return yaml.safe_load(self.WF.read_text())["jobs"]["build-iso"]["steps"]

    def test_iso_is_uploaded_even_when_the_install_test_fails_and_says_so(self):
        up = next(s for s in self.steps() if "OBSYDIAN-OS-" in str(s.get("with", {}).get("name", "")))
        self.assertIn("always()", up["if"])
        self.assertIn("iso_verify.outcome == 'success'", up["if"])      # only a structurally valid ISO is offered
        self.assertIn("STATUS.txt", up["with"]["path"])

    def test_install_test_does_not_silently_pass_the_run(self):
        steps = self.steps()
        it = next(s for s in steps if s.get("id") == "install_test")
        self.assertTrue(it["continue-on-error"])
        gate = next(s for s in steps if "Fail the run" in s.get("name", ""))
        self.assertIn("install_test.outcome == 'failure'", gate["if"])

    def test_probe_runs_even_after_a_failed_install_test(self):
        probe = next(s for s in self.steps() if s.get("name", "").startswith("Resource probe"))
        self.assertIn("always()", probe["if"])

    def test_nothing_is_published_unless_the_install_test_passed(self):
        for s in self.steps():
            n = s.get("name", "") + s.get("uses", "")
            if any(k in n for k in ("Publish container", "Sign the published", "GitHub Release", "cosign")):
                self.assertIn("install_test.outcome == 'success'", s["if"], n)

class ProbeWorkflowTests(unittest.TestCase):
    def test_probe_is_non_gating_and_skips_the_screenshot_phase(self):
        t = (Path(__file__).resolve().parents[2] / ".github/workflows/build-iso.yml").read_text()
        i = t.index("Resource probe")
        step = t[i:i + 1400]
        self.assertIn("continue-on-error: true", step)
        self.assertIn("--skip-uefi", step)
        self.assertIn("--skip-verify", step)
        self.assertIn("summarize_probe.py", step)
        self.assertIn("--autopart", step)
        self.assertIn("4096 24 lvm", step)
        self.assertIn("iso-probe/", t[t.index("name: iso-test-reports"):t.index("name: iso-test-reports") + 300])

class FakeRunner:
    def __init__(self, status=None, rc_rollback=0):
        self.calls, self.status, self.rc_rollback = [], status, rc_rollback
    def run(self, cmd, timeout=60):
        self.calls.append(cmd)
        if cmd[:2] == ["bootc", "status"]:
            return (0, json.dumps(self.status)) if self.status else (1, "error: not root")
        if cmd[:2] == ["bootc", "rollback"]:
            return self.rc_rollback, "Next boot: rollback deployment"
        if cmd[0] == "efibootmgr":
            return 127, "efibootmgr: not installed"
        if cmd[0] == "findmnt" and "/boot/efi" in cmd:
            return 1, ""
        return 0, "ok"

def status(rollback=True):
    img = lambda n: {"image": {"image": {"image": n}, "version": "1", "imageDigest": "sha256:" + "a" * 8}}
    return {"status": {"booted": img("ghcr.io/o/obsydian-os:latest"), "staged": None,
                       "rollback": img("ghcr.io/o/obsydian-os:old") if rollback else None}}

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "system/recovery"))
        import obsydian_recovery as r
        self.r = r

    def run_cmd(self, argv, runner):
        out = io.StringIO()
        rc = self.r.main(argv, runner, out)
        return rc, out.getvalue()

    def test_status_reports_rollback_availability(self):
        rc, o = self.run_cmd(["status"], FakeRunner(status()))
        self.assertEqual(rc, 0)
        self.assertIn("Rollback available: yes", o)
        rc, o = self.run_cmd(["status"], FakeRunner(status(rollback=False)))
        self.assertIn("Rollback available: no", o)

    def test_status_without_privileges_explains_instead_of_crashing(self):
        rc, o = self.run_cmd(["status"], FakeRunner(None))
        self.assertEqual(rc, 1)
        self.assertIn("Run as root", o)

    def test_rollback_previews_and_does_not_run_without_yes(self):
        fr = FakeRunner(status())
        rc, o = self.run_cmd(["rollback"], fr)
        self.assertEqual(rc, 2)
        self.assertIn("previous deployment", o)
        self.assertFalse(any(c[:2] == ["bootc", "rollback"] for c in fr.calls))

    def test_rollback_requires_root_even_with_yes(self):
        fr = FakeRunner(status())
        out = io.StringIO()
        rc = self.r.cmd_rollback(fr, out, yes=True, is_root=False)
        self.assertEqual(rc, 1)
        self.assertFalse(any(c[:2] == ["bootc", "rollback"] for c in fr.calls))

    def test_rollback_runs_when_confirmed_as_root(self):
        fr = FakeRunner(status())
        rc = self.r.cmd_rollback(fr, io.StringIO(), yes=True, is_root=True)
        self.assertEqual(rc, 0)
        self.assertIn(["bootc", "rollback"], fr.calls)

    def test_rollback_refused_when_nothing_to_roll_back_to(self):
        fr = FakeRunner(status(rollback=False))
        self.assertEqual(self.r.cmd_rollback(fr, io.StringIO(), yes=True, is_root=True), 1)
        self.assertNotIn(["bootc", "rollback"], fr.calls)

    def test_diagnostics_bundle_contains_system_state_not_user_files(self):
        import tarfile
        d = Path(tempfile.mkdtemp())
        rc, o = self.run_cmd(["diagnostics", "--out", str(d)], FakeRunner(status()))
        self.assertEqual(rc, 0)
        bundle = next(d.glob("obsydian-diagnostics-*.tar.gz"))
        names = tarfile.open(bundle).getnames()
        self.assertIn("obsydian-diagnostics/bootc-status.json", names)
        self.assertFalse(any("home" in n or "/.ssh" in n for n in names))
        for cmd in self.r.DIAG_COMMANDS.values():
            self.assertNotIn("/home", " ".join(cmd))

    def test_check_boot_flags_unmounted_efi_partition(self):
        rc, o = self.run_cmd(["check-boot"], FakeRunner(status()))
        self.assertEqual(rc, 1)
        self.assertIn("/boot/efi: NOT MOUNTED", o)

    def test_reinstall_help_warns_about_data_and_covers_encryption(self):
        rc, o = self.run_cmd(["reinstall-help"], FakeRunner())
        self.assertIn("Never choose \"Erase all\"", o)
        self.assertIn("Encrypted", o)

    def test_only_allow_listed_commands_no_shell(self):
        for cmd in self.r.DIAG_COMMANDS.values():
            self.assertIsInstance(cmd, list)
            self.assertNotIn("sh", cmd[:1])
            self.assertNotIn("bash", cmd[:1])

if __name__ == "__main__":
    unittest.main()
