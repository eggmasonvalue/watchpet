"""Today's colour, in tones.

Each waking day (rolling over at ``cfg.wake``) the pet takes one palette colour, and in ``daily`` mode
the face also steps to the next pet in ``pets.ROTATION``. A coprime stride ensures every pet visits its
entire palette across rotation cycles while never repeating a colour on consecutive pinned days.

Everything around the pet is drawn in OKLCH tones of today's hue:

    skin   the pet's body (today's colour)  ink       clock
    fill   need bar and need number        text      utility values
    owe    the stretch you're behind by     tertiary  utility icons; goal reached, second lap, sparkles
    track  empty bar                        muted     goal not yet reached
"""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass, fields

from . import mood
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


def cycle_len(pets: dict[str, list[str]]) -> int:
    """Full period (in days) across pet rotation and all palettes."""
    return max(1, len(pets)) * math.lcm(*(len(pal) for pal in pets.values()))


def coprime_stride(n_pets: int, n_colors: int) -> int:
    """Extra palette step per full pet-ring lap so rotated pets visit all colours and pinned days never repeat."""
    if n_colors <= 1:
        return 0
    return next(c for c in range(n_colors + 5) if math.gcd(n_pets + c, n_colors) == 1 and (1 + c) % n_colors != 0)


def color_slot(day_slot: int, n_colors: int, n_pets: int) -> int:
    s = coprime_stride(n_pets, n_colors)
    return (day_slot + s * (day_slot // max(1, n_pets))) % n_colors


def today(n_colors: int, n_pets: int = 1) -> str:
    """WFF expression for today's palette index."""
    s = coprime_stride(n_pets, n_colors)
    if s == 0:
        return f"({mood.DAY} % {n_colors})"
    return f"(({mood.DAY} + {s} * floor({mood.DAY} / {max(1, n_pets)})) % {n_colors})"


def pick(colors: list[RGB], idx_expr: str | None = None) -> str:
    """Today's colour from an indexed colour list, built channel-wise so it's exact."""
    day = idx_expr or today(len(colors))
    chan = [" + ".join(f"({day} == {i}) * {c[ch]}" for i, c in enumerate(colors)) for ch in range(3)]
    return f"colorRgb({chan[0]}, {chan[1]}, {chan[2]})"


def references(pets: dict[str, list[str]], order: list[str] | None = None) -> list[ET.Element]:
    """Hidden nodes that compute every pet's (and daily mode's) tones for today, once."""
    n_pets = max(1, len(pets))
    out = [
        compute(
            f"{pet}_{name}",
            pick([getattr(Tones.of(c), name) for c in palette], today(len(palette), n_pets)),
            source="tintColor",
        )
        for pet, palette in pets.items()
        for name in TONES
    ]
    if order:
        cyc = cycle_len(pets)
        daily_tints = [
            Tones.of(pets[order[s % len(order)]][color_slot(s, len(pets[order[s % len(order)]]), len(order))])
            for s in range(cyc)
        ]
        out += [
            compute(f"daily_{name}", pick([getattr(t, name) for t in daily_tints], mood.DAY), source="tintColor")
            for name in TONES
        ]
    return out


def tone(pet: str, name: str) -> str:
    """Today's ``name`` tone for ``pet``, as a WFF colour expression."""
    return f"[REFERENCE.{pet}_{name}]"
