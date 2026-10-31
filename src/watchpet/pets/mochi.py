"""Mochi: a squishy blob. Energy shows as posture (slumped -> round -> bouncy) and face."""

import math

from ..canvas import TAU, Body, Canvas, State, hx, lerp
from ..parts import INK, WHITE, aura, blush, confetti, crown, eyes, glints, heart, mouth, zzz

NAME = "mochi"
PALETTE = ["#97e2c4", "#9ad1f5", "#c3b1f0", "#ffc49b", "#ff9fb2", "#f6e27f", "#a8e6a1", "#8fd6e1", "#f2a7e0", "#b5c7ff"]

U, CX, BASE = 76.0, 228.0, 318.0  # body radius unit, centre x, ground line


def _pose(s: State) -> tuple[float, float, float]:
    """(width, height, hop) in body units."""
    t, e = s.t, s.energy
    breathe = math.sin(TAU * t)
    match s.kind:
        case "asleep" | "ambient":
            return 1.25 * (1 - 0.015 * breathe), 0.7 * (1 + 0.04 * breathe), 0.0
        case "exercise":
            hop = abs(math.sin(TAU * t * 2))
            land = max(0.0, 0.25 - hop) * 4  # 1 at touchdown
            return 1.0 + 0.1 * land, 0.98 - 0.12 * land, hop * 0.35
        case "celebrate":
            hop = abs(math.sin(TAU * t * 2))
            return 1.0, 1.02, hop * (0.25 + 0.08 * s.tier)
        case "react":  # boing: squash, stretch, settle
            wob = math.sin(math.pi * t * 3) * math.exp(-3 * t)
            return 1.0 + 0.25 * wob, 1.0 - 0.22 * wob, 0.35 * max(0.0, math.sin(math.pi * min(1, t * 2)))
        case _:
            hop = max(0.0, breathe) * max(0.0, e - 0.55) * 0.6
            return lerp(1.18, 0.96, e) * (1 - 0.02 * breathe), lerp(0.78, 1.0, e) * (1 + 0.035 * breathe), hop


def _headband(c: Canvas, cx: float, cy: float, rx: float, ry: float) -> None:
    y0 = cy - ry * 0.45
    band = [(cx + rx * (-0.86 + 1.72 * i / 10), y0 - ry * 0.07 * math.sin(math.pi * i / 10)) for i in range(11)]
    c.line(band, 9, hx("#e63946"))
    tx, ty = band[-1]
    c.line([(tx, ty), (tx + 16, ty - 8)], 5, hx("#e63946"))
    c.line([(tx, ty), (tx + 18, ty + 6)], 5, hx("#e63946"))


def _sweat(c: Canvas, x: float, y: float) -> None:
    col = hx("#a9def9")
    c.ellipse(x, y, 5, 5, col)
    c.poly([(x - 5, y - 1), (x + 5, y - 1), (x, y - 13)], col)


def draw(c: Canvas, s: State) -> None:
    w, h, hop = _pose(s)
    rx, ry = U * w, U * h
    cy = BASE - ry - hop * U
    e = s.energy
    lum = {"asleep": 0.6, "ambient": 0.6, "idle": lerp(0.62, 1.0, e)}.get(s.kind, 1.0)
    body, shade = Body(lum), Body(lum * 0.74)

    c.ellipse(CX, BASE + 4, rx * 0.85 * (1 - hop * 0.5), 8, hx("#1d1f26"))  # ground shadow
    if s.kind == "celebrate" and s.tier >= 3:
        aura(c, s, CX, cy, max(rx, ry))
    if c.outline:
        c.ellipse(CX, cy, rx + c.stroke, ry + c.stroke, INK)
    c.ellipse(CX, cy, rx, ry, shade)
    c.ellipse(CX - rx * 0.08, cy - ry * 0.1, rx * 0.93, ry * 0.9, body)
    c.ellipse(CX - rx * 0.48, cy - ry * 0.5, rx * 0.15, ry * 0.1, WHITE)

    ey = cy - ry * 0.02
    blush(c, s, (CX - rx * 0.55, CX + rx * 0.55), ey + 16)
    eyes(c, s, CX, ey, rx * 0.36, 9, body)
    mouth(c, s, CX, ey + 17, 9)

    match s.kind:
        case "asleep" | "ambient":
            zzz(c, s, CX + rx * 0.75, cy - ry - 4)
        case "exercise":
            _headband(c, CX, cy, rx, ry)
            _sweat(c, CX + rx * 0.95, cy - ry * 0.55 + 6 * math.sin(TAU * s.t))
        case "celebrate":
            confetti(c, s, CX, cy, 6 + 6 * s.tier, spread=0.9 + 0.08 * s.tier)
            if s.tier >= 4:
                crown(c, CX, cy - ry + 4, 40)
        case "react":
            for i, dx in enumerate((-0.9, 0.95)):
                rise = min(1.0, s.t * 1.5 + i * 0.15)
                heart(c, CX + rx * dx, cy - ry * 0.6 - rise * 50, 7 + 3 * rise)
        case "idle" if e > 0.7:
            glints(c, s, CX, cy, rx, ry)
