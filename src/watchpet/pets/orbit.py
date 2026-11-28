"""Orbit: a ringed planet and moon. Energy shows as axial tilt, atmospheric glow and 3D moon orbit."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, glints, glow, mouth, shape, sparkle, vigor, zzz

NAME = "orbit"
PALETTE = [
    ("#e8a852", "#fde68a"),  # Cassini Saturnian ochre-gold
    ("#38bdf8", "#a5f3fc"),  # Voyager Uranus ice-giant cyan
    ("#3b82f6", "#67e8f9"),  # Neptune supersonic cobalt
    ("#e0633c", "#fbbf24"),  # Jovian Great-Red-Spot terracotta
    ("#9b6bff", "#f472b6"),  # Hot-Jupiter exoplanet ultraviolet
    ("#10b981", "#5eead4"),  # Aurora biosignature emerald
    ("#ff4d79", "#fda4af"),  # Carina nebula rose-crimson
    ("#eab308", "#38bdf8"),  # Titan hazed amber + methane blue
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    bob = math.sin(TAU * t) * (3 if asleep else lerp(4, 10, v))
    if s.kind in ("celebrate", "exercise"):
        bob = math.sin(TAU * t * 2) * 8
    elif s.kind == "react":
        bob = -14 * math.sin(math.pi * t)

    cy, r = G - 68 + bob, 45.0
    tilt = 0.48 if asleep else lerp(0.45, -0.24, v)
    if s.kind == "exercise":
        tilt = -0.30 + 0.06 * math.sin(TAU * t * 2)
    elif tier > 0:
        tilt = -0.24 + 0.06 * math.sin(TAU * t * 2)

    ca, sa = math.cos(tilt), math.sin(tilt)
    ring_rx, ring_ry = 92.0, 23.0

    def ring_pt(u: float, rad_k: float = 1.0, ang_override: float | None = None) -> tuple[float, float]:
        a_use = tilt if ang_override is None else ang_override
        ca0, sa0 = math.cos(a_use), math.sin(a_use)
        lx0, ly0 = ring_rx * rad_k * math.cos(u), ring_ry * rad_k * math.sin(u)
        return (CX + lx0 * ca0 - ly0 * sa0, cy + lx0 * sa0 + ly0 * ca0)

    if tier >= 4:
        glow(c, CX, cy, r + 6, r + 6, 1.0)
        for i in range(12):
            a = i / 12 * TAU + t * TAU / 12
            r_tip = r + (32 if i % 2 == 0 else 21) + 4 * math.sin(TAU * t * 2 + i)
            c.poly(
                [
                    (CX + r * 0.95 * math.cos(a - 0.14), cy + r * 0.95 * math.sin(a - 0.14)),
                    (CX + r_tip * math.cos(a), cy + r_tip * math.sin(a)),
                    (CX + r * 0.95 * math.cos(a + 0.14), cy + r * 0.95 * math.sin(a + 0.14)),
                ],
                GOLD if i % 2 == 0 else Body(lum * 0.7),
            )
        c.ellipse(CX, cy, r + 7, r + 7, WHITE)
    elif tier >= 3:
        for arm in (0.0, math.pi):
            arm_pts = [
                (
                    CX + (28 + (k / 17) * 62) * math.cos(arm + (k / 17) * 2.6 - TAU * t),
                    cy + (28 + (k / 17) * 62) * 0.85 * math.sin(arm + (k / 17) * 2.6 - TAU * t),
                )
                for k in range(18)
            ]
            c.line(arm_pts, 11, Body(lum * 0.34))
            c.line(arm_pts, 4.5, Body(lum * 0.68))
    elif s.kind != "ambient":
        glow(c, CX, cy, r + 10, r + 10, 0.15 if asleep else lerp(0.25, 0.95, v))

    spd = 0 if asleep else (2 if s.kind in ("exercise", "celebrate") else 1)
    ma = -1.1 if asleep else (TAU * t * spd + 0.6)
    mx, my = ring_pt(ma, 1.08)
    moon_front = math.sin(ma) >= 0

    tilt2, ma2 = -tilt + 0.62, -TAU * t * 2 + 1.8
    mx2, my2 = ring_pt(ma2, 0.98, tilt2)
    moon2_front = math.sin(ma2) >= 0

    ma3 = TAU * t + 2.5
    mx3, my3 = ring_pt(ma3, 1.15, 0.05)
    moon3_front = math.sin(ma3) >= 0

    def draw_moon(x: float, y: float, rad: float, gold_tint: bool) -> None:
        if c.outline:
            c.ellipse(x, y, rad + c.stroke, rad + c.stroke, INK)
        c.ellipse(x, y, rad, rad, GOLD if gold_tint else hx("#d8dee9"))
        c.ellipse(x - 1.8, y - 1.8, rad * 0.65, rad * 0.65, WHITE)

    back_outer = [ring_pt(math.pi + i / 24 * math.pi, 1.0) for i in range(25)]
    back_inner = [ring_pt(TAU - i / 24 * math.pi, 0.72) for i in range(25)]
    c.poly(back_outer + back_inner, Body(lum * 0.55))

    if tier >= 2:
        b2_out = [ring_pt(math.pi + i / 20 * math.pi, 0.94, tilt2) for i in range(21)]
        b2_in = [ring_pt(TAU - i / 20 * math.pi, 0.78, tilt2) for i in range(21)]
        c.poly(b2_out + b2_in, GOLD if tier >= 4 else Body(lum * 0.45))

    if not moon_front:
        if tier >= 1:
            c.line([ring_pt(ma - k * 0.08, 1.08) for k in range(8)], 4.0, GOLD)
        draw_moon(mx, my, 8.5, tier >= 1 or v > 0.6)
    if tier >= 2 and not moon2_front:
        draw_moon(mx2, my2, 7.0, True)
    if tier >= 3 and not moon3_front:
        draw_moon(mx3, my3, 6.0, False)

    if c.outline:
        c.ellipse(CX, cy, r + c.stroke, r + c.stroke, INK)
    c.ellipse(CX, cy, r, r, Body(lum * 0.68))
    c.ellipse(CX - r * 0.09, cy - r * 0.1, r * 0.9, r * 0.9, Body(lum))
    band_pts = [
        (CX + (-0.82 + 1.64 * i / 12) * r * ca + 14 * sa, cy + (-0.82 + 1.64 * i / 12) * r * sa - 14 * ca)
        for i in range(13)
    ]
    c.line(band_pts, 6, Body(min(1.0, lum * 1.12)))
    c.ellipse(CX - r * 0.44, cy - r * 0.46, 9, 6, WHITE)

    blush(c, s, (CX - 23, CX + 23), cy + 7, 7, 3.5)
    eyes(c, s, CX, cy - 1, 14, 6.8, Body(lum))
    mouth(c, s, CX, cy + 11, 6.5)

    front_outer = [ring_pt(i / 24 * math.pi, 1.0) for i in range(25)]
    front_inner = [ring_pt(math.pi - i / 24 * math.pi, 0.72) for i in range(25)]
    shape(c, front_outer + front_inner, Body(min(1.0, lum * 0.92)), outline=False)
    stripe_col = GOLD if (v > 0.5 or tier >= 1) else hx("#dce4f0")
    c.line([ring_pt(i / 20 * math.pi, 0.86) for i in range(21)], 3.2 if tier >= 1 else 2.5, stripe_col)

    if tier >= 2:
        f2_out = [ring_pt(i / 20 * math.pi, 0.94, tilt2) for i in range(21)]
        f2_in = [ring_pt(math.pi - i / 20 * math.pi, 0.78, tilt2) for i in range(21)]
        shape(c, f2_out + f2_in, GOLD if tier >= 4 else Body(lum * 0.78), outline=False)

    if moon_front:
        if tier >= 1:
            c.line([ring_pt(ma - k * 0.08, 1.08) for k in range(8)], 4.5, GOLD)
        m_rad = 8.5 + (3 * math.sin(math.pi * t) if s.kind == "react" else 0)
        draw_moon(mx, my, m_rad, tier >= 1 or v > 0.6)
    if tier >= 2 and moon2_front:
        draw_moon(mx2, my2, 7.0, True)
    if tier >= 3 and moon3_front:
        draw_moon(mx3, my3, 6.0, False)

    if tier >= 4:
        dx0, dy0 = CX - r * 0.72, cy - r * 0.72
        sparkle(c, dx0, dy0, 18 + 5 * math.sin(TAU * t * 2), WHITE)
        sparkle(c, dx0, dy0, 10, GOLD)

    if asleep:
        zzz(c, s, CX + 30, cy - r + 2)
    elif s.kind == "react":
        sparkle(c, mx, my - 16, 4 + 9 * math.sin(math.pi * t), GOLD)
    elif s.kind == "idle" and v > 0.7:
        glints(c, s, CX, cy, r * 1.15, r * 1.05)
