# Known issues (as of the 2026-12-14 CI run)

| # | Issue | Impact | Next step |
|---|---|---|---|
| 1 | Installer ISO never built or booted | no installable media yet | run the "Build OBSYDIAN OS installer ISO" workflow; send `iso-test-reports` |
| 2 | Boot splash not in the verified image | boot shows raw systemd text | apply/merge the boot-splash step; the suite will then pass instead of skip |
| 3 | Stock Kickoff launcher in the session | start menu differs from the design | wrap `applications/shell` as a Plasma widget |
| 4 | First-boot setup wizard uses the stock Fedora background and "Plasma Desktop" wording | brand break on first boot | installer phase (Anaconda creates the user; wizard is disabled after ISO installs) |
| 5 | KDE Wallet dialog on first login | confusing first run | design a deliberate first-run flow; do not disable the wallet |
| 6 | Update test uses an unsigned local registry | signature verification not exercised | enable and test a signature policy (cosign keyless) |
| 7 | 10 journal errors per boot, unbaselined | possible hidden faults | capture the list and baseline it |
| 8 | No physical hardware tested; VirtualBox, Secure Boot, NVIDIA untested | no hardware claims possible | manual procedure in docs/installation/iso-verification.md |
| 9 | Shutdown phase checks QEMU exit only | clean unmount not proven | add a check of the previous boot's journal for a clean shutdown |
