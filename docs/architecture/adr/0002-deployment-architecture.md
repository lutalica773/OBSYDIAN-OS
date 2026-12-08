# ADR-002: Single deployment architecture

Status: Accepted.

Installer, image, updater and recovery share one mechanism:

- **Image**: OCI image (bootc). Built by CI, signed (cosign) at publish time (Phase 3).
- **Installer**: writes a bootc disk image / runs `bootc install` from that same image (Phase 7). No RPM-by-RPM installation.
- **Update**: `bootc upgrade` against the signed registry image; atomic, previous deployment kept.
- **Recovery**: boots a previous ostree deployment or a recovery image that uses the same tooling.
- Rejected: mixing dnf-based package installation of the base system with image updates.
