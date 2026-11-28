"""Drip: a mid-century lava lamp. Energy shows as thermal wax rise, split droplets and warm glass glow."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp, mix
from ..parts import GOLD, INK, WHITE, body_lum, eyes, glow, mouth, shadow, shape, sparkle, vigor, zzz

NAME = "drip"
PALETTE = [
    ("#ff3b6b", "#ffb703"),  # Astro magenta-red wax + amber lamp glow
    ("#ff7a1a", "#ff3b6b"),  # 70s tangerine lava + sunset pink
    ("#a855f7", "#22d3ee"),  # Blacklight ultraviolet + electric cyan
    ("#22d3ee", "#a3e635"),  # Submarine aqua + volt slime
    ("#84cc16", "#22d3ee"),  # Acid-lime wax + deep teal
    ("#eab308", "#fb7185"),  # Groovy honey-gold + rose
    ("#3b82f6", "#c084fc"),  # Deep-space cobalt + nebula violet
    ("#10b981", "#fde047"),  # Emerald plasma + lemon
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0
    wob = math.sin(math.pi * t * 2) * 0.06 if s.kind == "react" else 0.0
    by = G

    if tier >= 4:
        wcx, wcy = CX, by - 74
        wheel_outer = [
            (
                wcx + (80 + 10 * math.sin(10 * (i / 40 * TAU) - TAU * t * 2)) * math.cos(i / 40 * TAU),
                wcy + (80 + 10 * math.sin(10 * (i / 40 * TAU) - TAU * t * 2)) * 0.84 * math.sin(i / 40 * TAU),
            )
            for i in range(40)
        ]
        c.poly(wheel_outer, Body(lum * 0.26))
        wheel_inner = [
            (
                wcx + (55 + 9 * math.sin(8 * (i / 32 * TAU) + TAU * t * 2)) * math.cos(i / 32 * TAU),
                wcy + (55 + 9 * math.sin(8 * (i / 32 * TAU) + TAU * t * 2)) * 0.84 * math.sin(i / 32 * TAU),
            )
            for i in range(32)
        ]
        c.poly(wheel_inner, Body(lum * 0.45))
        for i in range(8):
            a = i / 8 * TAU + TAU * t
            c.ellipse(wcx + 68 * math.cos(a), wcy + 58 * math.sin(a), 6, 6, GOLD if i % 2 == 0 else Body(lum))
    elif tier >= 1:
        pulse = 0.88 + 0.10 * math.sin(TAU * t * 2)
        glow(c, CX, by - 74, 46 * pulse, 52 * pulse, 1.0)
    elif s.kind != "ambient":
        glow(c, CX, by - 74, 42, 52, 0.15 if asleep else lerp(0.3, 1.0, v))

    orbit_orbs: list[tuple[float, float, float, bool, int]] = []
    if tier >= 3:
        n_orbs = 4 if tier == 3 else 6
        for i in range(n_orbs):
            oa = TAU * t + i / n_orbs * TAU
            tilt_a = 0.28 if i % 2 == 0 else -0.28
            lx0, ly0 = 66 * math.cos(oa), 22 * math.sin(oa)
            ox = CX + lx0 * math.cos(tilt_a) - ly0 * math.sin(tilt_a)
            oy = (by - 80) + lx0 * math.sin(tilt_a) + ly0 * math.cos(tilt_a)
            orbit_orbs.append((ox, oy, 7.5 + 2.5 * math.sin(oa), math.sin(oa) >= 0, i))

    for ox, oy, orad, front, idx in orbit_orbs:
        if not front:
            c.ellipse(ox, oy, orad, orad, GOLD if idx % 3 == 0 else Body(lum * 0.72))

    shadow(c, CX, by + 5, 48, 7)

    shape(c, [(CX - 42, by + 2), (CX - 26, by - 28), (CX + 26, by - 28), (CX + 42, by + 2)], hx("#272530"))
    c.poly([(CX - 36, by + 1), (CX - 22, by - 27), (CX - 4, by - 27), (CX - 10, by + 1)], hx("#3b3848"))

    glass = [
        (CX - 26, by - 28),
        (CX - 38, by - 66),
        (CX - 19, by - 132),
        (CX + 19, by - 132),
        (CX + 38, by - 66),
        (CX + 26, by - 28),
    ]
    shape(c, glass, hx("#191722"))
    liquid = [
        (CX - 24, by - 30),
        (CX - 35, by - 66),
        (CX - 17, by - 130),
        (CX + 17, by - 130),
        (CX + 35, by - 66),
        (CX + 24, by - 30),
    ]
    c.poly(liquid, Body(lum * (0.38 if tier > 0 else 0.28)))

    if not asleep:
        c.ellipse(CX, by - 33, 20, 6, mix(hx("#ff9f1c"), WHITE, 0.8 if tier > 0 else v * 0.5))

    if asleep:
        main_x, main_y, mrx, mry = CX, by - 42, 26.0, 13.0
        blobs: list[tuple[float, float, float, float]] = []
    elif s.kind == "exercise":
        rise = math.sin(TAU * t * 2) * 14
        main_x, main_y, mrx, mry = CX + math.sin(TAU * t) * 4, by - 68 + rise, 21.0, 23.0
        blobs = [
            (CX - 10, by - 106 - 12 * math.sin(TAU * t * 2), 10, 12),
            (CX + 11, by - 46 + 10 * math.cos(TAU * t * 2), 11, 9),
            (CX + 4, by - 118 + 6 * math.sin(TAU * t * 3), 6, 7),
        ]
    elif tier > 0:
        main_x, main_y, mrx, mry = CX + 6 * math.sin(TAU * t), by - 74 + 12 * math.sin(TAU * t * 2), 22.0, 23.0
        blobs = [
            (CX - 9 * math.cos(TAU * t), by - 110 + 7 * math.sin(TAU * t * 2), 10.5, 11.5),
            (CX + 10 * math.sin(TAU * t), by - 45 - 6 * math.sin(TAU * t * 2), 11.5, 9.5),
        ]
    elif s.kind == "react":
        sc = math.sin(math.pi * t)
        main_x, main_y, mrx, mry = CX + wob * 40, by - 72 - 14 * sc, 24 - 4 * sc, 22 + 7 * sc
        blobs = [(CX - 14 * sc, by - 110 - 10 * sc, 8, 9), (CX + 15 * sc, by - 46, 9, 8)]
    else:
        float_h = lerp(43, 78, v) + math.sin(TAU * t) * (2 + 8 * v)
        main_x, main_y = CX + math.sin(TAU * t) * 3 * v, by - float_h
        mrx = lerp(26, 21, v) * (1 - 0.04 * math.sin(TAU * t))
        mry = lerp(14, 24, v) * (1 + 0.05 * math.sin(TAU * t))
        blobs = []
        if v > 0.35:
            ph1 = (t + 0.2) % 1
            env1 = math.sin(math.pi * ph1)
            blobs.append((CX + 8 * math.sin(TAU * ph1), by - 42 - ph1 * 72 * v, (7 * v + 3) * env1, (8 * v + 3) * env1))
        if v > 0.7:
            ph2 = (t + 0.65) % 1
            env2 = math.sin(math.pi * ph2)
            blobs.append((CX - 7 * math.cos(TAU * ph2), by - 44 - ph2 * 76, 7 * env2, 8 * env2))

    for bx, by_b, brx, bry in blobs:
        if brx > 1.2:
            c.ellipse(bx, by_b, brx, bry, Body(lum * 0.85))
            c.ellipse(bx - brx * 0.15, by_b - bry * 0.15, brx * 0.65, bry * 0.65, GOLD if tier >= 4 else Body(lum))

    c.ellipse(main_x, main_y, mrx, mry, Body(lum * 0.78))
    c.ellipse(main_x - mrx * 0.08, main_y - mry * 0.1, mrx * 0.88, mry * 0.88, Body(lum))
    c.ellipse(main_x - mrx * 0.38, main_y - mry * 0.42, mrx * 0.18, mry * 0.14, WHITE)

    eyes(c, s, main_x, main_y - 1, mrx * 0.38, 5.8, Body(lum))
    mouth(c, s, main_x, main_y + 9, 5.2)

    c.line([(CX - 29, by - 66), (CX - 16, by - 122)], 3, WHITE)

    cap_lift, cap_tilt = 0.0, 0.0
    if tier >= 2:
        cap_lift = 10.0 + 3.0 * math.sin(TAU * t * 2)
        cap_tilt = 0.12 * math.sin(TAU * t)
        c.ellipse(CX, by - 132, 16, 4.5, GOLD)
        for k in range(3):
            ph = (t * 2 + k / 3) % 1
            env = math.sin(math.pi * ph)
            bx0 = CX + (k - 1) * 8 * (0.4 + ph)
            c.ellipse(bx0, by - 132 - ph * 12, 4 * env + 1.5, 4 * env + 1.5, GOLD if k == 1 else Body(lum))

    cca, csa = math.cos(cap_tilt), math.sin(cap_tilt)
    cy_cap = by - 142 - cap_lift

    def cxf(dx: float, dy: float) -> tuple[float, float]:
        return (CX + dx * cca - dy * csa, cy_cap + dx * csa + dy * cca)

    shape(c, [cxf(-19, 10), cxf(-14, -10), cxf(14, -10), cxf(19, 10)], hx("#272530"))
    c.poly([cxf(-16, 9), cxf(-12, -9), cxf(-2, -9), cxf(-4, 9)], hx("#3b3848"))

    for ox, oy, orad, front, idx in orbit_orbs:
        if front:
            if c.outline:
                c.ellipse(ox, oy, orad + c.stroke, orad + c.stroke, INK)
            c.ellipse(ox, oy, orad, orad, GOLD if idx % 3 == 0 else Body(lum))
            c.ellipse(ox - orad * 0.3, oy - orad * 0.3, orad * 0.28, orad * 0.28, WHITE)

    if asleep:
        zzz(c, s, CX + 26, by - 108)
    elif s.kind == "react":
        env = math.sin(math.pi * t)
        sparkle(c, CX - 46, by - 96, 3 + 7 * env, GOLD)
        sparkle(c, CX + 46, by - 82, 3 + 6 * env, WHITE)
