# Verification plan and results (post-branding)

Executed by `scripts/vm_verify.py` in CI (job `build-and-verify`). Results: artifact `verification-report`
and the job summary. **Results below are filled in only from real CI runs.**

| # | Phase | What it proves | Where it runs |
|---|---|---|---|
| 0 | Static: asset PNG structure + sha256 manifest, color scheme sync, 44+ unit/security tests | assets valid, unchanged | local + CI `validate` |
| 1 | Boot | VM reaches SSH (UEFI, KVM) | CI |
| 2 | Baseline suite | identity, `LOGO=`, upstream attribution, SELinux enforcing, `enforcing=1`, `/usr` read-only, standard user: no wheel/no sudo, system running, installed brand assets byte-identical to repo, boot splash in initramfs (if installed), `bootc status`, image marker | CI |
| 3 | Reboot | state survives reboot; suite re-run | CI |
| 4 | Update v2 | `bootc switch` stages, reboot lands on v2, branding + security intact | CI |
| 5 | Rollback | `bootc rollback` + reboot returns to v1, branding intact | CI |
| 6 | Power loss during update staging | hard kill mid-`bootc switch`; VM boots on v1, suite passes | CI |
| 7 | Recovery + update v3 | interrupted update can be completed afterwards | CI |
| 8 | Shutdown | guest powers off cleanly within 180 s | CI |

## Not testable yet
- **OBSYDIAN Recovery environment**: not implemented (Phase 7). Phases 5-7 are the substitutes.
- **Visual correctness** of the boot splash/desktop: the harness is headless. Needs a GUI VM screenshot (manual or QEMU screendump step).
- **Signed update validation, Secure Boot, TPM**: not implemented (Phase 3).
- **Real hardware**: none tested.

## Test-only weakening (CI image only, never shipped)
`Containerfile.ci` adds sshd, a passwordless-sudo account `citest`, an insecure local registry and a version marker.
The standard user `obsydian` is tested as unprivileged in the same VM. The release image has none of these.

## Latest results (CI run of 2026-12-14, artifact `verification-report`; QEMU/KVM, UEFI)
| Phase | Result | Seconds |
|---|---|---|
| 1 boot | pass | 31.7 |
| 2 baseline branding / security / stability | pass (30 pass, 4 info, 2 skipped) | 5.8 |
| 3 reboot | pass | 28.3 |
| 4 update to v2 | pass | 66.1 |
| 5 rollback to v1 | pass | 32.5 |
| 6 power loss during update | pass | 28.7 |
| 7 recovery, then update to v3 | pass | 63.7 |
| 8 shutdown | pass | 1.7 |
| recovery environment | not implemented | - |

Skipped (2): `boot_splash_in_initramfs` and the optional boot-splash logo asset: the boot splash is not in this image.
Informational: display manager = `plasmalogin`; failed units: none; SELinux AVC denials this boot: 0; journal errors this boot: 10 (not yet baselined).
Passing checks include: os-release name and `LOGO`, upstream attribution, SELinux Enforcing, `enforcing=1`, read-only `/usr`, standard user not in wheel and no sudo,
all installed brand assets byte-identical to the repository, look-and-feel default, About-page name, login-screen wallpaper default, upstream welcome hidden,
Slovenian catalog installed, English default, `bootc status` healthy, recovery tool present, DNS resolution.
Scope: virtual machine only. The shutdown phase proves QEMU exited after `poweroff` (1.7 s), not that every filesystem unmounted cleanly.

## Known issues
- bootc-image-builder image tag is unpinned (`latest`).
- Update test uses an insecure local registry, not signed images.
- "Power loss" test kills QEMU about 1.5 s into `bootc switch`; the pull of the small test layer may already be complete.
- Failed-unit list, AVC denial count and journal error count are reported as `info`, not pass/fail, until a baseline exists.
