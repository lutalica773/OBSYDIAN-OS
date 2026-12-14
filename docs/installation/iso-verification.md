# Installer ISO: what is verified, and how to verify the rest

Source of truth for results: the `iso-test-reports` and `OBSYDIAN-OS-*-iso` artifacts of the "Build OBSYDIAN OS installer ISO" workflow.
**No result is recorded here until a CI run produced it.**

| Requirement | How it is checked | Where | Status |
|---|---|---|---|
| Genuine ISO9660 + El Torito, UEFI entry, kernel/initrd present, branded label, not a renamed qcow2/vdi | `scripts/verify_iso.py` (unit-tested with synthetic ISOs) | CI + local | tool tested; first ISO pending |
| SHA256 + manifest | `verify_iso.py` | CI | pending first run |
| Kickstart syntax | pykickstart (unit tests + render) | local + CI | tested |
| Boots in UEFI mode, installer shows | QEMU/OVMF screenshots `installer-uefi-*.png` | CI | pending first run |
| Installs onto a virtual disk | unattended kickstart install (release payload) | CI | pending first run |
| Installed system boots, login, branding, SELinux, privileges, network, reboot, update, rollback, power loss, shutdown | `vm_verify.py --baseline-absent` | CI | pending first run |
| Failed/interrupted update recovery | power loss during `bootc switch`, then completing the update; `obsydian-recovery` unit tests | CI + local | pending first run |
| VirtualBox boot + install | not automatable in GitHub Actions (no nested virtualization for VirtualBox) | **manual** | not verified |
| Interactive installer screens (language, keyboard, disk, user, timezone) | not driven by CI (only screenshots of the first screen) | **manual** | not verified |
| Secure Boot | needs signed-boot configuration of the VM/PC | **manual** | not verified |
| AMD/Intel/NVIDIA hardware, NVMe/SATA | physical machines | **manual** | not verified; NVIDIA proprietary driver not included |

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
