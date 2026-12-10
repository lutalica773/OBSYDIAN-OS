"""OBSYDIAN primary emblem: violet crystal gem with two obsidian shards (+ ring variant).
Geometry was traced from the approved wallpaper artwork (branding/wallpaper/obsydian-wallpaper-source.png).
One geometry drives both the SVG and the PNG renderers."""
from __future__ import annotations
from PIL import Image, ImageDraw, ImageFilter

# Points traced in the zoomed-crop space of the artwork, mapped into a 1000x1000 logo canvas.
_K, _CX, _CY = 1.04, 411.0, 498.5
def T(x: float, y: float) -> tuple[float, float]:
    return (round((x - _CX) * _K + 500, 1), round((y - _CY) * _K + 500, 1))

A, L, R, C, D = T(443, 85), T(195, 375), T(612, 358), T(413, 528), T(413, 850)
LS = [T(122, 405), T(80, 598), T(400, 908), T(300, 575), T(215, 598)]
RS = [T(690, 405), T(742, 590), T(435, 895), T(545, 572), T(610, 592)]

# (polygon, fill, edge colour, edge alpha 0-255) drawn in order: shards first, gem in front.
POLYS = [
    ([LS[0], LS[1], LS[4]], "#2A1E6E", "#8F6DFF", 150), ([LS[0], LS[4], LS[3]], "#221758", "#8F6DFF", 150),
    ([LS[1], LS[2], LS[3], LS[4]], "#150D3A", "#6A45E2", 140),
    ([RS[0], RS[1], RS[4]], "#2A1E6E", "#8F6DFF", 150), ([RS[0], RS[4], RS[3]], "#221758", "#8F6DFF", 150),
    ([RS[1], RS[2], RS[3], RS[4]], "#150D3A", "#6A45E2", 140),
    ([L, C, D], "#4B2FB8", "#CDBBFF", 170), ([C, R, D], "#6740DA", "#CDBBFF", 170),
    ([A, L, C], "#8E6BFF", "#E3D9FF", 220), ([A, C, R], "#5A38CC", "#E3D9FF", 220),
]
ACCENT = "#7C5CFF"

def _hex(c: str, a: int = 255):
    c = c.lstrip("#")
    return (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), a)

def crystal_svg(size: int = 1000, ring: bool = False) -> str:
    g = []
    for pts, fill, edge, ea in POLYS:
        d = " ".join(f"{x},{y}" for x, y in pts)
        g.append(f'<polygon points="{d}" fill="{fill}" stroke="{edge}" stroke-opacity="{ea/255:.2f}" stroke-width="3" stroke-linejoin="round"/>')
    body = "\n  ".join(g)
    head = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000" width="{size}" height="{size}" role="img" aria-label="OBSYDIAN OS">\n'
    if not ring:
        return head + f"  {body}\n</svg>\n"
    return (head + f'<defs><filter id="glow"><feGaussianBlur stdDeviation="14"/></filter></defs>\n'
            f'<circle cx="500" cy="500" r="440" fill="none" stroke="{ACCENT}" stroke-width="34" filter="url(#glow)" opacity="0.8"/>\n'
            f'<circle cx="500" cy="500" r="440" fill="none" stroke="#140E34" stroke-width="56"/>\n'
            f'<circle cx="500" cy="500" r="466" fill="none" stroke="{ACCENT}" stroke-width="6"/>\n'
            f'<circle cx="500" cy="500" r="414" fill="none" stroke="#B49BFF" stroke-width="4" stroke-opacity="0.8"/>\n'
            f'<g transform="translate(500 500) scale(0.60) translate(-500 -500)">\n  {body}\n</g>\n</svg>\n')

def draw_crystal(img: Image.Image, cx: float, cy: float, scale: float, glow: bool = True) -> None:
    """Draw the emblem onto an RGBA image centred at (cx, cy); scale = canvas px per logo unit."""
    ss = 3
    size = max(8, int(1000 * scale))
    layer = Image.new("RGBA", (size * ss, size * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    f = scale * ss
    for pts, fill, edge, ea in POLYS:
        pl = [(x * f, y * f) for x, y in pts]
        d.polygon(pl, fill=_hex(fill))
        d.line(pl + [pl[0]], fill=_hex(edge, ea), width=max(2, int(3 * f)), joint="curve")
    layer = layer.resize((size, size), Image.LANCZOS)
    ox, oy = int(cx - size / 2), int(cy - size / 2)
    if glow:
        gl = Image.new("RGBA", img.size, (0, 0, 0, 0))
        halo = Image.new("RGBA", layer.size, _hex(ACCENT, 0))
        halo.putalpha(layer.getchannel("A").point(lambda v: int(v * 0.85)))
        gl.paste(halo, (ox, oy))
        img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(max(1.0, scale * 34))))
    tmp = Image.new("RGBA", img.size, (0, 0, 0, 0)); tmp.paste(layer, (ox, oy))
    img.alpha_composite(tmp)

def render_icon(size: int, ring: bool = False, glow: bool = True) -> Image.Image:
    ss = 2
    S = size * ss
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    if ring:
        rl = Image.new("RGBA", (S, S), (0, 0, 0, 0)); rd = ImageDraw.Draw(rl)
        def circ(r, w, col):
            rd.ellipse((S / 2 - r * S / 1000, S / 2 - r * S / 1000, S / 2 + r * S / 1000, S / 2 + r * S / 1000), outline=col, width=max(1, int(w * S / 1000)))
        circ(440, 56, _hex("#140E34")); circ(466, 7, _hex(ACCENT)); circ(414, 4, _hex("#B49BFF", 210))
        img.alpha_composite(rl.filter(ImageFilter.GaussianBlur(S * 0.014)))
        img.alpha_composite(rl)
        draw_crystal(img, S / 2, S / 2, S / 1000 * 0.60, glow=glow)
    else:
        draw_crystal(img, S / 2, S / 2, S / 1000 * 0.96, glow=glow and size >= 128)
    return img.resize((size, size), Image.LANCZOS)
