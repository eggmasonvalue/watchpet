"""Today's colour, in tones.

Each day the pet takes one palette colour (``today``). Everything around it is drawn in tones of that
same hue, derived in OKLCH so lightness reads the same whatever the hue:

    skin   the pet's body (today's colour)  ink       clock
    fill   need bar and need number        text      utility values
    owe    the stretch you're behind by     tertiary  utility icons; goal reached, second lap, sparkles
    track  empty bar                        muted     goal not yet reached

``tertiary`` is Material 3's: the hue turned 60°. Each tone is computed once on the watch, by ``references``,
and read everywhere else as ``tone(pet, name)``.
"""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, fields

from .canvas import RGB, hx
from .wff import compute


def _lin(c: float) -> float:
    c /= 255
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _gamma(c: float) -> float:
    c = min(1.0, max(0.0, c))
    return 255 * (12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055)


def oklch(rgb: RGB) -> tuple[float, float, float]:
    r, g, b = (_lin(v) for v in rgb)
    l_ = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b) ** (1 / 3)
    m_ = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b) ** (1 / 3)
    s_ = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b) ** (1 / 3)
    lum = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b2 = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return lum, math.hypot(a, b2), math.degrees(math.atan2(b2, a)) % 360


def from_oklch(lum: float, chroma: float, hue: float) -> RGB:
    """sRGB for an OKLCH colour, reducing chroma until it is in gamut."""
    for k in range(41):
        c = chroma * (1 - k / 40)
        a, b = c * math.cos(math.radians(hue)), c * math.sin(math.radians(hue))
        l_ = (lum + 0.3963377774 * a + 0.2158037573 * b) ** 3
        m_ = (lum - 0.1055613458 * a - 0.0638541728 * b) ** 3
        s_ = (lum - 0.0894841775 * a - 1.2914855480 * b) ** 3
        rgb = (
            4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
            -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
            -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
        )
        if all(-1e-3 <= v <= 1 + 1e-3 for v in rgb):
            break
    return tuple(round(_gamma(v)) for v in rgb)  # type: ignore[return-value]


@dataclass(frozen=True)
class Tones:
    skin: RGB
    fill: RGB
    owe: RGB
    track: RGB
    ink: RGB
    text: RGB
    muted: RGB
    tertiary: RGB

    @classmethod
    def of(cls, tint: str) -> "Tones":
        lum, chroma, hue = oklch(hx(tint))
        chroma = max(chroma, 0.07)
        fill = from_oklch(max(lum, 0.8), chroma, hue)
        track = from_oklch(0.27, chroma * 0.5, hue)
        return cls(
            skin=hx(tint),
            fill=fill,
            owe=tuple(round((a + b) / 2) for a, b in zip(track, fill, strict=True)),  # type: ignore[arg-type]
            track=track,
            ink=from_oklch(0.97, 0.025, hue),
            text=from_oklch(0.92, chroma * 0.35, hue),
            muted=from_oklch(0.62, chroma * 0.4, hue),
            tertiary=from_oklch(0.86, max(chroma, 0.1), (hue + 60) % 360),
        )


TONES = [f.name for f in fields(Tones)]


def today(n: int) -> str:
    """Index of today's palette colour."""
    return f"([DAY_OF_YEAR] % {n})"


def pick(colors: list[RGB]) -> str:
    """Today's colour from a per-palette-entry list, built channel-wise so it's exact."""
    day = today(len(colors))
    chan = [" + ".join(f"({day} == {i}) * {c[ch]}" for i, c in enumerate(colors)) for ch in range(3)]
    return f"colorRgb({chan[0]}, {chan[1]}, {chan[2]})"


def references(pets: dict[str, list[str]]) -> list[ET.Element]:
    """Hidden nodes that compute every pet's tones for today, once."""
    return [
        compute(f"{pet}_{name}", pick([getattr(Tones.of(c), name) for c in palette]), source="tintColor")
        for pet, palette in pets.items()
        for name in TONES
    ]


def tone(pet: str, name: str) -> str:
    """Today's ``name`` tone for ``pet``, as a WFF colour expression."""
    return f"[REFERENCE.{pet}_{name}]"
