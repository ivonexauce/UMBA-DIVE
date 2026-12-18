#!/usr/bin/env python3
"""Regenerate UMBA DIVE brand assets from the minimalist UMBA lion logo.

Source: assets/umba-logo-source.png, the clean transparent rendering of the
uploaded UMBA lion mark (assets/umba-logo-source.svg): the light-blue disc and
the lion, with the black tracing background removed.

The lion is recolored to UMBA DIVE pointer orange, #FF6233 (light-mode
Theme.Palette.canopy in app/Sources/FreefallClient/UI/Theme.swift). The light
blue stays as uploaded. The app icon is a simple navy macOS tile with only the
mark: no text, no extra ornament, and enough contrast to read at 16 pt.

Run with a Python that has Pillow installed:
    python3 scripts/generate_brand_assets.py
This is an asset-maintenance helper, not a build or runtime dependency.
"""

from __future__ import annotations

import base64
import io
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "umba-logo-source.png"
ASSETS = ROOT / "assets"
DOCS = ROOT / "docs"

# UMBA DIVE pointer orange: Theme.Palette.canopy (light mode) = #FF6233.
POINTER_ORANGE = np.array([255.0, 98.0, 51.0])


def recolor_logo(img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert("RGBA"), dtype=np.float64)
    r, g, b, al = (a[..., i] for i in range(4))
    warm = (al > 0) & (r > b + 12) & (r > 35) & (r > g - 12)
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    # Anchor at the upper range of the gold highlights: the brightest warm
    # artwork becomes exactly pointer orange #FF6233, and darker shading is a
    # proportional shade of the same hue (no clipping to yellow).
    anchor = float(np.percentile(lum[warm], 72))
    scale = np.clip(lum / anchor, 0.30, 1.0)
    out = a.copy()
    for i, base in enumerate(POINTER_ORANGE):
        out[..., i][warm] = np.clip(base * scale[warm], 0, 255)
    return Image.fromarray(np.round(out).astype(np.uint8), "RGBA")


def fit_resize(img: Image.Image, width: int) -> Image.Image:
    im2 = img.crop(img.getbbox())
    h = max(1, round(im2.height * width / im2.width))
    return im2.resize((width, h), Image.LANCZOS)


def save_square_fit(img: Image.Image, size: int, path: Path, fit: float) -> None:
    canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    im2 = img.crop(img.getbbox())
    scale = min(size * fit / im2.width, size * fit / im2.height)
    nw, nh = max(1, round(im2.width * scale)), max(1, round(im2.height * scale))
    resized = im2.resize((nw, nh), Image.LANCZOS)
    canvas.alpha_composite(resized, ((size - nw) // 2, (size - nh) // 2))
    path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(path)


def save_webp(img: Image.Image, path: Path, quality: int = 95) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "WEBP", quality=quality)


def svg_wrap(img: Image.Image, path: Path) -> None:
    bio = io.BytesIO()
    img.save(bio, format="PNG", optimize=True)
    b64 = base64.b64encode(bio.getvalue()).decode("ascii")
    w, h = img.size
    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" role="img" aria-label="UMBA DIVE">'
        f"<title>UMBA DIVE</title>"
        f'<image width="{w}" height="{h}" href="data:image/png;base64,{b64}"/>'
        f"</svg>\n"
    )
    path.write_text(svg, encoding="utf-8")


def app_tile(logo: Image.Image, size: int = 1024) -> Image.Image:
    """The macOS app-icon artwork, before make_icon.swift's squircle mask.

    Apple's macOS icon grid is a 1024 square with the rounded tile inset; the
    tile carries one simple mark, no text. Deep UMBA navy keeps the light-blue
    disc and the pointer-orange lion crisp at every size, including 16 pt.
    """
    top = np.array([14.0, 39.0, 71.0, 255.0])  # #0E2747
    bottom = np.array([7.0, 26.0, 49.0, 255.0])  # #071A31
    grad = np.empty((size, size, 4), dtype=np.float64)
    for y in range(size):
        t = y / (size - 1)
        grad[y, :, :] = top * (1 - t) + bottom * t
    tile = Image.fromarray(np.round(grad).astype(np.uint8), "RGBA")
    lg = fit_resize(logo, round(size * 0.86))
    tile.alpha_composite(lg, ((size - lg.width) // 2, (size - lg.height) // 2))
    return tile


def make_favicon_sheet(tile: Image.Image, path: Path) -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        imgs = []
        for s in (16, 32, 48, 64, 128, 256):
            p = tmp / f"{s}.png"
            tile.resize((s, s), Image.LANCZOS).save(p)
            imgs.append(Image.open(p))
        imgs[0].save(path, format="ICO", sizes=[(s, s) for s in (16, 32, 48, 64, 128, 256)])


def make_og(logo: Image.Image, path: Path) -> None:
    og = Image.new("RGBA", (1200, 630), (7, 26, 49, 255))  # navy #071A31
    d = ImageDraw.Draw(og)
    glow = Image.new("RGBA", (1200, 630), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((340, 40, 860, 560), fill=(20, 36, 58, 140))
    og.alpha_composite(glow.filter(ImageFilter.GaussianBlur(90)))
    lg = fit_resize(logo, 430)
    og.alpha_composite(lg, ((1200 - lg.width) // 2, 70))
    try:
        f1 = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial Bold.ttf", 82)
        f2 = ImageFont.truetype("/System/Library/Fonts/Supplemental/Arial.ttf", 30)
    except OSError:
        f1 = f2 = ImageFont.load_default()

    def center(text: str, font: ImageFont.ImageFont, y: int, fill: tuple[int, int, int, int]) -> None:
        bb = d.textbbox((0, 0), text, font=font)
        d.text(((1200 - (bb[2] - bb[0])) // 2, y), text, font=font, fill=fill)

    center("UMBA DIVE", f1, 400, (252, 251, 248, 255))
    center("Voice-and-screen agent for macOS", f2, 500, (141, 179, 236, 255))
    path.parent.mkdir(parents=True, exist_ok=True)
    og.convert("RGB").save(path, optimize=True)


def main() -> None:
    source = Image.open(SRC).convert("RGBA")
    recol = recolor_logo(source)
    mark = recol  # the uploaded mark is already the standalone two-colour logo

    for size in (16, 32, 48, 64, 128, 256, 512, 1024):
        save_square_fit(recol, size, ASSETS / f"umba-logo-{size}.png", 0.94)
        save_square_fit(mark, size, ASSETS / f"umba-mark-{size}.png", 0.94)

    full = fit_resize(recol, 1024)
    full.save(ASSETS / "umba-logo-full.png", optimize=True)
    for name in ("umba-logo-light.png", "umba-logo-dark.png"):
        save_square_fit(recol, 1024, ASSETS / name, 0.94)
    tile = app_tile(recol, 1024)
    tile.save(ASSETS / "umba-app-icon-1024.png", optimize=True)
    full.save(ASSETS / "umba-logo.webp", "WEBP", quality=95)
    save_square_fit(mark, 512, ASSETS / "umba-mark-512.png", 0.94)
    Image.open(ASSETS / "umba-mark-512.png").save(ASSETS / "umba-mark.webp", "WEBP", quality=95)

    svg_wrap(recol.crop(recol.getbbox()), ASSETS / "umba-logo.svg")
    svg_wrap(mark, ASSETS / "umba-mark.svg")
    svg_wrap(tile, DOCS / "favicon.svg")

    # Site assets
    docs_assets = DOCS / "assets"
    docs_assets.mkdir(parents=True, exist_ok=True)
    for name in (
        "umba-logo-light.png",
        "umba-logo-dark.png",
        "umba-logo-full.png",
        "umba-logo.svg",
        "umba-mark.svg",
        "umba-mark-512.png",
        "umba-mark.webp",
    ):
        (docs_assets / name).write_bytes((ASSETS / name).read_bytes())
    # Light/dark mark variants (same official logo; transparent background works on both).
    for name in ("umba-mark-light.png", "umba-mark-dark.png"):
        (docs_assets / name).write_bytes((ASSETS / "umba-mark-512.png").read_bytes())
    tile.resize((180, 180), Image.LANCZOS).save(DOCS / "apple-touch-icon.png", optimize=True)
    tile.resize((16, 16), Image.LANCZOS).save(DOCS / "favicon-16x16.png", optimize=True)
    tile.resize((32, 32), Image.LANCZOS).save(DOCS / "favicon-32x32.png", optimize=True)
    make_favicon_sheet(tile, DOCS / "favicon.ico")
    make_favicon_sheet(tile, ASSETS / "umba-logo.ico")
    make_og(recol, DOCS / "og.png")

    print("brand assets regenerated (minimalist lion; pointer orange #FF6233)")


if __name__ == "__main__":
    main()
