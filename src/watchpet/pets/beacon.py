"""Beacon: a coastal lighthouse on rocky waves. Energy shows as Fresnel beam reach and ocean chop."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp, mix
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, mouth, shape, sparkle, vigor, zzz

NAME = "beacon"
PALETTE = [
    ("#ef233c", "#ffd166"),  # Signal lighthouse red + Fresnel gold
    ("#e2e8f0", "#ef233c"),  # Portland Head whitewash + Trinity red
    ("#2ec4ff", "#ffd166"),  # North Atlantic horizon blue + beacon gold
    ("#f59e0b", "#38bdf8"),  # Amber fog-horn + sea spray
    ("#10b981", "#fde68a"),  # Starboard harbour sea-glass emerald
    ("#3b82f6", "#fbbf24"),  # Breton marine cobalt + brass
    ("#fb7185", "#fde68a"),  # Dusk sunset coral + lantern
    ("#2dd4bf", "#bae6fd"),  # Nordic fjord turquoise
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def _sailboat(c: Canvas, x: float, y: float, side: int, bob: float, lum: float) -> None:
    """Miniature coastal sloop riding the harbour waves."""
    yb = y + bob
    shape(c, [(x - 14, yb - 4), (x + 14, yb - 4), (x + 9, yb + 3), (x - 9, yb + 3)], GOLD)
    c.line([(x, yb - 4), (x, yb - 28)], 2.2, WHITE)
    shape(c, [(x + side * 2, yb - 27), (x + side * 14, yb - 7), (x + side * 2, yb - 7)], WHITE)
    shape(c, [(x - side * 2, yb - 23), (x - side * 10, yb - 7), (x - side * 2, yb - 7)], Body(lum))


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0
    by = G + 4
    lx, ly = CX, by - 122

    if tier >= 3:
        bands = ((by - 126, 6, Body(lum * 0.42)), (by - 114, 8, Body(lum * 0.75)), (by - 102, 6, hx("#7bd389")))
        for band_i, (y_base, amp, col) in enumerate(bands):
            top_pts, bot_pts = [], []
            for j in range(19):
                u = j / 9 - 1
                ax = CX + u * 88
                wave = amp * math.sin(math.pi * u * 1.5 + TAU * t + band_i)
                curtain_h = (20 - 10 * u * u) * (0.75 + 0.25 * math.sin(TAU * (t + j / 9)))
                top_pts.append((ax, y_base + wave - curtain_h))
                bot_pts.append((ax, y_base + wave))
            c.poly(top_pts + bot_pts[::-1], col)

    if tier >= 4:
        for k in range(8):
            a = k / 8 * TAU + t * TAU / 4
            rk = 1.0 if k % 2 == 0 else 0.68
            rx_s, ry_s, w_a = 78 * rk, 42 * rk, 0.09
            c.poly(
                [
                    (lx, ly),
                    (lx + rx_s * math.cos(a - w_a), ly + ry_s * math.sin(a - w_a)),
                    (lx + rx_s * math.cos(a + w_a), ly + ry_s * math.sin(a + w_a)),
                ],
                GOLD if k % 2 == 0 else Body(lum * 0.65),
            )

    if not asleep and s.kind != "ambient":
        spd = 2 if s.kind in ("exercise", "celebrate") else 1
        sweep = math.cos(TAU * t * spd)
        reach = lerp(38, 96, v) if s.kind == "idle" else 98
        spread = lerp(10, 24, v) if s.kind == "idle" else (28 if tier >= 1 else 25)
        for side in (-1, 1):
            bx1 = lx + side * reach * abs(sweep)
            if abs(bx1 - lx) > 10:
                cone_l = (0.45 if tier >= 1 else 0.28) * lum
                c.poly([(lx, ly), (bx1, ly - spread), (bx1, ly + spread * 0.75)], Body(cone_l))
                mx_c = bx1 * 0.78 + lx * 0.22
                c.poly([(lx, ly), (mx_c, ly - spread * 0.45), (mx_c, ly + spread * 0.35)], GOLD)

    if tier >= 2:
        for side in (-1, 1) if tier >= 3 else (-1,):
            p0, p1 = (CX + side * 22, by - 110), (CX + side * 78, by - 24)
            sag_pts = [
                (lerp(p0[0], p1[0], j / 8), lerp(p0[1], p1[1], j / 8) + 12 * (j / 8) * (1 - j / 8)) for j in range(9)
            ]
            c.line(sag_pts, 2.0, WHITE)
            for j in range(1, 7):
                u = j / 7
                fx0, fy0 = lerp(p0[0], p1[0], u), lerp(p0[1], p1[1], u) + 12 * u * (1 - u)
                flutter = 3 * math.sin(TAU * t * 2 + j)
                c.poly(
                    [(fx0 - 4, fy0), (fx0 + 4, fy0 + 3), (fx0 + side * 2, fy0 + 12 + flutter)],
                    GOLD if j % 2 == 0 else Body(lum),
                )

    shape(c, [(CX - 62, by + 2), (CX - 46, by - 18), (CX + 46, by - 18), (CX + 64, by + 2)], hx("#2e2d3a"))
    c.poly([(CX - 46, by - 18), (CX - 18, by - 24), (CX + 22, by - 22), (CX + 46, by - 18)], hx("#3f3e4f"))

    stripes = [
        (0.00, 0.34, Body(lum * 0.92), Body(lum * 0.68)),
        (0.34, 0.67, hx("#f4f1ea"), hx("#d0ccc3")),
        (0.67, 1.00, Body(lum * 0.96), Body(lum * 0.72)),
    ]
    if c.outline:
        c.line(
            [(CX - 34, by - 20), (CX - 20, by - 108), (CX + 20, by - 108), (CX + 34, by - 20), (CX - 34, by - 20)],
            c.stroke * 2,
            INK,
        )
    for u0, u1, col_hi, col_sh in stripes:
        y0, y1 = lerp(by - 20, by - 108, u0), lerp(by - 20, by - 108, u1)
        w0, w1 = lerp(34, 20, u0), lerp(34, 20, u1)
        c.poly([(CX - w0, y0), (CX - w1, y1), (CX + w1, y1), (CX + w0, y0)], col_sh)
        c.poly([(CX - w0, y0), (CX - w1, y1), (CX + w1 * 0.25, y1), (CX + w0 * 0.25, y0)], col_hi)

    win_col = GOLD if (asleep or tier >= 1) else hx("#26232e")
    c.poly([(CX - 5, by - 82), (CX + 5, by - 82), (CX + 5, by - 92), (CX - 5, by - 92)], win_col)

    shape(c, [(CX - 26, by - 108), (CX + 26, by - 108), (CX + 24, by - 114), (CX - 24, by - 114)], hx("#26232e"))
    lantern_col = hx("#3b3a4a") if asleep else mix(GOLD, WHITE, 0.45 + 0.45 * v)
    shape(c, [(CX - 17, by - 114), (CX + 17, by - 114), (CX + 17, by - 132), (CX - 17, by - 132)], lantern_col)
    if not asleep:
        c.ellipse(lx, ly, 9 + 3 * v, 7 + 2 * v, WHITE)
    shape(c, [(CX - 21, by - 132), (CX, by - 148), (CX + 21, by - 132)], Body(lum * 0.9))
    c.line([(CX, by - 148), (CX, by - 156)], 3, GOLD)

    fy = by - 54
    blush(c, s, (CX - 17, CX + 17), fy + 6, 5.5, 3)
    eyes(c, s, CX, fy, 10.5, 5.2, hx("#f4f1ea"))
    mouth(c, s, CX, fy + 9, 5.2)

    if tier >= 2:
        _sailboat(c, CX + 64, by - 6, 1, 3.5 * math.sin(TAU * t * 2), lum)
    if tier >= 4:
        _sailboat(c, CX - 64, by - 6, -1, 3.5 * math.cos(TAU * t * 2), lum)

    chop = 1.5 if asleep else (7.0 if s.kind == "exercise" else (5.5 if tier > 0 else lerp(2.0, 5.5, v)))
    w_spd = 2 if s.kind in ("exercise", "celebrate") else 1
    wave_pts = [(CX - 82, by + 8)]
    wave_pts += [(CX - 82 + i * 9.1, by - 3 + chop * math.sin(TAU * (t * w_spd + i / 6))) for i in range(19)]
    wave_pts.append((CX + 82, by + 8))
    c.poly(wave_pts, hx("#4cc9f0"))

    if asleep:
        zzz(c, s, CX + 26, by - 110)
    elif s.kind == "react":
        sparkle(c, lx, ly, 22 * math.sin(math.pi * t) + 6, WHITE)
