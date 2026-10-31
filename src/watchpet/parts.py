"""Reusable features any pet can compose: faces, particles, props."""

import math
import random

from .canvas import TAU, Canvas, Color, State, hx, lerp

INK = hx("#26232e")
WHITE = (255, 255, 255)
BLUSH = hx("#ff8fab")
GOLD = hx("#ffd166")
CONFETTI = [hx("#ffd166"), hx("#ff8fab"), hx("#8ecae6"), hx("#b8f2e6"), hx("#cdb4db")]


def eyes(c: Canvas, s: State, cx: float, cy: float, sep: float, size: float, lid: Color) -> None:
    """Two eyes. ``lid`` must match the skin underneath (usually a Body colour) so lids tint with it."""
    kind = s.eyes
    for side, x in ((-1, cx - sep), (1, cx + sep)):
        if kind == "closed":
            arc = [
                (x + size * math.cos(a / 8 * math.pi), cy + size * 0.55 * math.sin(a / 8 * math.pi)) for a in range(9)
            ]
            c.line(arc, c.stroke, INK)
        elif kind == "joy":
            c.line([(x - size, cy + size * 0.45), (x, cy - size * 0.55), (x + size, cy + size * 0.45)], c.stroke, INK)
        else:
            c.ellipse(x, cy, size * 0.75, size, INK)
            c.ellipse(x - size * 0.25, cy - size * 0.4, size * 0.3, size * 0.3, WHITE)
            cover = {"droopy": -0.15, "half": 0.3}.get(kind)  # lid edge, in eye radii above centre
            if cover is not None:
                top, edge = cy - size * 1.3, cy - size * cover
                c.poly([(x - size, top), (x + size, top), (x + size, edge), (x - size, edge)], lid)
                c.line([(x - size * 0.8, edge), (x + size * 0.8, edge)], c.stroke * 0.8, INK)
            if kind == "focus":  # determined brows, dipping toward the middle
                c.line([(x + side * size, cy - size * 1.75), (x - side * size, cy - size * 1.35)], c.stroke, INK)


def mouth(c: Canvas, s: State, cx: float, cy: float, w: float) -> None:
    if s.kind in ("celebrate", "react"):
        c.poly([(cx - w + w * 2 * i / 10, cy + w * 0.9 * math.sin(math.pi * i / 10)) for i in range(11)], INK)
    elif s.kind in ("asleep", "ambient") or s.energy < 0.2:
        c.line([(cx - w * 0.4, cy + 2), (cx + w * 0.4, cy + 2)], c.stroke * 0.8, INK)
    else:
        curve = 0.1 if s.kind == "exercise" else lerp(0.15, 0.6, s.energy)
        pts = [(cx - w * 0.7 + w * 1.4 * i / 8, cy + w * curve * math.sin(math.pi * i / 8)) for i in range(9)]
        c.line(pts, c.stroke * 0.8, INK)


def blush(c: Canvas, s: State, xs, y: float, rx: float = 10, ry: float = 5) -> None:
    if s.energy > 0.4 or s.kind in ("celebrate", "react"):
        for x in xs:
            c.ellipse(x, y, rx, ry, BLUSH)


def zzz(c: Canvas, s: State, x: float, y: float) -> None:
    for i in range(3):
        rise = (s.t + i / 3) % 1
        size = 7 + i * 3
        zx, zy = x + i * 14 + rise * 8, y - i * 20 - rise * 16
        c.line([(zx, zy), (zx + size, zy), (zx, zy + size), (zx + size, zy + size)], max(c.px, 3), hx("#9fb4d8"))


def sparkle(c: Canvas, x: float, y: float, r: float, col: Color) -> None:
    q = r * 0.25
    c.poly(
        [
            (x, y - r),
            (x + q, y - q),
            (x + r, y),
            (x + q, y + q),
            (x, y + r),
            (x - q, y + q),
            (x - r, y),
            (x - q, y - q),
        ],
        col,
    )


def glints(c: Canvas, s: State, cx: float, cy: float, rx: float, ry: float) -> None:
    for i, (dx, dy) in enumerate([(1.15, -0.9), (-1.2, -0.5), (0.9, 0.2)]):
        tw = 0.5 + 0.5 * math.sin(TAU * (s.t + i / 3))
        sparkle(c, cx + rx * dx, cy + ry * dy, 3 + 6 * tw, WHITE)


def confetti(c: Canvas, s: State, cx: float, cy: float, n: int, spread: float = 1.0) -> None:
    rng = random.Random(7)
    for _ in range(n):
        a = rng.uniform(0, TAU) + s.t * TAU * 0.15
        r = rng.uniform(100, 160) * spread
        x = cx + r * math.cos(a)
        y = cy + r * 0.8 * math.sin(a) + ((s.t + rng.random()) % 1) * 30
        size, col = rng.uniform(4, 7), rng.choice(CONFETTI)
        if rng.random() < 0.4:
            sparkle(c, x, y, size * 1.6, col)
        else:
            c.ellipse(x, y, size * 0.7, size * 0.7, col)


def aura(c: Canvas, s: State, cx: float, cy: float, r: float) -> None:
    """Pulsing golden rays for top-tier celebrations."""
    for i in range(12):
        a = i / 12 * TAU + s.t * TAU / 12
        r0, r1 = r * 1.05, r * (1.3 + 0.12 * math.sin(TAU * (s.t * 2 + i / 4)))
        w = 0.06
        c.poly(
            [
                (cx + r0 * math.cos(a - w), cy + r0 * math.sin(a - w)),
                (cx + r1 * math.cos(a), cy + r1 * math.sin(a)),
                (cx + r0 * math.cos(a + w), cy + r0 * math.sin(a + w)),
            ],
            GOLD,
        )


def crown(c: Canvas, x: float, y: float, w: float) -> None:
    """A small crown sitting with its base centred at (x, y)."""
    h = w * 0.6
    pts = [(x - w / 2, y), (x - w / 2, y - h), (x - w / 4, y - h * 0.55), (x, y - h * 1.1), (x + w / 4, y - h * 0.55)]
    pts += [(x + w / 2, y - h), (x + w / 2, y)]
    if c.outline:
        c.poly([(px + (c.stroke if px > x else -c.stroke), py - c.stroke) for px, py in pts], INK)
    c.poly(pts, GOLD)
    c.ellipse(x, y - h * 1.1, w * 0.08, w * 0.08, hx("#ff6f91"))


def heart(c: Canvas, x: float, y: float, r: float, col: Color = BLUSH) -> None:
    c.ellipse(x - r * 0.5, y, r * 0.55, r * 0.55, col)
    c.ellipse(x + r * 0.5, y, r * 0.55, r * 0.55, col)
    c.poly([(x - r * 1.02, y + r * 0.15), (x + r * 1.02, y + r * 0.15), (x, y + r * 1.25)], col)
