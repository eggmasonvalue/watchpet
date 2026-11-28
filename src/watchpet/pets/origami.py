"""Origami: a folded paper crane. Energy shows as hover altitude, neck poise and wing flap."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import GOLD, WHITE, blush, body_lum, eyes, glints, heart, mouth, shadow, shape, sparkle, vigor, zzz

NAME = "origami"
PALETTE = [
    ("#ef233c", "#ffd166"),  # Torii vermilion shu-iro + gold leaf
    ("#f1f5f9", "#ef233c"),  # Ceremonial white washi + sun crimson
    ("#38bdf8", "#fde68a"),  # Asagi indigo-sky + gold speckle
    ("#ff6b9d", "#fbcfe8"),  # Yoshino sakura washi
    ("#10b981", "#a7f3d0"),  # Bamboo take-iro jade
    ("#f5b700", "#ef4444"),  # Kinpaku gold leaf + lacquer red
    ("#9b6bff", "#e9d5ff"),  # Edo wisteria fuji-iro
    ("#ff8533", "#fde047"),  # Autumn momiji persimmon
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def _mini_crane(c: Canvas, x: float, y: float, sc: float, flap: float, col_hi: Color, col_sh: Color) -> None:
    """Miniature folded paper crane wingmate."""
    shape(c, [(x - 14 * sc, y), (x, y - 9 * sc), (x + 16 * sc, y), (x + 2 * sc, y + 8 * sc)], col_sh)
    shape(c, [(x - 13 * sc, y), (x - 19 * sc, y - 15 * sc), (x - 24 * sc, y - 11 * sc)], col_hi)
    shape(c, [(x + 12 * sc, y), (x + 22 * sc, y - 14 * sc), (x + 15 * sc, y + 3 * sc)], col_sh)
    shape(c, [(x - 8 * sc, y - 2 * sc), (x + 9 * sc, y - 1 * sc), (x - 14 * sc, y - (10 + 18 * flap) * sc)], col_hi)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    match s.kind:
        case "asleep" | "ambient":
            hover, flap, pitch = 0.0, -0.55, 0.12
        case "exercise":
            hover = 38 + math.sin(TAU * t * 2) * 10
            flap, pitch = math.sin(TAU * t * 3) * 0.75, -0.14
        case "celebrate":
            hover = 34 + math.sin(TAU * t * 2) * 8
            flap = math.sin(TAU * t * 2) * 0.78
            pitch = -0.06 + 0.04 * math.cos(TAU * t * 2)
        case "react":
            pop = math.sin(math.pi * t)
            hover, flap, pitch = 24 + 28 * pop, 0.85 * math.sin(math.pi * t * 2), -0.08 * pop
        case _:
            hover = lerp(2, 36, v) + math.sin(TAU * t) * (1.5 + 7 * v)
            flap = lerp(-0.48, 0.25, v) + math.sin(TAU * t * (1 if v < 0.6 else 2)) * lerp(0.06, 0.55, v)
            pitch = lerp(0.14, -0.04, v)

    cy = G - 34 - hover
    shadow(c, CX, G + 4, lerp(52, 28, min(1.0, hover / 48)), 6)

    if tier >= 4:
        rcx, rcy, pleats = CX, G - 72, 16
        for i in range(pleats):
            a0 = i / pleats * TAU + t * TAU / pleats
            a1 = (i + 0.5) / pleats * TAU + t * TAU / pleats
            a2 = (i + 1.0) / pleats * TAU + t * TAU / pleats
            r_in, r_out, r_val = 24, 86, 72
            c.poly(
                [
                    (rcx + r_in * math.cos(a0), rcy + r_in * math.sin(a0)),
                    (rcx + r_out * math.cos(a1), rcy + r_out * math.sin(a1)),
                    (rcx + r_val * math.cos(a2), rcy + r_val * math.sin(a2)),
                ],
                Body(lum * (0.46 if i % 2 == 0 else 0.28)),
            )
            c.line(
                [
                    (rcx + r_val * math.cos(a0), rcy + r_val * math.sin(a0)),
                    (rcx + r_out * math.cos(a1), rcy + r_out * math.sin(a1)),
                    (rcx + r_val * math.cos(a2), rcy + r_val * math.sin(a2)),
                ],
                2.2,
                GOLD,
            )

    if tier >= 1:
        slip_pts = [
            (CX + (i / 10 - 1) * 88, cy + 28 + 14 * math.sin(math.pi * (i / 10 - 1) - TAU * t * 2)) for i in range(21)
        ]
        c.line(slip_pts, 5.0, Body(lum * 0.55))
        c.line(slip_pts, 2.2, WHITE)

    flock_3d: list[tuple[float, float, float, bool, int]] = []
    if tier >= 3:
        for i in range(4):
            fa = TAU * t + i / 4 * TAU
            flock_3d.append(
                (CX + 78 * math.cos(fa), (cy - 4) + 24 * math.sin(fa), math.sin(TAU * t * 2 + i), math.sin(fa) >= 0, i)
            )
        for fx0, fy0, fl_k, front, idx in flock_3d:
            if not front:
                col_h = GOLD if idx % 2 == 1 else Body(lum * 0.8)
                col_s = hx("#d4a024") if idx % 2 == 1 else Body(lum * 0.55)
                _mini_crane(c, fx0, fy0, 0.52, fl_k, col_h, col_s)

    if tier == 2:
        wy_far = cy - 30 + 6 * math.sin(TAU * t * 2 + 1.0)
        _mini_crane(c, CX + 58, wy_far, 0.62, math.sin(TAU * t * 2 + 0.8), GOLD, hx("#d4a024"))

    ca, sa = math.cos(pitch), math.sin(pitch)

    def xf(dx: float, dy: float) -> tuple[float, float]:
        return (CX + dx * ca - dy * sa, cy + dx * sa + dy * ca)

    if s.kind == "exercise":
        for i, yoff in enumerate((-34, 0, 26)):
            ph = (t * 2 + i * 0.33) % 1
            env = math.sin(math.pi * ph)
            lx = CX + 68 - ph * 136
            c.line([(lx, cy + yoff), (lx + 22 * env + 4, cy + yoff)], 2.5, hx("#9fb4d8"))

    wing_y = -28 - 44 * flap
    shape(c, [xf(-8, -8), xf(18, -6), xf(62, wing_y - 6)], Body(lum * 0.58))

    tail_lift = lerp(-18, -56, v) if not asleep else -14
    shape(c, [xf(18, 6), xf(44, -4), xf(66, tail_lift)], Body(lum * 0.72))

    shape(c, [xf(-40, 2), xf(0, -24), xf(44, 2), xf(4, 24)], Body(lum * 0.86))
    c.poly([xf(-38, 2), xf(0, -23), xf(4, 23)], Body(lum * 0.98))

    neck_h = -22 if asleep else lerp(-28, -64, v)
    neck_x = -54 if asleep else lerp(-52, -44, v)
    shape(c, [xf(-38, 2), xf(-16, -12), xf(neck_x, neck_h)], Body(lum * 0.92))
    beak_drop = 14 if asleep else lerp(12, 5, v)
    shape(c, [xf(neck_x, neck_h), xf(neck_x - 20, neck_h + beak_drop), xf(neck_x + 6, neck_h + 10)], Body(lum * 0.74))

    near_y = -18 - 48 * flap
    shape(c, [xf(-24, -4), xf(24, -2), xf(-62, near_y)], Body(lum))

    fx, fy = xf(-4, 2)
    blush(c, s, (fx - 17, fx + 17), fy + 6, 5.5, 3)
    eyes(c, s, fx, fy - 1, 10, 5.2, Body(lum * 0.92))
    mouth(c, s, fx, fy + 8, 5)

    if tier == 2:
        wy_near = cy + 22 + 6 * math.sin(TAU * t * 2 - 0.8)
        _mini_crane(c, CX - 60, wy_near, 0.66, math.sin(TAU * t * 2 - 0.6), Body(lum), Body(lum * 0.72))
    elif tier >= 3:
        for fx0, fy0, fl_k, front, idx in flock_3d:
            if front:
                col_h = GOLD if idx % 2 == 1 else Body(lum)
                col_s = hx("#d4a024") if idx % 2 == 1 else Body(lum * 0.72)
                _mini_crane(c, fx0, fy0, 0.62, fl_k, col_h, col_s)

    if asleep:
        zzz(c, s, CX + 24, cy - 36)
    elif s.kind == "react":
        env = math.sin(math.pi * t)
        sparkle(c, CX - 56, cy - 42, 3 + 7 * env, GOLD)
        heart(c, CX + 48, cy - 44 - 16 * t, 4 + 5 * env)
    elif s.kind == "idle" and v > 0.72:
        glints(c, s, CX, cy - 10, 52, 42)
