# Logo and brand assets

Source: `branding/logo/obsydian-logo-1024.png` (transparent, derived from the owner-supplied artwork;
black background keyed out so the blue glow composites on any dark surface).
`obsydian-logo-on-dark-1024.png` is the same artwork flattened on #0B0D12 for places without alpha.

Installed in the image: `/usr/share/pixmaps/obsydian-logo.png`, hicolor icons `obsydian-logo` (48-512 px),
and `LOGO=obsydian-logo` in `/usr/lib/os-release` so system info and About pages show it.

Status: Implemented. Not yet visually verified on a running desktop. The repository owner confirms they hold
the rights to the artwork; it is covered by the project's trademark/branding terms, not the MIT license.

Not yet applied (Phase 2): SDDM login theme, Plasma default wallpaper/launcher icon, GRUB menu graphics.
The UEFI firmware logo is controlled by the PC maker and cannot be changed by the OS.
