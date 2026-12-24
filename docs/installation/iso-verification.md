# Installer ISO: what is verified, and how to verify the rest

Source of truth for results: the `iso-test-reports` and `OBSYDIAN-OS-*-iso` artifacts of the "Build OBSYDIAN OS installer ISO" workflow.
**No result is recorded here until a CI run produced it.**

Evidence below is from the first ISO run (commit `cc4b0e0`, artifact `iso-test-reports`, QEMU/KVM + OVMF UEFI). Version `0.1.0-dev.cc4b0e0`,
4,612,872,192 bytes, SHA-256 `209cde3ca8cc58b7479877b52f9150e0ffc53b009c418490b3c6ddf3a5bb442d`. Development build; not a release.

| Requirement | Result | Evidence |
|---|---|---|
| Genuine ISO9660 + El Torito, BIOS + UEFI entries, kernel/initrd present, not a renamed disk image | **pass** | `iso-structure-report.json` |
| SHA256 + manifest | **produced** | `*.sha256`, `iso-manifest.json` |
| Release ISO cannot wipe a disk unattended (embedded kickstart + `%include` files scanned) | **pass**: no clearpart/autopart/zerombr/part/reboot/poweroff | `embedded-osbuild.ks`, `embedded-includes/osbuild-base.ks` |
| Kickstart syntax | **tested** (pykickstart) | unit tests |
| ISO boots under UEFI; installer starts | **pass**: branded GRUB entries ("Install OBSYDIAN OS 44", "Test this media & install OBSYDIAN OS 44", Troubleshooting); graphical Anaconda "OBSYDIAN OS 44 INSTALLATION" | `installer-uefi-*.png`, `iso-install-report.json` |
| Installs onto a blank virtual disk | **pass**: unattended install of the release payload, 178 s | `install-serial.log` |
| Installed system boots independently and passes the full suite (login by key, branding, SELinux, standard-user privileges, network DNS, reboot, update, rollback, power loss, shutdown) | **pass**: 8 phases; baseline 30 pass / 4 info / 2 skipped | `installed-system-verification.json` |
| Language, keyboard and timezone screens in the interactive installer | **was missing** in this ISO's summary screen (default Anaconda module list); modules now enabled in the config; **re-verify in the next ISO** | screenshot, ADR-005 |
| Interactive installation (user creation, disk choice, real clicks) | **not verified** (CI drives only the unattended path) | manual |
| VirtualBox boot + install | **not verified** (cannot run in GitHub Actions) | manual |
| Secure Boot | **not verified**: the VM reports "Secure boot disabled" | manual |
| Installed system updates from ghcr.io | **not verified**: the image is published only for version tags; until then installed systems point at a package that does not exist | first tagged release |
| AMD/Intel/NVIDIA hardware, NVMe/SATA | **not verified**; NVIDIA proprietary driver not included | physical machines |

## Second ISO (commit `6a7c72f`, version `0.1.0-dev.6a7c72f`)
4,616,159,232 bytes, SHA-256 `bf5caed63947211c7475180d41b807dbd5dd2706082be5add454e00e77292bfc`; label `Fedora-S-dvd-x86_64-44`; BIOS + UEFI entries; structure check passed.
- **Installer now starts with a language screen**: "WELCOME TO OBSYDIAN OS 44. What language would you like to use during the installation process?" (the Localization module fix worked).
  The Keyboard and Time & Date screens have not yet been seen in a screenshot.
- **Install test**: the unattended install completed and the installed system booted; 29 of 30 baseline checks passed. The one failure, `default_language_english`, was a
  check that was too literal (Anaconda now writes `LANG="en_US.UTF-8"` with quotes); fixed and verified against the real shell. Because phase 2 failed, **phases 3-8 (reboot,
  update, rollback, power loss, shutdown) did not run for this ISO**. They passed for the first ISO's payload; a re-run is needed to confirm for this one.
- **Workflow problems found**: the resource probe and the ISO artifact upload were skipped because they depended on the install test succeeding, so no ISO could be
  downloaded from that run and no RAM/disk measurement exists yet. Fixed: the ISO is uploaded whenever its structure check passes, with a `STATUS.txt` stating whether the
  install test passed; the probe always runs; the run still ends red if the install test fails; nothing is published unless it passed.

## Third ISO (commit `c4b8150`, version `0.1.0-dev.c4b8150`): first full pass
- Structure check passed (BIOS + UEFI entries, kernel/initrd, no unattended disk-wiping commands in the kickstart or its `%include` files).
- The installed system passed **all 8 phases** of the verification suite: boot, baseline branding/security/stability, reboot, update to a newer image,
  rollback, power loss during an update and recovery, shutdown. (The earlier locale-check failure is fixed.)
- Resource probe (unattended text-mode installs of the release payload; installs measured, not the graphical installer):

| RAM | Disk | Result | Install time |
|---|---|---|---|
| 3072 MiB | 24 GB | pass | 172 s |
| 4096 MiB | 16 GB | pass | 169 s |
| 4096 MiB | 24 GB | pass | 165 s |
| 8192 MiB | 40 GB | pass | 174 s |

  Smallest combination that passed: 3 GiB RAM and 16 GB disk. These are **not proven minimums**: smaller values were not tried, and updates keep two OS copies, so leave headroom.
  The "not enough free space" error reported in VirtualBox with 25 GB and 200 GB disks is **not reproduced** by these installs (no out-of-space text in any log), so it is
  not explained by RAM or disk size. The graphical installer's own partitioning is the remaining suspect; CI now also probes the LVM and btrfs schemes and a 200 GB disk.
- **The ISO is not reproducible**: three builds of the same commit (`6a7c72f`) had three different sizes and checksums. Identify an ISO by its SHA-256, not by the commit.

## Manual verification procedure (VirtualBox)
1. Follow docs/installation/install-virtualbox.md. Record VirtualBox version and host OS.
2. At the installer: pick a non-English language and a non-US keyboard, pick a timezone, create a user, select the disk. Screenshot each screen.
3. After install: reboot, log in, check `cat /etc/os-release` (NAME="OBSYDIAN OS"), `getenforce` (Enforcing), `sudo -l` (the account is the
   administrator you configured; no passwordless sudo), `bootc status`, `obsydian-recovery status`.
4. Update: `sudo bootc upgrade --check`; rollback: `sudo obsydian-recovery rollback` (preview) then `--yes`, reboot.
5. Failure case: start an install, power the VM off mid-way, boot the ISO again and reinstall; verify the disk is usable.
6. Report results (pass/fail per step) in an issue. Only then may the matrix be updated to "VirtualBox: verified".

## Hardware and limitations (unverified claims are not made)
- x86_64 UEFI only. BIOS/CSM boot is not a goal.
- Graphics: AMD and Intel use the in-kernel/Mesa stack from Fedora; NVIDIA proprietary drivers are **not** included yet (nouveau only).
- Secure Boot: expected to work with Fedora-signed boot components; third-party kernel modules (NVIDIA) will need signing (Phase 5).
- No Windows dual-boot guidance yet.
