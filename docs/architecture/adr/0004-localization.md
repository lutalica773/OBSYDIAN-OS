# ADR-004: Localization

Status: Accepted. English is the source and default language; Slovenian ships complete; more languages are added as `i18n/<lang>.po`.

- Format: **gettext PO**, domain `obsydian`, template `i18n/obsydian.pot`. Compiled to `/usr/share/locale/<lang>/LC_MESSAGES/obsydian.mo`
  in CI before the image build (`scripts/i18n_tool.py compile`), so no binary catalogs live in git.
- Consumers: C++/QML (Qt 6) apps through KDE ki18n (`i18n()`), Python services through stdlib `gettext`.
- Rules enforced by `scripts/i18n_tool.py check` (part of `make test`): every template string translated, no fuzzy or stale entries,
  placeholders (`%1`, `%s`, `{name}`) preserved, brand names (OBSYDIAN ..., OBSYDI AI) unchanged, no shortened product names.
- Not translated yet: KDE/Fedora's own interface (needs `langpacks-sl` in the image; to be added once the install method is verified).
- Status: catalog infrastructure Implemented and Tested; no OBSYDIAN application consumes it yet (first consumers: launcher, AI sidebar).
