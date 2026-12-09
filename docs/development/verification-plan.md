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

## Latest results
Not yet run. Paste the verification-report.json summary here after the first green run.

## Known issues
- bootc-image-builder image tag is unpinned (`latest`).
- Update test uses an insecure local registry, not signed images.
- "Power loss" test kills QEMU about 1.5 s into `bootc switch`; the pull of the small test layer may already be complete.
- Failed-unit list, AVC denial count and journal error count are reported as `info`, not pass/fail, until a baseline exists.
