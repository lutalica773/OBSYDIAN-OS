# ADR-001: Linux foundation

Status: Accepted (2026-12-08). Evidence level: desk research; not yet validated by a boot test.

## Decision
OBSYDIAN OS is a **bootc image derived from Fedora Atomic Desktops "Kinoite"**
(KDE Plasma), built with a Universal Blue-style pattern: a `Containerfile` layered
on an upstream bootc image, disk images produced by `bootc-image-builder`,
updates delivered as signed OCI images.

Base image: `quay.io/fedora-ostree-desktops/kinoite:<FEDORA_VERSION>`, pinned by digest in
`build/image/base-image.lock`. The tag must be verified by `scripts/resolve-base.sh`
(CI fails if it does not resolve).

## Options evaluated
| Criterion | Fedora Kinoite + bootc (chosen) | Bazzite-derived | Universal Blue main | Custom distro |
|---|---|---|---|---|
| Plasma desktop | native | yes | yes | build ourselves |
| Atomic update + rollback | bootc/ostree | same | same | build ourselves |
| NVIDIA | RPM Fusion/akmods, we add | included | included | ourselves |
| SELinux enforcing | default | default | default | ourselves |
| Secure Boot | Fedora shim/signed kernel | inherits | inherits | ourselves |
| Branding control | full | fights existing branding/ujust/Steam-deck patches | moderate | full |
| Maintenance cost | low | lowest short-term, couples us to a gaming-handheld-oriented stack | low | very high |
| Licensing clarity | clear | clear, many layers | clear | ourselves |

## Rationale
- Bazzite gives gaming components quickly, but its handheld/HTPC variants, scripts and
  branding must be unpicked to satisfy our mandatory identity. We keep it as a
  **reference for gaming package selection** (Phase 4), not as a base.
- Plain Kinoite is the smallest upstream that already provides: image-based updates,
  SELinux enforcing, Plasma, Secure Boot-signed shim and kernel.
- bootc keeps installer, update and recovery on **one** mechanism (OCI image + ostree
  deployments), satisfying the "one coherent deployment architecture" requirement.

## Consequences / risks
- R-001 (**occurred 2026-12-16**): `bootc-image-builder` chooses its installer repositories from the image's os-release `ID`+`VERSION_ID`; for ISO builds `ID=obsydian` failed with
  "requested repository not found: for distribution obsydian-44". The ISO payload is therefore built with `OS_ID=fedora` (NAME stays "OBSYDIAN OS").
  Disk images (qcow2) accepted `ID=obsydian`. Revisit when bootc-image-builder supports a distro override. Original note: `bootc-image-builder` may not accept an unknown `ID` in os-release. Mitigation: build arg `OS_ID`
  (default `obsydian`); CI retries with `OS_ID=fedora` and records the fallback.
- R-002: NVIDIA proprietary modules + Secure Boot need MOK/akmods signing: Phase 5.
- R-003: Fedora tag/digest availability was not verifiable from the authoring sandbox.
- R-004: Bit-for-bit reproducibility is **not** claimed. We pin the base digest, set
  `SOURCE_DATE_EPOCH`, and record package manifests; RPM repository content is not snapshotted yet.
- "OBSYDIAN Kernel" in Phase 1 is the stock Fedora kernel. A custom patch set/config is a later ADR.
