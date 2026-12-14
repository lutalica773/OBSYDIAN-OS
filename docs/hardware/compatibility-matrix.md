# Hardware compatibility matrix

| Hardware | Status | Evidence |
|---|---|---|
| QEMU/KVM x86_64 UEFI VM | Not yet run | CI boot-test (pending first run) |
| Physical AMD / Intel / NVIDIA systems | Not tested | none |

## Installer ISO (added with ADR-005)
| Target | Status | Evidence |
|---|---|---|
| QEMU/OVMF UEFI: ISO boot + unattended install + installed-system verification | pending first CI run | iso-test-reports artifact |
| VirtualBox (EFI enabled) | not verified | manual procedure in docs/installation/iso-verification.md |
| Physical UEFI PCs (AMD/Intel CPU; AMD/Intel GPU; NVMe/SATA) | not verified | none |
| NVIDIA proprietary driver | not included | Phase 5 |
