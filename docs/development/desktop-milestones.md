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
