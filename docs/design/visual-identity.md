# OBSYDIAN OS visual identity (decisions of 2026-12-09)

## Official decisions
1. **Primary symbol: the violet crystal** (inside the ring for splash/wallpaper). The blue brushed-steel logo is preserved as an
   alternative asset in `branding/logo/alternative-steel/`.
2. **Primary accent `#7C5CFF`**, on a dark obsidian base (`branding/palette.json` is the single source of truth; the KDE color
   scheme and Plasma theme colors are generated from it).
3. **Application names** are exactly those in `branding/names.json`. The assistant is "OBSYDI AI". No other application name is shortened.
4. **Default language English**; Slovenian is a complete additional language. All interface text goes through gettext catalogs (`i18n/`).
5. **Wallpaper**: clean artwork only (no panels, icons, menus, text).
Design reference: `docs/design/reference-mockup.png` (layout and mood only; it contains Slovenian UI text and the old shortened
app names, which are intentionally not reproduced).

## Provenance and limits
- **Wallpaper**: the approved painted artwork supplied by the project owner is stored unmodified as
  `branding/wallpaper/obsydian-wallpaper-source.png` (1672x941). The 1080p/1440p/4K files are cover-cropped to 16:9 and resized by
  `scripts/build_wallpapers.py`. **1440p and 4K are upscaled** (mild unsharp + fine grain): a higher-resolution original would be sharper.
  The earlier procedural artwork remains available as `--procedural`.
- **Logo**: the crystal emblem is a **vector redraw traced from that artwork** (`scripts/brand_art.py`): violet faceted gem with two
  obsidian shards, plus a ring variant. It is not a pixel extraction; it scales cleanly and has a transparent background.
  To use different artwork, replace the files in `branding/logo/`, then run `python3 scripts/validate_branding.py --update`.
- Rights: the owner confirms they hold the rights to supplied artwork; brand assets are covered by project branding terms, not MIT.

## Milestones (status per docs/development/status-taxonomy.md)
| # | Milestone | Implemented | Tested | Visually verified on running desktop |
|---|---|---|---|---|
| 1 | Color scheme + Plasma theme (colors) | yes | static + in-VM file checks | pending screenshots |
| 2 | Top panel + floating dock (Plasma layout script) | yes | syntax + structure + stored-config evidence | **verified on the running VM desktop** (2026-12-14): "OBSYDIAN OS" label, floating dock, 4 launchers |
| 3 | Wallpaper (1080p/1440p/4K, from approved artwork) | yes | size/dark/metadata + hash checks | pending |
| 3 | Login screen (Plasma Login Manager) | yes: distro default wallpaper in `/usr/lib/plasmalogin/defaults.conf` | in-VM check | **verified** (2026-12-14) after logout; the first-boot setup wizard still shows the stock background |
| 4 | OBSYDIAN application launcher | UI component yes (`applications/shell`); Plasma widget wrapper not yet | logic + render tests | rendered offscreen only; not yet in the running desktop |
| 5 | OBSYDI AI sidebar | visual prototype yes (labelled, never answers) | honesty-guard + render tests | offscreen only; no AI backend (Phase 6) |
