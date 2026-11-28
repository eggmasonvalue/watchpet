"""Build pipeline: render pets -> write Android resources -> validate -> package APK."""

import hashlib
import io
import pickle
import shutil
import time
from pathlib import Path

from PIL import Image

from . import android, canvas, face, parts, preview, render, rim
from .config import ROOT, Config, load
from .pets import discover, rotation_order
from .render import STYLES, Box, Clip, Placement, Rendered, Strip, ambient, catalogue, pool, render_pet
from .tones import Colorway, skin_hex
from .wff import to_xml

BUILD = ROOT / "build"
CACHE = BUILD / "cache"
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


def _cache_key(pet_file: str, style: str, place: Placement, tiers: int, palette: list[Colorway]) -> str:
    h = hashlib.sha256()
    for path in (pet_file, parts.__file__, canvas.__file__, render.__file__):
        h.update(Path(path).read_bytes())
    h.update(repr((style, place.scale, place.y, tiers, [skin_hex(c) for c in palette])).encode())
    return h.hexdigest()[:16]


def _pack_pet_style(
    args: tuple[str, str, str, Placement, int, list[Colorway]],
) -> tuple[str, str, dict[str, tuple[Clip, Box, Box]], list[Box], Box, dict[str, bytes], bytes]:
    """Render and lossless-WebP encode one (pet, style), reusing ``build/cache`` when inputs match."""
    name, pet_file, style, place, tiers, palette = args
    CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE / f"{name}_{style}_{_cache_key(pet_file, style, place, tiers, palette)}.pkl"
    if cache_file.exists():
        clips_meta, react_boxes, amb_box, raw_files, amb_png = pickle.loads(cache_file.read_bytes())
        return name, style, clips_meta, react_boxes, amb_box, raw_files, amb_png

    clips = render_pet(name, style, catalogue(tiers), place)
    amb_im, amb_box = ambient(name, style, place)
    prefix = f"{name}_{style}"
    by_name = {r.clip.name: r for r in clips}
    react = by_name.pop("react")
    reacts = [react.flattened(skin_hex(c)) for c in palette]

    raw_files: dict[str, bytes] = {}
    clips_meta: dict[str, tuple[Clip, Box, Box]] = {}
    for clip_name, r in by_name.items():
        raw_files[f"{prefix}_{clip_name}_body.webp"] = r.body.webp()
        raw_files[f"{prefix}_{clip_name}_detail.webp"] = r.detail.webp()
        clips_meta[clip_name] = (r.clip, r.body.box, r.detail.box)
    for i, strip in enumerate(reacts):
        raw_files[f"{prefix}_react_{i}.webp"] = strip.webp()
    react_boxes = [s.box for s in reacts]

    buf = io.BytesIO()
    amb_im.save(buf, "PNG", optimize=True)
    amb_png = buf.getvalue()

    payload = (clips_meta, react_boxes, amb_box, raw_files, amb_png)
    cache_file.write_bytes(pickle.dumps(payload))
    return name, style, *payload


def _stub_rendered(clip: Clip, body_box: Box, detail_box: Box) -> Rendered:
    return Rendered(clip, Strip([], body_box), Strip([], detail_box))


def _strings_xml(strings: dict[str, str]) -> str:
    from xml.sax.saxutils import escape

    body = "".join(f'  <string name="{k}">{escape(v)}</string>\n' for k, v in strings.items())
    return f'<?xml version="1.0" encoding="utf-8"?>\n<resources>\n{body}</resources>\n'


def _picker_preview(cfg: Config, pet: str, style: str, colorway: Colorway) -> Image.Image:
    """Wear OS face-picker thumbnail: ``idle3`` composited with the live rim and colorway."""
    place = Placement(cfg.pet_scale, cfg.pet_y)
    idle3 = [c for c in catalogue(len(cfg.milestones)) if c.name == "idle3"]
    (rendered,) = render_pet(pet, style, idle3, place)
    return preview.face_image(rendered, len(rendered) // 3, style, colorway)


def build(*, defaults: dict[str, str] | None = None) -> Path:
    cfg = load()
    pets = discover()
    place = Placement(cfg.pet_scale, cfg.pet_y)
    tiers = len(cfg.milestones)

    res = BUILD / "res"
    shutil.rmtree(res, ignore_errors=True)
    shutil.copytree(FACE / "res", res)
    for d in ("raw", "drawable", "values"):
        (res / d).mkdir(exist_ok=True)

    CACHE.mkdir(parents=True, exist_ok=True)
    tasks = []
    packed = []
    for name, mod in pets.items():
        palette = list(mod.PALETTE)
        for style in STYLES:
            cf = CACHE / f"{name}_{style}_{_cache_key(str(mod.__file__), style, place, tiers, palette)}.pkl"
            if cf.exists():
                packed.append((name, style, *pickle.loads(cf.read_bytes())))
            else:
                tasks.append((name, str(mod.__file__), style, place, tiers, palette))
    if tasks:
        with pool() as p:
            packed.extend(p.map(_pack_pet_style, tasks))

    by_pet: dict[str, dict[str, face.StyleBuild]] = {name: {} for name in pets}
    for name, style, clips_meta, react_boxes, amb_box, raw_files, amb_png in packed:
        for fname, data in raw_files.items():
            (res / "raw" / fname).write_bytes(data)
        (res / "drawable" / f"{name}_{style}_ambient.png").write_bytes(amb_png)
        stubs = {k: _stub_rendered(clip, b_box, d_box) for k, (clip, b_box, d_box) in clips_meta.items()}
        by_pet[name][style] = face.StyleBuild(stubs, amb_box, [Strip([], bx) for bx in react_boxes])

    builds = [face.PetBuild(name, list(mod.PALETTE), by_pet[name]) for name, mod in pets.items()]

    for name, im in rim.assets(cfg).items():
        im.save(res / "drawable" / f"{name}.png", optimize=True)
    eff_pet = (defaults or {}).get("pet", cfg.default_pet)
    eff_style = (defaults or {}).get("style", cfg.default_style)
    preview_pet = rotation_order(pets)[0] if eff_pet == face.DAILY else eff_pet
    first = next(b for b in builds if b.name == preview_pet)
    _picker_preview(cfg, first.name, eff_style, first.palette[0]).save(res / "drawable" / "preview.png")
    (res / "values" / "strings.xml").write_text(_strings_xml(face.strings(cfg, builds)), encoding="utf-8")
    xml = res / "raw" / "watchface.xml"
    xml.write_bytes(to_xml(face.watchface(cfg, builds, defaults=defaults)))

    android.validate(xml)
    return android.package(res, FACE / "AndroidManifest.xml", BUILD / "watchpet.apk", int(time.time()))
