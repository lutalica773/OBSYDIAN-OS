# Known issues (as of the 2026-12-14 CI run)

| # | Issue | Impact | Next step |
|---|---|---|---|
| 1 | ISO verified in QEMU only | VirtualBox, Secure Boot, real hardware unknown | manual procedure in docs/installation/iso-verification.md |
| 2 | Boot splash not in the verified image | boot shows raw systemd text | apply/merge the boot-splash step; the suite will then pass instead of skip |
| 3 | Stock Kickoff launcher in the session | start menu differs from the design | wrap `applications/shell` as a Plasma widget |
| 4 | First-boot setup wizard uses the stock Fedora background and "Plasma Desktop" wording | brand break on first boot | installer phase (Anaconda creates the user; wizard is disabled after ISO installs) |
| 5 | KDE Wallet dialog on first login | confusing first run | design a deliberate first-run flow; do not disable the wallet |
| 6 | Update test uses an unsigned local registry | signature verification not exercised | enable and test a signature policy (cosign keyless) |
| 7 | 10 journal errors per boot, unbaselined | possible hidden faults | capture the list and baseline it |
| 8 | No physical hardware tested; VirtualBox, Secure Boot, NVIDIA untested | no hardware claims possible | manual procedure in docs/installation/iso-verification.md |
| 9 | Shutdown phase checks QEMU exit only | clean unmount not proven | add a check of the previous boot's journal for a clean shutdown |
| 10 | Interactive installer lacked Language/Keyboard/Time & Date screens | requirement partly met | language screen confirmed in the second ISO; confirm keyboard and Time & Date manually |
| 11 | Installer sidebar shows the Fedora logo/theme; ISO label is `Fedora-S-dvd-x86_64-44` | partial branding | evaluate `bootc-installer` (ADR-005) |
| 12 | Installed systems point updates at `ghcr.io/lutalica773/obsydian-os:latest`, which exists only after a tagged release | `bootc upgrade` fails until then | publish the first tagged release (parts: the ISO is ~4.6 GB, 3 release assets) |
| 13 | Install test used a CI kickstart (local registry), not the release kickstart's `%post` | the ghcr switch path is untested | exercise it after the first publish |
| 14 | VirtualBox users reported "not enough free space" with 25 GB and 200 GB disks | install blocked | **not reproduced** by CI installs (3 GB RAM / 16 GB disk pass); suspect the graphical installer's partitioning; need the exact message, the step, and VM RAM/disk settings |
| 15 | ~~Second ISO's suite stopped at a too-literal locale check~~ | resolved | third ISO passed all 8 phases |
| 16 | ~~ISO artifact not uploaded when the install test failed~~ | resolved | ISO + STATUS.txt are uploaded whenever the structure check passes |
| 17 | ISO builds are not reproducible (same commit, different checksum) | cannot verify a build by recompiling | identify by SHA-256; pin packages and set SOURCE_DATE_EPOCH for the installer build later |
