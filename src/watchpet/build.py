"""Build pipeline: config + pets -> rendered clips -> WFF resources -> signed APK."""

import shutil
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from . import android, face, rim
from .config import ROOT, Config, load
from .pets import discover, rotation_order
from .render import STYLES, Placement, Rendered, ambient, catalogue, pool, render_pet
from .tones import Colorway, skin_hex
from .wff import C, W, to_xml

BUILD = ROOT / "build"
FACE = ROOT / "face"
PACKAGE = "io.github.eggmasonvalue.watchpet"


def render_all(
    cfg: Config, only: set[str] | None = None
) -> dict[tuple[str, str], tuple[list[Rendered], tuple[Image.Image, tuple]]]:
    """(pet, style) -> (clips, (ambient image, ambient box)). Rendered in parallel."""
    place = Placement(cfg.pet_scale, cfg.pet_y)
    clips = catalogue(len(cfg.milestones))
    names = [pet for pet in discover() if not only or pet in only]
    if only and (unknown := only - set(discover())):
        raise SystemExit(f"unknown pet(s): {', '.join(sorted(unknown))}")
    out = {}
    with pool() as p:
        for pet in names:
            for style in STYLES:
                out[pet, style] = (render_pet(pet, style, clips, place, p), ambient(pet, style, place))
    return out


def _strings_xml(strings: dict[str, str]) -> str:
    from xml.sax.saxutils import escape

    body = "".join(f'  <string name="{k}">{escape(v)}</string>\n' for k, v in strings.items())
    return f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n{body}</resources>\n'


def _preview(renders, pet: str, style: str, palette: list[Colorway]) -> Image.Image:
    """Editor preview: the default pet on black with the clock."""
    clips, _ = renders[pet, style]
    r = next(c for c in clips if c.clip.name == "idle2")
    im = Image.new("RGBA", (W, W), (0, 0, 0, 255))
    im.alpha_composite(r.composite(0, skin_hex(palette[0])))
    clock = ImageFont.truetype(str(rim.FONTS / "fredoka.ttf"), rim.CLOCK)
    ImageDraw.Draw(im).text((C, 395), "10:08", font=clock, fill="white", anchor="mm")
    return im.convert("RGB")


def build(*, defaults: dict[str, str] | None = None) -> Path:
    cfg = load()
    pets = discover()
    renders = render_all(cfg)
    res = BUILD / "res"
    shutil.rmtree(res, ignore_errors=True)
    shutil.copytree(FACE / "res", res)
    for d in ("raw", "drawable", "values"):
        (res / d).mkdir(exist_ok=True)

    builds = []
    for name, mod in pets.items():
        styles = {}
        for style in STYLES:
            clips, (amb, amb_box) = renders[name, style]
            prefix = f"{name}_{style}"
            by_name = {r.clip.name: r for r in clips}
            react = by_name.pop("react")
            reacts = [react.flattened(skin_hex(t)) for t in mod.PALETTE]
            for r in by_name.values():
                for layer in ("body", "detail"):
                    (res / "raw" / f"{prefix}_{r.clip.name}_{layer}.webp").write_bytes(getattr(r, layer).webp())
            for i, strip in enumerate(reacts):
                (res / "raw" / f"{prefix}_react_{i}.webp").write_bytes(strip.webp())
            amb.save(res / "drawable" / f"{prefix}_ambient.png", optimize=True)
            styles[style] = face.StyleBuild(by_name, amb_box, reacts)
        builds.append(face.PetBuild(name, mod.PALETTE, styles))

    for name, im in rim.assets(cfg).items():
        im.save(res / "drawable" / f"{name}.png", optimize=True)
    preview_pet = rotation_order(pets)[0] if cfg.default_pet == face.DAILY else cfg.default_pet
    first = next(b for b in builds if b.name == preview_pet)
    _preview(renders, first.name, cfg.default_style, first.palette).save(res / "drawable" / "preview.png")
    (res / "values" / "strings.xml").write_text(_strings_xml(face.strings(cfg, builds)), encoding="utf-8")
    xml = res / "raw" / "watchface.xml"
    xml.write_bytes(to_xml(face.watchface(cfg, builds, defaults=defaults)))
    android.validate(xml)
    return android.package(res, FACE / "AndroidManifest.xml", BUILD / "watchpet.apk", int(time.time()))
