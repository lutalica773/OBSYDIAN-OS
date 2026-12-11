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
