#!/usr/bin/env python3
"""Generate the OBSYDIAN shell glyph icons (24x24 SVG, original artwork) into qml/ObsydianShell/icons/."""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "qml/ObsydianShell/icons"
S = "#CDBBFF"      # glyph stroke
ICONS = {
 "search": '<circle cx="10.5" cy="10.5" r="6"/><path d="M15 15l5.5 5.5"/>',
 "lock": '<rect x="5" y="11" width="14" height="9" rx="2.2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
 "logout": '<path d="M10 5H6.5A2.5 2.5 0 0 0 4 7.5v9A2.5 2.5 0 0 0 6.5 19H10"/><path d="M15 8l4 4-4 4M19 12H9.5"/>',
 "power": '<path d="M12 3.5v8"/><path d="M7.3 6.6a7.2 7.2 0 1 0 9.4 0"/>',
 "star": '<path d="M12 3.5l2.6 5.4 5.9.8-4.3 4.1 1 5.9L12 16.9l-5.2 2.8 1-5.9L3.5 9.7l5.9-.8z" fill="%s"/>' % S,
 "grid": '<rect x="4" y="4" width="6.5" height="6.5" rx="1.5" fill="%s"/><rect x="13.5" y="4" width="6.5" height="6.5" rx="1.5" fill="%s"/><rect x="4" y="13.5" width="6.5" height="6.5" rx="1.5" fill="%s"/><rect x="13.5" y="13.5" width="6.5" height="6.5" rx="1.5" fill="%s"/>' % (S, S, S, S),
 "gamepad": '<path d="M7.5 8h9a4.5 4.5 0 0 1 4.4 5.4l-.4 2a2.7 2.7 0 0 1-4.6 1.3L14 15h-4l-1.9 1.7a2.7 2.7 0 0 1-4.6-1.3l-.4-2A4.5 4.5 0 0 1 7.5 8z"/><path d="M8 10.5v3M6.5 12h3"/><circle cx="15.2" cy="11" r=".9" fill="%s"/><circle cx="17.4" cy="13" r=".9" fill="%s"/>' % (S, S),
 "media": '<rect x="3.5" y="5" width="17" height="14" rx="3"/><path d="M10 9.2l5 2.8-5 2.8z" fill="%s"/>' % S,
 "gear": '<circle cx="12" cy="12" r="3"/><circle cx="12" cy="12" r="7.6" stroke-width="3.2" stroke-dasharray="3.1 3.1"/><circle cx="12" cy="12" r="6"/>',
 "code": '<path d="M8 8l-4.5 4L8 16M16 8l4.5 4L16 16M13.6 5.5l-3.2 13"/>',
 "globe": '<circle cx="12" cy="12" r="8.5"/><ellipse cx="12" cy="12" rx="3.6" ry="8.5"/><path d="M3.5 12h17"/>',
 "folder": '<path d="M3.5 7.5a2 2 0 0 1 2-2H9l2 2.2h7.5a2 2 0 0 1 2 2V17a2 2 0 0 1-2 2h-13a2 2 0 0 1-2-2z"/>',
 "help": '<circle cx="12" cy="12" r="8.8"/><path d="M9.6 9.6a2.5 2.5 0 1 1 3.6 2.2c-.8.4-1.2 1-1.2 1.8"/><circle cx="12" cy="16.8" r=".9" fill="%s"/>' % S,
 "spark": '<path d="M12 3l2.1 6.4L20.5 12l-6.4 2.6L12 21l-2.1-6.4L3.5 12l6.4-2.6z" fill="%s"/>' % S,
 "send": '<path d="M4 11.5L20 4l-5.5 16-3-6.5z" fill="%s"/>' % S,
 "pulse": '<path d="M2.5 12H7l2.3-6 3.4 12 2.5-6h6.3"/>',
 "cube": '<path d="M12 3l8 4.5v9L12 21l-8-4.5v-9z"/><path d="M12 12l8-4.5M12 12v9M12 12L4 7.5"/>',
 "chart": '<path d="M5.5 20v-7M12 20V5M18.5 20v-10" stroke-width="3.4"/>',
 "wrench": '<path d="M14.8 4.6a4.2 4.2 0 0 0-4.7 5.7L4.2 16.2a1.9 1.9 0 0 0 2.7 2.7l5.9-5.9a4.2 4.2 0 0 0 5.7-4.7l-2.7 2.7-2.4-.6-.6-2.4z"/>',
 "monitor": '<rect x="3" y="4.5" width="18" height="12" rx="2"/><path d="M8.5 20h7M12 16.5V20"/>',
 "trash": '<path d="M4.5 7h15M9.5 7V4.8h5V7"/><path d="M6.5 7l1 12.2h9l1-12.2M10 10.5v6M14 10.5v6"/>',
 "terminal": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M7 9.5l3 2.5-3 2.5M12.5 15h4.5"/>',
 "bag": '<path d="M5.5 8.5h13l1 11.5h-15z"/><path d="M9 8.5a3 3 0 0 1 6 0"/>',
 "shield": '<path d="M12 3l7 3v5.8c0 4.6-3 7.7-7 9.2-4-1.5-7-4.6-7-9.2V6z"/><path d="M9 12l2.2 2.2L15.2 10"/>',
 "volume": '<path d="M4 9.5v5h3.8L13 18.5v-13L7.8 9.5z" fill="%s"/><path d="M16 9a4.2 4.2 0 0 1 0 6M18.4 6.6a7.6 7.6 0 0 1 0 10.8"/>' % S,
 "wifi": '<path d="M3 9.2a14 14 0 0 1 18 0M6 12.6a9.5 9.5 0 0 1 12 0M9 16a5 5 0 0 1 6 0"/><circle cx="12" cy="19" r="1.1" fill="%s"/>' % S,
 "battery": '<rect x="3" y="7.5" width="16" height="9" rx="2.2"/><path d="M21 10.5v3"/><rect x="5" y="9.5" width="9" height="5" rx="1" fill="%s"/>' % S,
 "record": '<circle cx="12" cy="12" r="8.5"/><circle cx="12" cy="12" r="3.2" fill="%s"/><path d="M12 3.5v5M5.3 15.8l4.3-2.5M18.7 15.8l-4.3-2.5"/>' % S,
}

def svg(body: str) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="{S}" '
            f'stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">{body}</svg>\n')

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in ICONS.items():
        (OUT / f"{name}.svg").write_text(svg(body))
    print(f"wrote {len(ICONS)} icons")
