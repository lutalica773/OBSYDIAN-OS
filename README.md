# OBSYDIAN OS

Premium, secure, high-performance Linux gaming OS. Integrated assistant: **OBSYDI AI**.

## Honest status (Phase 1)

| Item | Implemented | Tested | Hardware validated | Production ready |
|---|---|---|---|---|
| Repository, ADRs, branding, docs | yes | repo validator | n/a | no |
| Privileged broker policy engine | yes | unit + security tests | n/a | no |
| Image Containerfile + bootc-image-builder config | yes | static validation only | no | no |
| Bootable image (VM, CI variant with sshd) | yes | boot test passed in QEMU/KVM | no | no |

The image is **not** claimed bootable until the CI `boot-test` job passes.
See `docs/development/status-taxonomy.md`.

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
