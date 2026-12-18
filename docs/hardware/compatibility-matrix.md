# Hardware compatibility matrix

| Hardware | Status | Evidence |
|---|---|---|
| QEMU/KVM x86_64 UEFI VM | 8-phase verification passed (CI, 2026-12-14); desktop session confirmed by screenshots | `verification-report`, `desktop-screenshots` |
| Physical AMD / Intel / NVIDIA systems | Not tested | none |

## Installer ISO (added with ADR-005)
| Target | Status | Evidence |
|---|---|---|
| QEMU/OVMF UEFI (KVM): ISO boot + unattended install + installed-system verification | passed (CI, commit cc4b0e0) | `iso-test-reports` artifact |
| VirtualBox (EFI enabled) | not verified | manual procedure in docs/installation/iso-verification.md |
| Physical UEFI PCs (AMD/Intel CPU; AMD/Intel GPU; NVMe/SATA) | not verified | none |
| NVIDIA proprietary driver | not included | Phase 5 |
