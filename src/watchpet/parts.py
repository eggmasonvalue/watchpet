"""Reusable features any pet can compose: faces, particles, props."""

import math
import random

from .canvas import TAU, Body, Canvas, Color, State, hx, lerp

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


def vigor(s: State, exercise: float = 0.9) -> float:
    """Normalized activity vigor across states."""
    return {"asleep": 0.0, "ambient": 0.0, "idle": s.energy, "exercise": exercise, "celebrate": 1.0, "react": 0.9}[
        s.kind
    ]


def body_lum(s: State) -> float:
    """Standard skin brightness curve across states."""
    if s.kind in ("asleep", "ambient"):
        return 0.58
    return lerp(0.62, 1.0, s.energy) if s.kind == "idle" else 1.0


SHADOW = hx("#181a22")


def shadow(c: Canvas, cx: float, y: float, rx: float, ry: float = 7.0, col: Color = SHADOW) -> None:
    c.ellipse(cx, y, rx, ry, col)


def shape(c: Canvas, pts: list[tuple[float, float]], col: Color, *, outline: bool = True) -> None:
    """Polygon with an automatic pixel-mode crisp INK outline."""
    if outline and c.outline:
        c.line([*pts, pts[0]], c.stroke * 2, INK)
    c.poly(pts, col)


def glow(c: Canvas, x: float, y: float, rx: float, ry: float, k: float) -> None:
    """Banded tintable glow halo that reads in both vector and pixel styles."""
    if k <= 0.02:
        return
    for i in range(4, 0, -1):
        g = (0.04 + 0.035 * (4 - i)) * k
        c.ellipse(x, y, rx * (1.0 + i * 0.16), ry * (1.0 + i * 0.16), Body(g))


def ring_poly(cx: float, cy: float, rx: float, ry: float, thick: float, steps: int = 28) -> list[tuple[float, float]]:
    """Closed annular polygon for expanding wave and smoke rings."""
    outer = [
        (cx + (rx + thick / 2) * math.cos(i / steps * TAU), cy + (ry + thick / 2) * math.sin(i / steps * TAU))
        for i in range(steps + 1)
    ]
    inner = [
        (
            cx + (rx - thick / 2) * math.cos((steps - i) / steps * TAU),
            cy + (ry - thick / 2) * math.sin((steps - i) / steps * TAU),
        )
        for i in range(steps + 1)
    ]
    return outer + inner


def note(c: Canvas, x: float, y: float, sc: float, col: Color) -> None:
    """Eighth-note musical particle."""
    if sc <= 0.15:
        return
    c.ellipse(x, y, 4.8 * sc, 3.6 * sc, col)
    c.line([(x + 3.6 * sc, y), (x + 3.6 * sc, y - 13 * sc)], max(c.px, 2.5 * sc), col)
    c.line([(x + 3.6 * sc, y - 13 * sc), (x + 9.5 * sc, y - 9 * sc)], max(c.px, 2.5 * sc), col)


def visor_eyes(c: Canvas, s: State, cx: float, cy: float, sep: float, sz: float, lid: Color) -> None:
    """Compact race-helmet visor eyes so helmets keep realistic proportions."""
    kind = s.eyes
    for side, x in ((-1, cx - sep), (1, cx + sep)):
        if kind == "closed":
            c.line([(x - sz, cy), (x + sz, cy)], max(c.px, 1.8), INK)
        elif kind == "joy":
            c.line([(x - sz, cy + sz * 0.4), (x, cy - sz * 0.5), (x + sz, cy + sz * 0.4)], max(c.px, 1.8), INK)
        else:
            c.ellipse(x, cy, sz * 0.78, sz, INK)
            c.ellipse(x - sz * 0.22, cy - sz * 0.35, max(0.9, sz * 0.28), max(0.9, sz * 0.28), WHITE)
            if kind in ("droopy", "half"):
                edge = cy - sz * (-0.15 if kind == "droopy" else 0.3)
                c.poly([(x - sz, cy - sz * 1.2), (x + sz, cy - sz * 1.2), (x + sz, edge), (x - sz, edge)], lid)
            elif kind == "focus":
                c.line([(x + side * sz, cy - sz * 1.45), (x - side * sz, cy - sz * 1.05)], max(c.px, 1.8), INK)


def chequered_flag(c: Canvas, x0: float, y0: float, side: int, t: float, sc: float = 1.0) -> None:
    """Waving black-and-white chequered flag on an angled staff."""
    px1, py1 = x0 + side * 14 * sc, y0 - 48 * sc
    c.line([(x0, y0), (px1, py1)], max(c.px, 3.0 * sc), hx("#d8dee9"))
    rows, cols = 3, 4
    fw, fh = 34 * sc, 24 * sc
    dark = hx("#1e2029")
    for r_i in range(rows):
        for c_i in range(cols):
            u0, u1 = c_i / cols, (c_i + 1) / cols
            v0, v1 = r_i / rows, (r_i + 1) / rows

            def fpt(u: float, v_f: float) -> tuple[float, float]:
                wave = 4.5 * sc * math.sin(TAU * (t * 2 - u * 0.8)) * u
                return (px1 + side * u * fw - side * v_f * 3 * sc, py1 + v_f * fh + wave + u * 3 * sc)

            c.poly([fpt(u0, v0), fpt(u1, v0), fpt(u1, v1), fpt(u0, v1)], WHITE if (r_i + c_i) % 2 == 0 else dark)


def firework(c: Canvas, cx: float, cy: float, ph: float, max_r: float, col1: Color, col2: Color) -> None:
    """Periodic smooth-envelope sky firework burst."""
    env = math.sin(math.pi * ph)
    if env <= 0.12:
        return
    for i in range(8):
        a = i / 8 * TAU + ph * 0.3
        r0, r1 = max_r * 0.25 * ph, max_r * (0.35 + 0.65 * ph)
        pts = [(cx + r0 * math.cos(a), cy + r0 * math.sin(a)), (cx + r1 * math.cos(a), cy + r1 * math.sin(a))]
        c.line(pts, max(c.px, 3.2 * env), col1 if i % 2 == 0 else col2)
