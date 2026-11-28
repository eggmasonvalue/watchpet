"""Ember: a living campfire spirit. Energy shows as flame height, coal glow, travelling wave and sparks."""

import math
import random

from ..canvas import TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import INK, eyes, glow, mouth, ring_poly, shadow, shape, sparkle, zzz

NAME = "ember"
PALETTE = [
    ("#ff7a29", "#ffd166"),  # Hearthside pine amber
    ("#ff3b47", "#ffb703"),  # Blacksmith forge crimson + molten gold
    ("#ffb703", "#fff3b0"),  # Solar flare gold
    ("#2ec4ff", "#bae6fd"),  # Bunsen starfire cyan-blue
    ("#10b981", "#6ee7b7"),  # Copper-driftwood sea-salt emerald
    ("#9b6bff", "#e879f9"),  # Alchemist potassium violet
    ("#ff3d8b", "#fda4af"),  # Lithium rose-salt carmine
    ("#14b8a6", "#5eead4"),  # Will-o'-the-wisp marsh teal
]

CX, BASE = 228.0, 304.0
BARK_DARK, BARK_MID = hx("#3b241c"), hx("#59382b")
WOOD_FACE, WOOD_RING = hx("#d4a373"), hx("#8c5a3c")
HOT_CORE, SLEEP_CORE = hx("#fff9eb"), hx("#ffe8c8")


def _size(s: State) -> float:
    match s.kind:
        case "asleep" | "ambient":
            return 0.40
        case "exercise":
            return 0.98
        case "celebrate":
            return 0.92 + 0.025 * s.tier
        case "react":
            return 0.88 + 0.32 * math.sin(math.pi * s.t) * (1 - s.t * 0.45)
        case _:
            return lerp(0.44, 1.02, s.energy)


def _log(c: Canvas, x0: float, y0: float, x1: float, y1: float, r: float, end_at_1: bool) -> None:
    dx, dy = x1 - x0, y1 - y0
    ln = math.hypot(dx, dy)
    nx, ny = -dy / ln * r, dx / ln * r
    poly = [(x0 + nx, y0 + ny), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)]
    shape(c, poly, BARK_DARK)
    # Upper warm bark highlight
    top_strip = [(x0 + nx * 0.85, y0 + ny * 0.85), (x1 + nx * 0.85, y1 + ny * 0.85), (x1, y1), (x0, y0)]
    c.poly(top_strip, BARK_MID)
    ex, ey = (x1, y1) if end_at_1 else (x0, y0)
    if c.outline:
        c.ellipse(ex, ey, r * 0.82 + c.stroke, r * 1.02 + c.stroke, INK)
    c.ellipse(ex, ey, r * 0.82, r * 1.02, WOOD_FACE)
    c.ellipse(ex, ey, r * 0.42, r * 0.54, WOOD_RING)


def _hearth(c: Canvas, lit: float, t: float, roar: float) -> None:
    shadow(c, CX, BASE + 15, 72, 7.5)
    _log(c, CX - 58, BASE - 8, CX + 58, BASE + 9, 8.5, end_at_1=True)
    _log(c, CX - 58, BASE + 9, CX + 58, BASE - 8, 8.5, end_at_1=False)
    # Bed of glowing coals nestled in the log cross, tinted in today's flame chemistry
    pulse = 0.85 + 0.15 * math.sin(TAU * t * 2)
    for i, (dx, dy, rx, ry) in enumerate(
        ((-22, 4, 9, 5), (-9, 6, 10, 5.5), (5, 5, 11, 6), (19, 4, 9, 5), (-2, 1, 12, 5.5))
    ):
        coal_l = min(1.0, (0.62 + 0.28 * roar + 0.08 * (i % 2)) * lit * pulse)
        c.ellipse(CX + dx, BASE + dy, rx, ry, Body(coal_l))
        if roar > 0.2 and i % 2 == 0:
            c.ellipse(CX + dx, BASE + dy, rx * 0.45, ry * 0.45, HOT_CORE)


def _tongue_pts(
    cx: float, base_y: float, wd: float, h: float, t: float, cycles: int, phase: float, wave_amp: float, n: int = 44
) -> list[tuple[float, float]]:
    """Living flame tongue with an upward-travelling S-wave (seamless integer ``cycles``)."""
    pts = []
    for i in range(n + 1):
        u = i / n * TAU
        x_u = math.sin(u) * (math.sin(u / 2) ** 1.55)
        up = (math.cos(u) + 1) / 2
        wave = wave_amp * (up**1.35) * math.sin(TAU * (t * cycles - up * 0.82) + phase)
        pinch = 1.0 + 0.07 * math.sin(TAU * (t * cycles - up * 1.25) + phase)
        pts.append((cx + x_u * wd * pinch + wave, base_y - up * h))
    return pts


def _phoenix_wings(c: Canvas, t: float, lit: float) -> None:
    """Sweeping multi-pinion flame wings unfurled from the hearth for tier-4 celebration."""
    flap = math.sin(TAU * t * 2)
    for side in (-1, 1):
        tip_y = 172 - 12 * flap
        outer = [
            (CX + side * 22, BASE - 24),
            (CX + side * 74, BASE - 84 - 6 * flap),
            (CX + side * 110, tip_y),
            (CX + side * 92, tip_y + 38),
            (CX + side * 104, tip_y + 54),
            (CX + side * 78, BASE - 36),
            (CX + side * 86, BASE - 18),
            (CX + side * 34, BASE - 10),
        ]
        inner = [
            (CX + side * 24, BASE - 24),
            (CX + side * 62, BASE - 70 - 5 * flap),
            (CX + side * 88, tip_y + 18),
            (CX + side * 66, BASE - 34),
            (CX + side * 30, BASE - 14),
        ]
        shape(c, outer, Body(0.72 * lit))
        c.poly(inner, Body(lit))
        c.ellipse(CX + side * 86, tip_y + 18, 4.5, 4.5, HOT_CORE)


def _vortex_wisps(c: Canvas, h: float, t: float, front: bool) -> None:
    """Helical thermal updraft wisps orbiting Ember in 3D depth."""
    for k in range(6):
        ph = (t + k / 6) % 1.0
        ang = TAU * (ph * 1.5 + k * 0.5)
        in_front = math.sin(ang) >= 0
        if in_front != front:
            continue
        env = math.sin(math.pi * ph)
        if env <= 0.12:
            continue
        rx = 52 + 18 * ph
        wx = CX + rx * math.cos(ang)
        wy = BASE - 14 - ph * (h + 12) + 7 * math.sin(ang)
        r = (4.5 + 3.0 * env) * (1.12 if front else 0.82)
        c.ellipse(wx, wy, r, r * 1.35, Body(0.95 if front else 0.65))
        if front:
            c.ellipse(wx, wy, r * 0.48, r * 0.65, HOT_CORE)


def draw(c: Canvas, s: State) -> None:
    e, t = s.energy, s.t
    size = _size(s)
    cycles = 1 if s.kind in ("asleep", "ambient") else (3 if s.kind == "exercise" else 2)
    fl = math.sin(TAU * t * cycles) * 0.045 * (0.4 + e)
    h = 138.0 * size * (1.0 + fl)
    wd = 54.0 * size
    wave_amp = (16.5 if s.kind == "exercise" else 12.5) * size
    lit = 0.55 if s.kind in ("asleep", "ambient") else (lerp(0.58, 1.0, e) if s.kind == "idle" else 1.0)
    roar = 1.0 if s.kind in ("celebrate", "exercise", "react") else max(0.0, (e - 0.5) * 1.4)

    # Warm ambient halo behind hearth & flame
    if s.kind != "ambient":
        halo_k = (0.35 + 0.65 * lit) * (1.25 if (s.kind == "celebrate" and s.tier >= 3) else 1.0)
        glow(c, CX, BASE - h * 0.48, wd * 0.78, h * 0.29, halo_k)

    # Tier 3+: Expanding heat-shimmer rings behind the spirit
    if s.kind == "celebrate" and s.tier >= 3:
        for k in range(2):
            ph = (t + k * 0.5) % 1.0
            env = math.sin(math.pi * ph)
            c.poly(ring_poly(CX, BASE - h * 0.46, 56 + 46 * ph, 52 + 42 * ph, 3.2 * env), Body(0.45 * env))

    # Tier 4: Phoenix Hearth flame-wings unfurling from the hearth
    if s.kind == "celebrate" and s.tier >= 4:
        _phoenix_wings(c, t, lit)

    # Tier 2+: Back pass of thermal vortex wisps (occluded behind flame)
    if s.kind == "celebrate" and s.tier >= 2:
        _vortex_wisps(c, h, t, front=False)

    # Split-log hearth + glowing coal bed
    _hearth(c, lit, t, roar if s.kind not in ("asleep", "ambient") else 0.0)

    # Flanking dancing side flame-licks + main living spirit tongue
    lick_k = 0.56 if s.kind not in ("asleep", "ambient") else 0.38
    for side, ph_off in ((-1, 1.85), (1, -1.85)):
        pts_l = _tongue_pts(CX + side * wd * 0.52, BASE - 2, wd * 0.44, h * lick_k, t, cycles, ph_off, wave_amp * 0.7)
        shape(c, pts_l, Body(0.70 * lit))
        pts_li = _tongue_pts(
            CX + side * wd * 0.50, BASE - 4, wd * 0.28, h * lick_k * 0.72, t, cycles, ph_off, wave_amp * 0.5
        )
        c.poly(pts_li, Body(lit))

    outer = _tongue_pts(CX, BASE, wd, h, t, cycles, 0.0, wave_amp)
    mid = _tongue_pts(CX, BASE - 4, wd * 0.75, h * 0.75, t, cycles, 0.15, wave_amp * 0.72)
    core_col: Color = SLEEP_CORE if s.kind in ("asleep", "ambient") else HOT_CORE
    inner = _tongue_pts(CX, BASE - 8, wd * 0.54, h * 0.50, t, cycles, 0.30, wave_amp * 0.42)
    shape(c, outer, Body(0.72 * lit))
    c.poly(mid, Body(lit))
    c.poly(inner, core_col)

    # Expressive face nestled inside the bright incandescent heart
    f = min(max(size, 0.56), 1.06)
    face_sway = wave_amp * 0.16 * math.sin(TAU * t * cycles)
    fx, ey = CX + face_sway, BASE - 8 - h * 0.17
    eyes(c, s, fx, ey, 13.0 * f, 6.4 * f, core_col)
    mouth(c, s, fx, ey + 11.8 * f, 5.5 * f)

    # Tier 2+: Front pass of thermal vortex wisps
    if s.kind == "celebrate" and s.tier >= 2:
        _vortex_wisps(c, h, t, front=True)

    # Zero-pop rising sparks tinted in today's flame chemistry + white-hot core
    n_sparks = {
        "exercise": 8,
        "react": 9,
        "celebrate": 6 + 2 * s.tier,
    }.get(s.kind, 4 if (s.kind == "idle" and e > 0.55) else 0)
    rng = random.Random(11)
    for k in range(n_sparks):
        ph = (
            (t * 2 + rng.random()) % 1.0
            if s.kind == "exercise"
            else (t + k / max(1, n_sparks) + rng.uniform(-0.04, 0.04)) % 1.0
        )
        env = math.sin(math.pi * ph)
        sx_off = rng.uniform(-44, 44) * size + 9.0 * math.sin(TAU * (ph + rng.random()))
        sy = max(138.0, BASE - h * 0.58 - ph * 86.0 * size)
        r = rng.uniform(3.2, 5.6) * env
        if r > 0.6:
            c.ellipse(CX + sx_off, sy, r, r, HOT_CORE if k % 3 == 0 else Body(0.96))

    # Tier 3+: Snapping 4-point incandescent starfire crackles
    if s.kind == "celebrate" and s.tier >= 3:
        n_stars = 5 if s.tier == 3 else 7
        for k in range(n_stars):
            ph = (t * 2 + k / n_stars) % 1.0
            env = math.sin(math.pi * ph)
            ang = k / n_stars * TAU + 0.4
            rx_s, ry_s = 74 + 18 * (k % 2), 62 + 12 * (k % 2)
            sx = CX + rx_s * math.cos(ang)
            sy = max(140.0, min(320.0, (BASE - h * 0.48) + ry_s * math.sin(ang)))
            if env > 0.15:
                sparkle(c, sx, sy, (6.5 + 3.5 * (k % 2)) * env, HOT_CORE if k % 2 == 0 else Body(1.0))

    if s.kind in ("asleep", "ambient"):
        zzz(c, s, CX + 28, BASE - h - 8)
