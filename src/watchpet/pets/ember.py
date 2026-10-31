"""Ember: a campfire spirit. Energy shows as flame size, brightness, flicker and sparks."""

import math
import random

from ..canvas import TAU, Body, Canvas, State, hx, lerp, mix
from ..parts import INK, aura, confetti, crown, eyes, mouth, zzz

NAME = "ember"
PALETTE = ["#ff7a3d", "#ff5e5b", "#ffb238", "#4cc9f0", "#7bd389", "#b388ff", "#ff6fb5", "#3ddbd9", "#c6f432", "#9fa8ff"]

CX, BASE = 228.0, 322.0
LOG = hx("#5a3b2e")
CORE_LOW, CORE_HIGH = hx("#ffd9b0"), hx("#fff7e0")


def _flame(c: Canvas, cx: float, base: float, wd: float, h: float, lean: float, col) -> None:
    pts = []
    for i in range(41):
        u = i / 40 * TAU
        x, y = math.sin(u) * math.sin(u / 2) ** 1.6, math.cos(u)
        up = (y + 1) / 2
        pts.append((cx + x * wd + lean * up * up, base - up * h))  # base = bottom, base - h = tip
    c.poly(pts, col)


def _size(s: State) -> float:
    match s.kind:
        case "asleep" | "ambient":
            return 0.38
        case "exercise":
            return 1.12
        case "celebrate":
            return 1.04 + 0.03 * s.tier
        case "react":
            return 0.9 + 0.35 * math.sin(math.pi * s.t) * (1 - s.t * 0.5)
        case _:
            return lerp(0.42, 1.05, s.energy)


def draw(c: Canvas, s: State) -> None:
    e, t = s.energy, s.t
    size = _size(s)
    speed = {"exercise": 4, "asleep": 1, "ambient": 1}.get(s.kind, 2)
    fl = math.sin(TAU * t * speed) * 0.05 * (0.4 + e) + math.sin(TAU * t * (speed + 1) + 1) * 0.03
    H, wd = 165 * size * (1 + fl), 62 * size
    lean = math.sin(TAU * t) * 14 * size
    lit = lerp(0.55, 1.0, e) if s.kind in ("idle", "asleep", "ambient") else 1.0
    if s.kind in ("asleep", "ambient"):
        lit = 0.55

    if s.kind != "ambient":  # warm glow, banded so it also reads as pixel art
        for i in range(6, 0, -1):
            g = (0.05 + 0.03 * (6 - i)) * (0.3 + 0.7 * lit)
            c.ellipse(CX, BASE - H * 0.45, wd * (1.0 + i * 0.15), H * (0.42 + i * 0.04), Body(g))
    if s.kind == "celebrate" and s.tier >= 3:
        aura(c, s, CX, BASE - H * 0.45, max(wd * 1.3, H * 0.55))
    c.line([(CX - 60, BASE + 6), (CX + 48, BASE - 8)], 14, LOG)
    c.line([(CX - 48, BASE - 8), (CX + 60, BASE + 6)], 14, mix(LOG, (0, 0, 0), 0.25))

    if c.outline:
        _flame(c, CX, BASE, wd + c.stroke, H + c.stroke * 2, lean, INK)
    _flame(c, CX, BASE, wd, H, lean, Body(0.72 * lit))
    _flame(c, CX, BASE - 4, wd * 0.74, H * 0.72, lean * 0.7, Body(lit))
    core = mix(CORE_LOW, CORE_HIGH, e)
    _flame(c, CX, BASE - 8, wd * 0.58, H * 0.52, lean * 0.4, core)

    f = min(max(size, 0.55), 1.1)  # face scale; the face always sits inside the bright core
    core_bottom = BASE - 8
    fx, ey = CX + lean * 0.06, core_bottom - 0.3 * (core_bottom - (BASE - 8 - H * 0.52))
    eyes(c, s, fx, ey, 13 * f, 6.5 * f, core)
    mouth(c, s, fx, ey + 12 * f, 5.5 * f)

    n = {"exercise": 8, "react": 10, "celebrate": 6 + 3 * s.tier}.get(s.kind, 4 if e > 0.6 and s.kind == "idle" else 0)
    rng = random.Random(3)
    for _ in range(n):
        ph = (t + rng.random()) % 1
        x = CX + rng.uniform(-50, 50) * size + math.sin(TAU * (ph + rng.random())) * 10
        y = BASE - H * 0.6 - ph * 120
        r = (1 - ph) * rng.uniform(3, 6)
        c.ellipse(x, y, r, r, mix(hx("#ffe28a"), hx("#ff9f1c"), ph))

    match s.kind:
        case "asleep" | "ambient":
            zzz(c, s, CX + 30, BASE - H - 10)
        case "celebrate":
            if s.tier >= 2:
                confetti(c, s, CX, BASE - H * 0.5, 4 * s.tier, spread=0.9 + 0.08 * s.tier)
            if s.tier >= 4:
                crown(c, CX + lean, BASE - H - 4, 38)
