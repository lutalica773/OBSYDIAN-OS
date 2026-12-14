# Desktop milestones and validation method
Each milestone is validated with **real screenshots from CI** (`desktop-screenshots` artifact: `boot-*.png` splash frames,
`login-initial.png`, `desktop.png`, `launcher-open.png`, `login-after-logout.png`, `recon.txt`, `capture-report.json`).
A milestone is "visually verified" only after those images were reviewed against `docs/design/reference-mockup.png`.
Screenshot capture does not gate the build (it is `continue-on-error`); the verification suite (`vm_verify.py`) does.
Known unverified assumptions: Plasma panel scripting properties (`floating`, `lengthMode`), the SDDM Breeze theme override, and
which display manager this Fedora release ships. `recon.txt` records the facts needed to settle them.

## Offscreen design review (added)
`applications/shell` can be rendered without a VM (`render_preview.py`); CI uploads `shell-previews` (English and Slovenian) from the
`validate` job. These show the **design target** built from the real components. They are not screenshots of the running desktop:
`desktop-screenshots` (from the VM) remains the only evidence that the Plasma session matches the design.

## Findings from the first real VM screenshots (2026-12-10)
Evidence: `desktop-screenshots` + `verification-report` artifacts from CI.
- **Verification**: all 8 phases passed; branding assets byte-identical in the VM; `mcelog.service` fails (no machine-check hardware in a VM; benign).
- **Login manager is Plasma Login Manager (`plasmalogin`, Plasma 6.8.4 on Fedora 44), not SDDM.** My SDDM theme/autologin config did nothing.
  It was removed, and the `login_theme_config_installed` check (which passed while testing a dead file) was replaced by an informational
  `display_manager` check. Login-screen branding is therefore **not implemented**.
- First boot shows the Plasma initial-setup wizard ("Welcome to Plasma Desktop"; footer reads "Powered by OBSYDIAN OS", so os-release branding works).
  To be handled by OBSYDIAN Installer (Phase 7).
- Boot frames show kernel/systemd text, no splash: the boot-splash step has not been applied to the image.
- No Plasma session started, so panels, dock, theme and wallpaper are **still unverified on the running desktop**.
Next capture run also records: Plasma Login Manager man page and file list, autologin diagnostics (`diagnostics.txt`).

## Second real capture (2026-12-11): the Plasma session starts
Evidence: `desktop-screenshots_1` (autologin via Plasma Login Manager config worked; `plasmashell` running).
- **Works on the real desktop**: painted OBSYDIAN wallpaper, dark violet color scheme, crystal logo as the launcher button in the top panel,
  tray + clock top-right, a **floating, content-sized bottom dock** (so `floating`/`lengthMode` are honoured by Plasma 6.8).
- **Gaps vs the design**: top panel has no "OBSYDIAN OS" label/global menu text; dock shows one broken (blank-document) launcher instead of the four configured
  launchers; the launcher is still stock Kickoff (our QML launcher is not integrated); login screen still shows the stock blue Fedora background;
  the Fedora-branded "Welcome to Fedora!" window opened on first login (now hidden by an autostart override; an OBSYDIAN welcome is future work).
- **Next evidence needed**: `diagnostics.txt` (stored applet config) explains the dock launcher problem; `recon.txt` login-manager sections
  (config files, README, wallpaper service) explain how to set the login wallpaper.

## Third capture (2026-12-11): evidence-driven fixes
- **Dock launchers**: Plasma stored `launchers=` under `[Configuration][Configuration][General]` (one level too deep) so the dock ignored them.
  The layout script now sets applet options through the scripting API (`writeConfig`), and a test forbids the nested path.
- **Login wallpaper**: Plasma Login Manager's distribution default lives in `/usr/lib/plasmalogin/defaults.conf` (`[Greeter][Wallpaper][org.kde.image][General]`).
  The image build now points it at the OBSYDIAN wallpaper, and the build fails if the edit did not apply.
- **Fedora welcome window** still opened despite the autostart override, so it is launched by something else; a system `plasma-welcomerc` (LastSeenVersion) is added and
  the next capture records what starts it (`diagnostics.txt`, "what launched the welcome app").

## Fourth capture (2026-12-14): both fixes confirmed on the running desktop
Evidence: `desktop-screenshots` + `verification-report` from the image-build run; `diagnostics.txt` shows the stored applet config.
- **Dock**: four launchers now appear (Files, Firefox, Terminal, System Settings). Plasma stored `launchers=` under `[Configuration][General]` (the scripting-API fix worked).
- **Top panel**: shows the crystal and the label "OBSYDIAN OS" (`menuLabel` honoured).
- **Login screen**: the OBSYDIAN wallpaper appears after logout (`/usr/lib/plasmalogin/defaults.conf` edit worked).
- **Fedora welcome window**: no longer shown. It was not the autostart file: the user's own `plasma-welcomerc` already marked it seen; the system-level setting stays as belt and braces.
- **New**: a KDE Wallet setup dialog opens on first login. Left as is on purpose (disabling the wallet would weaken credential storage); needs a deliberate first-run design.
- **Still not matching the design**: stock Kickoff launcher (the QML launcher in `applications/shell` is not integrated), no global-menu text unless an app exports a menu,
  the first-boot "Welcome to Plasma Desktop" wizard keeps the stock blue background, boot shows raw systemd text (boot splash not in the image).
