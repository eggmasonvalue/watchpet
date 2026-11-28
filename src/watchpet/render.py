"""Render pets into the clip assets the watch face plays.

Every (pet, style, clip) becomes two animated WebPs cropped to the clip's bounding box: a grey
``body`` layer (tinted on the watch) and a fixed-colour ``detail`` layer. ``ambient`` is one dim
static PNG.
"""

import io
from collections.abc import Iterable
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, replace
from types import ModuleType

from PIL import Image, ImageChops, ImageDraw, ImageOps

from .canvas import DESIGN, Canvas, Layer, State, hx
from .pets import discover

FPS = 10
STAGE_R = 192  # the pet's circle; the rim (rim.py) lives outside it
STYLES = {"vector": (DESIGN * 4, Image.Resampling.BOX), "pixel": (DESIGN // 4, Image.Resampling.NEAREST)}
AMBIENT = State("ambient", energy=0.1)


@dataclass(frozen=True)
class Clip:
    name: str
    state: State
    frames: int
    loop: bool = True

    def phases(self) -> list[float]:
        n = self.frames
        return [i / n for i in range(n)] if self.loop else [i / (n - 1) for i in range(n)]


def catalogue(tiers: int) -> list[Clip]:
    """Every clip a pet must provide. Pets depict a State; they never see clip names."""
    return [
        *(Clip(f"idle{i}", State("idle", energy=i / 4), 20) for i in range(5)),
        *(Clip(f"cheer{k}", State("celebrate", energy=1.0, tier=k), 20) for k in range(1, tiers + 1)),
        Clip("exercise", State("exercise", energy=0.85), 20),
        Clip("asleep", State("asleep", energy=0.1), 30),
        Clip("react", State("react", energy=0.8), 15, loop=False),
    ]


@dataclass(frozen=True)
class Placement:
    scale: float
    y: float

    @property
    def origin(self) -> tuple[float, float]:
        return (DESIGN / 2, self.y)


def frame(pet: ModuleType, style: str, state: State, layer: Layer, place: Placement) -> Image.Image:
    res, resample = STYLES[style]
    c = Canvas(res, layer, pixel=style == "pixel", scale=place.scale, origin=place.origin)
    pet.draw(c, state)
    return c.im.resize((DESIGN, DESIGN), resample)


Box = tuple[int, int, int, int]  # (x, y, w, h) in face pixels


@dataclass
class Strip:
    """One layer of a clip: frames cropped to their joint bounding ``box``."""

    frames: list[Image.Image]
    box: Box

    @classmethod
    def of(cls, full: list[Image.Image]) -> "Strip":
        x0, y0, x1, y1 = union(im.getbbox() for im in full)
        return cls([im.crop((x0, y0, x1, y1)) for im in full], (x0, y0, x1 - x0, y1 - y0))

    def webp(self) -> bytes:
        out = io.BytesIO()
        f = self.frames
        f[0].save(out, "WEBP", save_all=True, append_images=f[1:], duration=1000 // FPS, loop=0, lossless=True)
        return out.getvalue()

    def edges(self) -> tuple[int, int, int, int]:
        x, y, w, h = self.box
        return (x, y, x + w, y + h)


@dataclass
class Rendered:
    clip: Clip
    body: Strip
    detail: Strip

    def __len__(self) -> int:
        return len(self.body.frames)

    def composite(self, i: int, tint: str) -> Image.Image:
        """Frame ``i`` as the watch shows it, on a transparent full face."""
        layers = []
        for strip in (self.body, self.detail):
            im = Image.new("RGBA", (DESIGN, DESIGN), (0, 0, 0, 0))
            im.paste(strip.frames[i], strip.box[:2])
            layers.append(im)
        return tinted(*layers, tint)

    def flattened(self, tint: str) -> Strip:
        """Both layers merged and pre-tinted: one image per frame (used where layers can't sync)."""
        return Strip.of([self.composite(i, tint) for i in range(len(self))])


def union(boxes: Iterable[tuple[int, int, int, int] | None]) -> tuple[int, int, int, int]:
    """Union of PIL (l, t, r, b) boxes."""
    bs = [b for b in boxes if b]
    return (min(b[0] for b in bs), min(b[1] for b in bs), max(b[2] for b in bs), max(b[3] for b in bs))


def _cover(box: tuple[int, int, int, int]) -> Image.Image:
    """Mask of ``box`` within the pet's stage circle (so the rim around it stays visible)."""
    c, r = DESIGN / 2, STAGE_R
    stage = Image.new("L", (DESIGN, DESIGN), 0)
    ImageDraw.Draw(stage).ellipse([c - r, c - r, c + r, c + r], fill=255)
    rect = Image.new("L", (DESIGN, DESIGN), 0)
    rect.paste(255, box)
    return ImageChops.multiply(stage, rect)


def _render(pet_name: str, style: str, clip: Clip, place: Placement, backdrop=None) -> Rendered:
    pet = discover()[pet_name]
    body, detail = [], []
    for t in clip.phases():
        st = replace(clip.state, t=t)
        b = frame(pet, style, st, "body", place)
        if backdrop:  # opaque black behind the clip hides whatever plays underneath it
            under = Image.new("RGBA", b.size, (0, 0, 0, 0))
            under.paste((0, 0, 0, 255), mask=_cover(backdrop))
            b = Image.alpha_composite(under, b)
        body.append(b)
        detail.append(frame(pet, style, st, "detail", place))
    return Rendered(clip, Strip.of(body), Strip.of(detail))


def render_pet(pet_name: str, style: str, clips: list[Clip], place: Placement, pool=None) -> list[Rendered]:
    """Render all clips. The one-shot ``react`` gets a black backdrop over the calm clips' bodies so
    it hides whatever was playing; celebrations' particles are left uncovered to keep it small."""
    loops = [c for c in clips if c.loop]
    shots = [c for c in clips if not c.loop]
    run = pool.map if pool else map
    done = list(run(_render, *zip(*[(pet_name, style, c, place) for c in loops], strict=True))) if loops else []
    if shots:
        non_cheers = [r.body.edges() for r in done if r.clip.state.kind != "celebrate"]
        cover = union(non_cheers) if non_cheers else None
        done += list(run(_render, *zip(*[(pet_name, style, c, place, cover) for c in shots], strict=True)))
    return done


def ambient(pet_name: str, style: str, place: Placement) -> tuple[Image.Image, tuple[int, int, int, int]]:
    im = frame(discover()[pet_name], style, AMBIENT, "all", place)
    r, g, b, a = im.split()
    lum = ImageOps.grayscale(Image.merge("RGB", (r, g, b))).point(lambda v: min(255, int(v * 1.1)))
    im = Image.merge("RGBA", (lum, lum, lum, a))
    box = im.getbbox()
    return im.crop(box), (box[0], box[1], box[2] - box[0], box[3] - box[1])


def tinted(body: Image.Image, detail: Image.Image, tint: str) -> Image.Image:
    """What the watch shows: body multiplied by the tint, detail on top (for previews)."""
    solid = Image.new("RGBA", body.size, (*hx(tint), 255))
    out = ImageChops.multiply(body, solid)
    out.putalpha(body.getchannel("A"))
    return Image.alpha_composite(out, detail)


def pool() -> ProcessPoolExecutor:
    return ProcessPoolExecutor()
