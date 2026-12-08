# Third-Party Notices

OBSYDIAN OS is built on upstream open-source software and does not claim
authorship of it.

| Component | Upstream | License |
|---|---|---|
| Linux kernel (basis of "OBSYDIAN Kernel") | kernel.org / Fedora | GPL-2.0-only (with syscall note) |
| Fedora Atomic Desktops (Kinoite) base image | Fedora Project | Per-package licenses |
| KDE Plasma | KDE e.V. | GPL/LGPL/others per package |
| bootc, ostree, systemd, SELinux | respective projects | GPL/LGPL/others |
| bootc-image-builder | osbuild / containers | Apache-2.0 |

Corresponding source for every shipped package is available from the Fedora
source repositories. Per-package license text ships inside the image under
`/usr/share/licenses/`. "Fedora" is a trademark of Red Hat, Inc.; OBSYDIAN OS
is not affiliated with or endorsed by the Fedora Project.

The image keeps `ID_LIKE=fedora` and a diagnostic section in
`/usr/lib/os-release` (`OBSYDIAN_UPSTREAM_BASE`) so the underlying system
stays technically transparent.
