"""The drawing surface every pet draws on.

Pets draw once, in *design space*: a 456x456 face with the pet centred on ANCHOR. The renderer
replays that drawing at any resolution (pixel grid or supersampled vector), scale, and layer:

- ``Body(lum)`` colours form the **body** layer: grey luminance that the watch multiplies by the
  day's tint colour.
- Plain RGB colours form the **detail** layer: fixed colours (eyes, blush, confetti) drawn on top.

Each layer pass keeps occlusion right: the body pass skips details; the detail pass erases where
body is painted over a detail.
"""

import math
from dataclasses import dataclass
from typing import Literal

from PIL import Image, ImageDraw

DESIGN = 456
ANCHOR = (228.0, 250.0)
TAU = 2 * math.pi

Kind = Literal["idle", "celebrate", "exercise", "asleep", "react", "ambient"]
Layer = Literal["body", "detail", "all"]
RGB = tuple[int, int, int]


@dataclass(frozen=True)
class Body:
    """A tintable colour: luminance 0..1 that the watch multiplies by the day's tint."""

    lum: float


Color = RGB | Body


@dataclass(frozen=True)
class State:
    """What a pet must depict in one frame.

    kind    which clip is playing
    energy  0..1 mood (idle level / 4); other kinds set a sensible value
    tier    celebration tier 1..4 (0 otherwise)
    t       phase 0..1 through the clip (loops wrap; one-shots run once)
    """

    kind: Kind
    energy: float = 0.5
    tier: int = 0
    t: float = 0.0

    @property
    def eyes(self) -> str:
        if self.kind in ("asleep", "ambient"):
            return "closed"
        if self.kind in ("celebrate", "react"):
            return "joy"
        if self.kind == "exercise":
            return "focus"
        return ("droopy", "half", "open", "open", "open")[min(4, round(self.energy * 4))]


def lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def mix(c1: RGB, c2: RGB, t: float) -> RGB:
    return tuple(round(lerp(a, b, t)) for a, b in zip(c1, c2, strict=True))  # type: ignore[return-value]


def hx(h: str) -> RGB:
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))  # type: ignore[return-value]


ERASE = (0, 0, 0, 0)


class Canvas:
    """Replays design-space drawing calls onto one layer at one resolution.

    res     canvas pixels spanning the full face (114 = 4-px pixel art; 1824 = 4x supersampled)
    scale   pet size multiplier around ANCHOR
    origin  face position where ANCHOR lands
    """

    def __init__(self, res: int, layer: Layer, *, pixel: bool, scale: float = 1.0, origin=ANCHOR):
        self.res, self.layer, self.pixel, self.scale, self.origin = res, layer, pixel, scale, origin
        self.k = res / DESIGN
        self.im = Image.new("RGBA", (res, res), ERASE)
        self.d = ImageDraw.Draw(self.im)

    # --- geometry -------------------------------------------------------
    def _xy(self, x: float, y: float) -> tuple[float, float]:
        return (
            (self.origin[0] + (x - ANCHOR[0]) * self.scale) * self.k,
            (self.origin[1] + (y - ANCHOR[1]) * self.scale) * self.k,
        )

    def _len(self, v: float) -> float:
        return v * self.scale * self.k

    @property
    def px(self) -> float:
        """One canvas pixel, in design units."""
        return 1 / (self.scale * self.k)

    @property
    def stroke(self) -> float:
        """Outline / line thickness in design units (exactly one pixel on pixel art)."""
        return self.px if self.pixel else max(self.px, 3.0)

    @property
    def outline(self) -> bool:
        """Pixel art gets ink outlines; vector stays soft."""
        return self.pixel

    # --- paint ----------------------------------------------------------
    def _paint(self, c: Color):
        body = isinstance(c, Body)
        if body:
            v = max(0, min(255, round(c.lum * 255)))
            grey = (v, v, v, 255)
        if self.layer == "body":
            return grey if body else None
        if self.layer == "detail":
            return ERASE if body else (*c, 255)
        return grey if body else (*c, 255)

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, c: Color) -> None:
        if (fill := self._paint(c)) is None:
            return
        x, y = self._xy(cx, cy)
        rx, ry = self._len(rx), self._len(ry)
        self.d.ellipse([x - rx, y - ry, x + rx, y + ry], fill=fill)

    def poly(self, pts, c: Color) -> None:
        if (fill := self._paint(c)) is not None:
            self.d.polygon([self._xy(x, y) for x, y in pts], fill=fill)

    def line(self, pts, width: float, c: Color) -> None:
        if (fill := self._paint(c)) is None:
            return
        w = max(1, round(self._len(width)))
        self.d.line([self._xy(x, y) for x, y in pts], fill=fill, width=w, joint="curve")
        if w > 2:
            for x, y in (pts[0], pts[-1]):
                self.ellipse(x, y, width / 2, width / 2, c)
