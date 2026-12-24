# OBSYDIAN OS

Premium, secure, high-performance Linux gaming OS. Integrated assistant: **OBSYDI AI**.

## Honest status (updated 2026-12-14 from CI artifacts)

"Verified" below means: observed in a GitHub Actions run (QEMU/KVM, UEFI virtual machine). Nothing has been run on physical hardware.

| Area | Status | Evidence |
|---|---|---|
| Bootable image (VM) | **Verified**: boots to a login prompt and a Plasma session | `verification-report`, `desktop-screenshots` |
| 8-phase VM suite: boot, branding, security, reboot, update, rollback, power loss + recovery, shutdown | **All pass** (KVM, 258 s total; baseline 30 pass / 4 info / 2 skipped) | `verification-report.json` |
| Security baseline in the VM | SELinux enforcing, standard user has no wheel/sudo, `/usr` read-only: **verified (VM only)** | same |
| Updates / rollback | Verified against a local, **unsigned** test registry. Signature verification is not enabled on clients | same |
| Desktop look | Verified by screenshots: theme, wallpaper, "OBSYDIAN OS" top panel, floating dock with 4 launchers, OBSYDIAN login wallpaper | `desktop-screenshots` |
| OBSYDIAN launcher / OBSYDI AI sidebar | UI components built and tested offscreen; **not yet in the desktop** (stock launcher is used); the AI sidebar is a labelled visual prototype | `applications/shell` |
| Boot splash | Written; **not in the verified image** (check reports "not installed") | `verification-report.json` |
| Installer ISO | **Built, installed and verified in QEMU/KVM UEFI** (commit `c4b8150`): 4.6 GB ISO; an unattended install of the release payload passes the full 8-phase suite (boot, branding, SELinux, privileges, network, reboot, update, rollback, power loss, shutdown); installs pass at 3 GB RAM / 16 GB disk. **Not verified:** VirtualBox (an "not enough free space" error was reported and is not reproduced), the interactive screens beyond the language page, Secure Boot, hardware, updates from ghcr.io. ISO builds are not reproducible | `iso-test-reports` |
| Recovery | Command-line tool (`obsydian-recovery`) verified present in the image; no standalone recovery environment | `verification-report.json` |
| Hardware validated / production ready | **No / No** | none |

See `docs/development/status-taxonomy.md`, `docs/development/verification-plan.md` and `docs/development/known-issues.md`.

## Quick start
```
make test                       # local checks (Python 3.11+)
./scripts/resolve-base.sh       # pin the base image digest (needs skopeo + network)
```
CI (`.github/workflows/build-image.yml`) builds the image, creates a qcow2 with
bootc-image-builder, boots it in QEMU and runs checks. Full instructions:
`docs/development/setup.md`.

## Layout
See `docs/architecture/overview.md`.
