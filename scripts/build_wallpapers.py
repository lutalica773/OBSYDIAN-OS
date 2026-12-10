#!/usr/bin/env python3
"""Build OBSYDIAN wallpapers (1080p, 1440p, 4K) as a Plasma wallpaper package.

Default source: branding/wallpaper/obsydian-wallpaper-source.png (the approved painted artwork, no UI/text/icons).
It is cover-cropped to 16:9 and resized with Lanczos; sizes above the source resolution are UPSCALED (soft detail) and get
a mild unsharp + fine grain to hide banding. Supply a higher-resolution original for a sharper 4K result:
    python3 scripts/build_wallpapers.py --source path/to/artwork.png
Fallback: --procedural renders the deterministic procedural artwork instead.
"""
from __future__ import annotations
import argparse
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import brand_art as art

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build/image/files/usr/share/wallpapers/Obsydian/contents/images"
DEFAULT_SOURCE = ROOT / "branding/wallpaper/obsydian-wallpaper-source.png"
SIZES = {"1920x1080": (1920, 1080), "2560x1440": (2560, 1440), "3840x2160": (3840, 2160)}
W, H = 3840, 2160

def lerp(a, b, t):
    return a + (b - a) * t

def clouds(rng, w, h, scale, octaves=5):
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        s = max(2, int(scale / (2 ** o)))
        small = rng.random((h // s + 2, w // s + 2)).astype(np.float32)
        img = Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC)
        out += np.asarray(img, np.float32) / 255 * amp
        tot += amp; amp *= 0.55
    return out / tot

def ridge(rng, w, base, rough, detail=9):
    pts = np.array([0.0, 0.0])
    n = 2
    arr = np.array([rng.uniform(-1, 1), rng.uniform(-1, 1)], np.float32)
    amp = 1.0
    for _ in range(detail):
        mid = (arr[:-1] + arr[1:]) / 2 + rng.uniform(-1, 1, len(arr) - 1) * amp
        new = np.empty(len(arr) + len(mid), np.float32)
        new[0::2], new[1::2] = arr, mid
        arr = new; amp *= rough
    x = np.linspace(0, len(arr) - 1, w)
    return np.interp(x, np.arange(len(arr)), arr)

def render() -> Image.Image:
    rng = np.random.default_rng(20261209)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # --- sky: deep violet-black gradient + nebula
    t = yy / H
    sky = np.stack([lerp(8, 20, t), lerp(6, 12, t), lerp(20, 44, t)], -1)
    neb = clouds(rng, W, H, 700)
    neb2 = clouds(rng, W, H, 300)
    mask = np.clip((neb - 0.45) * 2.4, 0, 1) * np.clip(1.1 - t * 1.2, 0, 1)
    sky += mask[..., None] * np.array([46, 22, 92], np.float32) * (0.5 + neb2[..., None])
    # glow behind emblem
    cx, cy = W * 0.5, H * 0.40
    r = np.hypot(xx - cx, (yy - cy) * 1.0)
    sky += (np.exp(-(r / 760) ** 2)[..., None] * np.array([70, 38, 150], np.float32))
    img = Image.fromarray(np.clip(sky, 0, 255).astype(np.uint8)).convert("RGBA")
    # --- stars
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    for _ in range(1400):
        x, y = rng.uniform(0, W), rng.uniform(0, H * 0.62)
        b = int(rng.uniform(60, 255) * (1 - y / (H * 0.7)))
        s = rng.choice([1, 1, 1, 2, 2, 3])
        sd.ellipse((x, y, x + s, y + s), fill=(200 + int(rng.uniform(0, 55)) if False else 215, 205, 255, max(30, b)))
    img.alpha_composite(st.filter(ImageFilter.GaussianBlur(0.8)))
    # --- planet and moon (right side)
    pl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pd = ImageDraw.Draw(pl)
    px, py, pr = int(W * 0.86), int(H * 0.31), int(H * 0.24)
    pd.ellipse((px - pr, py - pr, px + pr, py + pr), fill=(24, 18, 46, 255))
    sh = np.zeros((H, W), np.float32)
    rr = np.hypot(xx - px, yy - py)
    rim = np.clip(1 - np.abs(rr - pr) / 6, 0, 1) * np.clip(((xx - px) * -1 + (yy - py) * -0.6) / pr, 0, 1)
    pl_arr = np.asarray(pl, np.float32)
    inside = (rr < pr)[..., None]
    shade = np.clip(1 - rr / pr, 0, 1)[..., None]
    tex = clouds(rng, W, H, 160, 4)[..., None]
    pl_arr[..., :3] = np.where(inside, (np.array([30, 22, 60]) + shade * np.array([40, 26, 96])) * (0.7 + 0.6 * tex), 0)
    pl_arr[..., :3] += rim[..., None] * np.array([190, 150, 255]) * 1.6
    pl_arr[..., 3] = np.where(inside[..., 0], 255, 0)
    pl = Image.fromarray(np.clip(pl_arr, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.2))
    img.alpha_composite(pl)
    mx, my, mr = int(W * 0.70), int(H * 0.13), 62
    moon = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(moon).ellipse((mx - mr, my - mr, mx + mr, my + mr), fill=(120, 105, 190, 255))
    img.alpha_composite(moon.filter(ImageFilter.GaussianBlur(1.5)))
    # --- ring + crystal emblem
    ring = Image.new("RGBA", (W, H), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
    R = int(H * 0.27)
    for k, (col, wd) in enumerate([((124, 92, 255, 255), 26), ((180, 155, 255, 255), 8)]):
        rd.ellipse((cx - R, cy - R, cx + R, cy + R), outline=col, width=wd)
    halo = ring.filter(ImageFilter.GaussianBlur(26))
    halo2 = ring.filter(ImageFilter.GaussianBlur(70))
    img.alpha_composite(halo2); img.alpha_composite(halo); img.alpha_composite(ring)
    art.draw_crystal(img, cx, cy, H * 0.000500, glow=True)
    # --- mountains (silhouettes, three layers) + lake
    horizon = int(H * 0.72)
    layers = [(0.46, 0.58, (46, 34, 92), (22, 16, 48)), (0.36, 0.60, (34, 25, 70), (14, 10, 32)), (0.26, 0.64, (20, 14, 44), (8, 6, 18))]
    land = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gy = np.clip((yy - H * 0.22) / (horizon - H * 0.22), 0, 1)[..., None]
    for i, (hgt, rough, c_top, c_bot) in enumerate(layers):
        prof = ridge(rng, W, 0, rough)
        env = np.abs(np.linspace(-1, 1, W))
        top = horizon - (prof * 0.5 + 0.5) * H * hgt * (0.10 + 0.95 * env ** 1.7) - H * 0.012 * i
        poly = [(0, horizon + 4)] + [(x, float(top[x])) for x in range(0, W, 2)] + [(W, horizon + 4)]
        mask = Image.new("L", (W, H), 0); ImageDraw.Draw(mask).polygon(poly, fill=255)
        mask = mask.filter(ImageFilter.GaussianBlur(1.4 + i * 0.5))
        col = np.array(c_top, np.float32) * (1 - gy) + np.array(c_bot, np.float32) * gy
        layer = Image.fromarray(np.dstack([np.clip(col, 0, 255).astype(np.uint8), np.asarray(mask)]), "RGBA")
        edge = ImageChops.subtract(mask, mask.transform(mask.size, Image.AFFINE, (1, 0, 0, 0, 1, 6)))
        rim_l = Image.new("RGBA", (W, H), (160, 120, 255, 0)); rim_l.putalpha(edge.point(lambda v: int(v * (0.70 - i * 0.15))))
        land.alpha_composite(layer); land.alpha_composite(rim_l.filter(ImageFilter.GaussianBlur(1.3)))
    img.alpha_composite(land)
    # lake: reflect upper scene, darken, ripple, fade
    top_part = img.crop((0, 0, W, horizon))
    refl = top_part.transpose(Image.FLIP_TOP_BOTTOM).resize((W, H - horizon), Image.BICUBIC)
    ra = np.asarray(refl, np.float32)
    ys = yy[horizon:, :]
    ripple = np.sin(ys / 9.0 + clouds(rng, W, H - horizon, 120) * 14) * 0.5 + 0.5
    k = (np.clip(0.55 - (ys - horizon) / (H - horizon) * 0.42, 0.05, 0.6) * (0.75 + 0.25 * ripple))[..., None]
    base = np.array([10, 7, 22], np.float32)
    lake = ra[..., :3] * k + base * (1 - k)
    lake_img = Image.fromarray(np.clip(lake, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.2)).convert("RGBA")
    img.paste(lake_img, (0, horizon))
    # soft shoreline glow
    sl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(sl).rectangle((0, horizon - 2, W, horizon + 3), fill=(124, 92, 255, 70))
    img.alpha_composite(sl.filter(ImageFilter.GaussianBlur(5)))
    # --- vignette, grade, dither
    arr = np.asarray(img.convert("RGB"), np.float32)
    v = 1 - 0.55 * np.clip((np.hypot((xx - W / 2) / (W / 2), (yy - H / 2) / (H / 2)) - 0.35) / 0.95, 0, 1) ** 1.6
    arr *= v[..., None]
    arr += rng.normal(0, 1.1, arr.shape).astype(np.float32)             # dithering against banding
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

def cover_crop_16x9(im: Image.Image) -> Image.Image:
    w, h = im.size
    tw = min(w, int(h * 16 / 9)); th = int(tw * 9 / 16)
    x0, y0 = (w - tw) // 2, (h - th) // 2
    return im.crop((x0, y0, x0 + tw, y0 + th))

def fit(im: Image.Image, size: tuple[int, int]) -> Image.Image:
    out = im.resize(size, Image.LANCZOS)
    if size[0] > im.size[0]:                                   # upscaled: restore a little edge contrast, add fine grain
        out = out.filter(ImageFilter.UnsharpMask(radius=1.4, percent=55, threshold=2))
        arr = np.asarray(out, np.float32) + np.random.default_rng(7).normal(0, 0.9, (size[1], size[0], 1)).astype(np.float32)
        out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    return out

def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", help="clean approved artwork (no UI/text)")
    ap.add_argument("--procedural", action="store_true", help="render the procedural fallback artwork")
    a = ap.parse_args()
    if a.procedural:
        base = render()
    else:
        src = Path(a.source) if a.source else DEFAULT_SOURCE
        base = cover_crop_16x9(Image.open(src).convert("RGB"))
    OUT.mkdir(parents=True, exist_ok=True)
    for name, size in SIZES.items():
        fit(base, size).save(OUT / f"{name}.jpg", quality=92, subsampling=0, optimize=True, progressive=True)
    fit(base, (960, 540)).save(OUT.parent / "screenshot.jpg", quality=88)

if __name__ == "__main__":
    main()
