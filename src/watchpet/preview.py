"""Previews for humans and agents: a contact sheet of every clip and a GIF per pet/style."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .canvas import DESIGN
from .pets import discover
from .render import FPS, Rendered

CELL = 228


def _face(r: Rendered, i: int, tint: str) -> Image.Image:
    im = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 255))
    im.alpha_composite(r.composite(i, tint))
    mask = Image.new("L", im.size, 0)
    ImageDraw.Draw(mask).ellipse([0, 0, DESIGN - 1, DESIGN - 1], fill=255)
    out = Image.new("RGBA", im.size, (24, 24, 30, 255))
    out.paste(im, mask=mask)
    return out


def write(renders, out: Path) -> list[Path]:
    out.mkdir(parents=True, exist_ok=True)
    pets = discover()
    rows = list(renders)
    names = [r.clip.name for r in renders[rows[0]][0]] + ["ambient"]
    font = ImageFont.load_default(18)
    sheet = Image.new("RGBA", (160 + len(names) * CELL, 30 + len(rows) * CELL), (24, 24, 30, 255))
    d = ImageDraw.Draw(sheet)
    for j, n in enumerate(names):
        d.text((160 + j * CELL + CELL / 2, 15), n, font=font, fill="white", anchor="mm")
    written = []
    for i, (pet, style) in enumerate(rows):
        clips, (amb, amb_box) = renders[pet, style]
        tint = pets[pet].PALETTE[i % len(pets[pet].PALETTE)]
        y = 30 + i * CELL
        d.text((10, y + CELL / 2), f"{pet}\n{style}\n{tint}", font=font, fill="white", anchor="lm")
        for j, r in enumerate(clips):
            sheet.alpha_composite(_face(r, len(r) // 3, tint).resize((CELL - 8, CELL - 8)), (160 + j * CELL, y))
        a = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 255))
        a.alpha_composite(amb, amb_box[:2])
        sheet.alpha_composite(a.resize((CELL - 8, CELL - 8)), (160 + len(clips) * CELL, y))
        frames = [_face(r, k, tint).convert("RGB") for r in clips for k in range(len(r))]
        gif = out / f"{pet}_{style}.gif"
        frames[0].save(gif, save_all=True, append_images=frames[1:], duration=1000 // FPS, loop=0)
        written.append(gif)
    sheet.save(out / "sheet.png")
    return [out / "sheet.png", *written]
