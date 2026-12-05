"""Generate lightweight animated GIFs for README.md from the live watch-face renderer.

    uv run python tools/readme_gifs.py [--pet NAME ...]

Outputs are committed under docs/media/; rerun after changing pets, palettes or rim art.
"""

import argparse
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from watchpet import preview, rim  # noqa: E402
from watchpet.config import load  # noqa: E402
from watchpet.pets import discover, rotation_order  # noqa: E402
from watchpet.render import FPS, Placement, Rendered, catalogue, pool, render_pet  # noqa: E402
from watchpet.tones import Colorway, Tones  # noqa: E402

OUT = ROOT / "docs" / "media"

# Curated colorway index per pet (from each pet's own PALETTE) so adjacent faces in the
# 2x7 README gallery vary hue cleanly. Newly added pets default to index 0.
SHOWCASE_PALETTE: dict[str, int] = {
    "mochi": 0,  # coral pink + buttercup gold
    "apex": 0,  # Ferrari red + gold
    "moka": 0,  # brushed aluminium + amber
    "orbit": 1,  # ice cyan
    "swish": 0,  # classic basketball orange + gold
    "bonsai": 0,  # emerald canopy
    "spin": 4,  # violet synthwave + cyan
    "lean": 1,  # racing blue + sky
    "drip": 3,  # electric cyan + acid lime
    "origami": 3,  # sakura pink
    "redline": 1,  # racing yellow + redline
    "beacon": 1,  # classic white + red lighthouse
    "ember": 0,  # campfire orange + gold
    "tempo": 2,  # emerald + brass
}

CLIPS = ("asleep", "idle0", "idle3", "exercise", "cheer4")
FACE_PX = 192
BEZEL = 3
CANVAS_W = 200
CANVAS_H = 232
TRANS_IDX = 255


def _font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(rim.FONTS / "fredoka.ttf"), size)


def _card_frame(face_rgb: Image.Image, label: str, tint: Colorway, style: str) -> Image.Image:
    """Place a watch face inside a crisp circular bezel with a dark-and-light-safe name pill."""
    resamp = Image.Resampling.NEAREST if style == "pixel" else Image.Resampling.LANCZOS
    dial = face_rgb.resize((FACE_PX, FACE_PX), resamp).convert("RGBA")

    canvas = Image.new("RGBA", (CANVAS_W, CANVAS_H), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)

    cx, cy = CANVAS_W // 2, FACE_PX // 2 + BEZEL + 1
    r_out = FACE_PX // 2 + BEZEL
    r_in = FACE_PX // 2

    # Crisp dark bezel ring so the AMOLED circle reads cleanly on both light and dark pages.
    d.ellipse((cx - r_out, cy - r_out, cx + r_out, cy + r_out), fill=(26, 26, 34, 255), outline=(52, 52, 66, 255))

    # Circular mask for the dial (4x supersampled for clean anti-aliased edge inside the bezel).
    ss = 4
    mask_hi = Image.new("L", (FACE_PX * ss, FACE_PX * ss), 0)
    ImageDraw.Draw(mask_hi).ellipse((0, 0, FACE_PX * ss - 1, FACE_PX * ss - 1), fill=255)
    mask = mask_hi.resize((FACE_PX, FACE_PX), Image.Resampling.LANCZOS)
    canvas.paste(dial, (cx - r_in, cy - r_in), mask)

    # Subtle name pill underneath, legible on both GitHub Light and Dark themes.
    tones = Tones.of(tint)
    font = _font(14)
    bx = font.getbbox(label)
    tw, th = bx[2] - bx[0], bx[3] - bx[1]
    dot_d, gap, pad_x, pill_h = 7, 6, 11, 22
    pill_w = pad_x * 2 + dot_d + gap + tw
    py0 = cy + r_out + 7
    px0 = cx - pill_w // 2
    d.rounded_rectangle(
        (px0, py0, px0 + pill_w, py0 + pill_h),
        radius=pill_h // 2,
        fill=(20, 20, 26, 255),
        outline=(48, 48, 60, 255),
    )
    dot_x = px0 + pad_x
    dot_y = py0 + (pill_h - dot_d) // 2
    d.ellipse((dot_x, dot_y, dot_x + dot_d, dot_y + dot_d), fill=(*tones.fill, 255))
    tx = dot_x + dot_d + gap - bx[0]
    ty = py0 + (pill_h - th) // 2 - bx[1]
    d.text((tx, ty), label, font=font, fill=(*tones.ink, 255))

    return canvas


def _quantize_shared(frames: list[Image.Image]) -> list[Image.Image]:
    """Quantize RGBA frames to one shared 255-color palette with index 255 reserved for transparency."""
    w, h = frames[0].size
    sample_idx = range(0, len(frames), max(1, len(frames) // 12))
    samples = [frames[i] for i in sample_idx]
    strip = Image.new("RGB", (w * len(samples), h), (0, 0, 0))
    for i, fr in enumerate(samples):
        strip.paste(fr.convert("RGB"), (i * w, 0))

    pal_img = strip.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE)
    palette = [*pal_img.getpalette()[: 255 * 3], 0, 0, 0]

    out = []
    for fr in frames:
        alpha = fr.getchannel("A")
        p = fr.convert("RGB").quantize(palette=pal_img, dither=Image.Dither.NONE)
        p.putpalette(palette)
        # Map transparent pixels (alpha < 128) to TRANS_IDX.
        mask = alpha.point(lambda a: 255 if a < 128 else 0)
        p.paste(TRANS_IDX, mask=mask)
        out.append(p)
    return out


def _save_gif(frames: list[Image.Image], path: Path) -> Path:
    indexed = _quantize_shared(frames)
    indexed[0].save(
        path,
        save_all=True,
        append_images=indexed[1:],
        duration=1000 // FPS,
        loop=0,
        transparency=TRANS_IDX,
        disposal=1,
        optimize=True,
    )
    return path


def _render_gif(clips: list[Rendered], label: str, style: str, tint: Colorway, path: Path) -> Path:
    by_name = {r.clip.name: r for r in clips}
    frames = [
        _card_frame(preview.face_image(by_name[name], k, style, tint), label, tint, style)
        for name in CLIPS
        for k in range(len(by_name[name]))
    ]
    return _save_gif(frames, path)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--pet", action="append", default=[], help="regenerate only this pet (repeatable)")
    args = ap.parse_args(argv)

    cfg = load()
    pets = discover()
    names = rotation_order(pets)
    if args.pet:
        unknown = set(args.pet) - set(pets)
        if unknown:
            raise SystemExit(f"unknown pet(s): {', '.join(sorted(unknown))}")
        names = [n for n in names if n in args.pet]

    place = Placement(cfg.pet_scale, cfg.pet_y)
    needed = [c for c in catalogue(len(cfg.milestones)) if c.name in CLIPS]

    OUT.mkdir(parents=True, exist_ok=True)
    total_kb = 0
    with pool() as p:
        for name in names:
            palette = pets[name].PALETTE
            tint = palette[SHOWCASE_PALETTE.get(name, 0) % len(palette)]
            clips = render_pet(name, "vector", needed, place, p)
            path = _render_gif(clips, name.capitalize(), "vector", tint, OUT / f"{name}.gif")
            kb = path.stat().st_size // 1024
            total_kb += kb
            print(f"{path.relative_to(ROOT)}  {kb} KB")

        if not args.pet:
            # Also generate a compact pixel-style companion for the Vector vs Pixel callout.
            tint = pets["mochi"].PALETTE[0]
            px_clips = render_pet("mochi", "pixel", needed, place, p)
            px_path = _render_gif(px_clips, "Mochi · pixel", "pixel", tint, OUT / "mochi_pixel.gif")
            kb = px_path.stat().st_size // 1024
            total_kb += kb
            print(f"{px_path.relative_to(ROOT)}  {kb} KB")

    print(f"total: {total_kb} KB")


if __name__ == "__main__":
    main()
