# ADR-005: Installer and bootable ISO

Status: Accepted (2026-12-12). Evidence: design + unit tests; **not yet proven by a CI ISO build** (see docs/installation/iso-verification.md).

## Decision
The OBSYDIAN OS installer ISO is built by **bootc-image-builder (`anaconda-iso`)** from the same OCI image the system updates from.
**Anaconda** (the Fedora installer) is the installer engine. The ISO embeds the OS image, so installation works offline; after
installation the system is switched to track the registry image (`bootc switch --mutate-in-place`), so updates and rollback are the
normal bootc mechanism (ADR-002: one deployment architecture for image, installer, update and recovery).

## Why not a from-scratch installer
Partitioning, EFI system partition, bootloader, disk encryption, account creation, timezone and keyboard handling are security-critical
and destructive. Anaconda has years of testing on exactly these (including `ostreecontainer` deployment of bootc images).
Re-implementing them would add risk and delay without improving the result for the user.

## Consequences (honest limits)
- The installer screens are **Anaconda's**. OBSYDIAN branding is applied to the ISO file name (the volume label is chosen by bootc-image-builder; the verifier reports whether it is branded but does not fail on it), the installed system
  (os-release, logo, theme, wallpaper) and the first-boot experience. Fully OBSYDIAN-branded installer screens would need a custom
  installer front-end (option B: a Qt app driving `bootc install to-disk` and partitioning APIs). Deferred until the ISO is proven end to end.
- bootc-image-builder's ISO workflow is labelled a **technology preview** upstream/by Red Hat. `[customizations.user]` cannot be combined with a
  kickstart, so users are created by Anaconda.
- ISO size = OS image + installer (several GB). GitHub release assets are limited to **2 GiB**, so releases publish the ISO in parts
  (see JOIN.txt); the Actions artifact is the single-file download.
- Secure Boot: the installer and installed system use Fedora's signed shim/GRUB and kernel, so UEFI Secure Boot is expected to work; **untested**.
- Image signing: tagged builds sign the published image with cosign (keyless). **Client-side verification policy is not enabled yet**
  (needs a tested `containers/policy.json` + sigstore registry config); until then updates are authenticated only by TLS to ghcr.io.
- Recovery environment: a command-line tool (`obsydian-recovery`) ships in the image; the previous deployment stays selectable in the boot menu;
  the installer ISO's rescue mode covers boot repair. A standalone bootable OBSYDIAN Recovery image is **not implemented**.

## Identity of the ISO payload (decision of 2026-12-16)
bootc-image-builder reads the payload's os-release (`ID`, `VERSION_ID`) to find installer repositories. Unknown IDs (`obsydian-44`) fail, so the
ISO payload sets `ID=fedora` while `NAME`, `PRETTY_NAME`, `LOGO` and `OBSYDIAN_*` stay OBSYDIAN. Systems installed from the ISO track that same image,
so installed systems report `ID=fedora`. Installer safety: BIB's `anaconda-iso` can be unattended (first disk); our kickstart contains no disk,
account or reboot commands, and `verify_iso.py` fails the build if the embedded kickstart does.

## Test strategy
- Static: kickstart syntax (pykickstart), ISO9660/El Torito/UEFI entry checks, "not a renamed disk image" checks, checksum + manifest.
- Dynamic (CI, QEMU/OVMF UEFI): boot the ISO and capture installer screenshots; unattended install of the *release payload* into a blank
  disk with a CI-only kickstart; boot the installed disk and run the full verification suite (branding, SELinux, standard-user privileges,
  reboot, update to a newer image, rollback, power loss, shutdown, network).
- Not possible in CI: VirtualBox itself, physical hardware, driving the interactive Anaconda screens. Manual procedure provided.
