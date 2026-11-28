"""Moka: an octagonal stovetop espresso pot. Energy shows as burner flame, percolation chug and steam."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp
from ..parts import GOLD, WHITE, blush, body_lum, eyes, heart, mouth, ring_poly, shadow, shape, vigor, zzz

NAME = "moka"
PALETTE = [
    ("#dce3ee", "#f59e0b"),  # Classic Bialetti aluminium + crema amber
    ("#ef233c", "#fbbf24"),  # Napoli flame red enamel + brass
    ("#10b981", "#fb923c"),  # Sicilian pistachio + terracotta
    ("#3b82f6", "#fde68a"),  # Amalfi cobalt enamel + lemon cream
    ("#f59e0b", "#ef4444"),  # Milanese saffron-ochre + Campari red
    ("#2dd4bf", "#fbbf24"),  # Mid-century seafoam mint + brass
    ("#fb7185", "#fde68a"),  # Bologna coral-rose + pannacotta
    ("#a855f7", "#f9a8d4"),  # Lavender gelato enamel
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def _demitasse(c: Canvas, x: float, y: float, lum: float, t: float) -> None:
    """Porcelain espresso cup and saucer catching Moka's pour."""
    shadow(c, x, y + 4, 22, 4)
    shape(c, [(x - 22, y - 2), (x + 22, y - 2), (x + 16, y + 3), (x - 16, y + 3)], WHITE)
    c.ellipse(x - 17, y - 13, 6, 5.5, WHITE)
    c.ellipse(x - 17, y - 13, 3, 2.8, hx("#181a22"))
    shape(c, [(x - 16, y - 24), (x + 16, y - 24), (x + 12, y - 2), (x - 12, y - 2)], WHITE)
    c.poly([(x - 13, y - 12), (x + 13, y - 12), (x + 12, y - 7), (x - 12, y - 7)], Body(lum * 0.9))
    c.ellipse(x, y - 24, 15, 4.5, hx("#5c2f16"))
    c.ellipse(x + 0.8 * math.sin(TAU * t * 2), y - 24, 10.5, 3.0, hx("#dfa066"))


def _coffee_bean(c: Canvas, x: float, y: float, ang: float, sc: float = 1.0) -> None:
    ca, sa = math.cos(ang), math.sin(ang)
    rx, ry = 6.5 * sc, 4.5 * sc
    pts = [
        (x + rx * math.cos(u) * ca - ry * math.sin(u) * sa, y + rx * math.cos(u) * sa + ry * math.sin(u) * ca)
        for u in (i / 12 * TAU for i in range(12))
    ]
    shape(c, pts, hx("#6f3b1e"))
    c.line(
        [(x - rx * 0.7 * ca, y - rx * 0.7 * sa), (x + rx * 0.7 * ca, y + rx * 0.7 * sa)],
        max(c.px, 1.8),
        hx("#d49a6a"),
    )


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    chug, tilt, lid_open, shift_x = 0.0, 0.0, 0.0, 0.0
    match s.kind:
        case "idle":
            if v > 0.35:
                chug = abs(math.sin(TAU * t * 2)) * (v - 0.35) * 9
                tilt = math.sin(TAU * t) * (v - 0.35) * 0.06
            else:
                tilt = -0.04 * (1 - v / 0.35)
        case "exercise":
            chug = abs(math.sin(TAU * t * 4)) * 10
            tilt = math.sin(TAU * t * 2) * 0.09
            lid_open = 0.18 + 0.12 * abs(math.sin(TAU * t * 4))
        case "celebrate":
            chug = abs(math.sin(TAU * t * 2)) * 8
            if tier == 1:
                tilt = 0.06 * math.sin(TAU * t * 2)
                lid_open = 0.42 + 0.14 * abs(math.sin(TAU * t * 2))
            elif tier in (2, 3):
                shift_x = 18.0
                tilt = -0.22 + 0.04 * math.sin(TAU * t * 2)
                lid_open = 0.18 + 0.08 * abs(math.sin(TAU * t * 2))
            else:
                chug = 4 + abs(math.sin(TAU * t * 2)) * 7
                tilt = 0.06 * math.sin(TAU * t * 2)
                lid_open = 0.32 + 0.08 * abs(math.sin(TAU * t * 2))
        case "react":
            pop = math.sin(math.pi * t)
            chug, lid_open = 12 * pop, 0.40 * pop

    px_c, by = CX + shift_x, G - chug
    ca, sa = math.cos(tilt), math.sin(tilt)

    def xf(dx: float, dy: float) -> tuple[float, float]:
        return (px_c + dx * ca - dy * sa, by + dx * sa + dy * ca)

    if tier >= 4:
        rcx, rcy, petals = px_c, G - 64, 16
        pts_outer = []
        for i in range(petals * 2):
            a = i / (petals * 2) * TAU + t * TAU / petals
            rad = 80 if i % 2 == 0 else 65
            pts_outer.append((rcx + rad * math.cos(a), rcy + rad * math.sin(a)))
        c.poly(pts_outer, Body(lum * 0.26))
        c.ellipse(rcx, rcy, 58, 58, Body(lum * 0.42))
        for i in range(8):
            ba = i / 8 * TAU - t * TAU / 4
            _coffee_bean(c, rcx + 75 * math.cos(ba), rcy + 64 * math.sin(ba), ba + 0.8, 0.95)

    shadow(c, px_c, G + 4, 48 * (1 - chug * 0.012), 7)
    c.ellipse(px_c, G + 1, 40, 5, hx("#2a2d3a"))
    if not asleep and v > 0.15:
        fl_col = GOLD if tier >= 3 else (hx("#4cc9f0") if v < 0.7 else hx("#ffb703"))
        for i in range(7):
            u = (i / 6 - 0.5) * 60
            fh = (5 + 9 * v + (4 if tier >= 3 else 0)) * (0.75 + 0.25 * math.sin(TAU * (t * 3 + i * 0.2)))
            c.poly([(px_c + u - 4, G), (px_c + u + 4, G), (px_c + u, G - fh)], fl_col)

    shape(c, [xf(34, -96), xf(60, -92), xf(64, -58), xf(52, -52), xf(53, -82), xf(32, -85)], hx("#2b262d"))

    shape(c, [xf(-36, -4), xf(-42, -42), xf(42, -42), xf(36, -4)], Body(lum * 0.68))
    c.poly([xf(-36, -4), xf(-42, -42), xf(-14, -46), xf(-12, -4)], Body(lum * 0.88))
    c.poly([xf(-12, -4), xf(-14, -46), xf(14, -46), xf(12, -4)], Body(lum * 0.76))
    c.poly([xf(12, -4), xf(14, -46), xf(42, -42), xf(36, -4)], Body(lum * 0.58))
    c.ellipse(*xf(25, -24), 4, 4, GOLD)

    shape(c, [xf(-28, -44), xf(28, -44), xf(28, -51), xf(-28, -51)], hx("#2b262d"))

    shape(c, [xf(-28, -50), xf(-48, -102), xf(-56, -110), xf(44, -104), xf(28, -50)], Body(lum * 0.70))
    c.poly([xf(-28, -50), xf(-48, -102), xf(-14, -104), xf(-11, -50)], Body(lum * 0.98))
    c.poly([xf(-11, -50), xf(-14, -104), xf(15, -104), xf(11, -50)], Body(lum * 0.84))
    c.poly([xf(11, -50), xf(15, -104), xf(44, -104), xf(28, -50)], Body(lum * 0.62))

    if lid_open > 0.05:
        cx0, cy0 = xf(0, -105)
        c.ellipse(cx0, cy0, 32, 7.5, hx("#5c2f16"))
        c.ellipse(cx0, cy0 - 2, 24, 5.5, hx("#dfa066"))
        if tier >= 1:
            for k, dx_b in enumerate((-11, 0, 11)):
                br = 4.5 + 2.5 * math.sin(TAU * (t * 2 + k / 3))
                c.ellipse(*xf(dx_b, -108), br, br * 0.8, GOLD if k == 1 else hx("#dfa066"))

    hx0, hy0 = xf(42, -104)
    lca, lsa = math.cos(tilt + lid_open), math.sin(tilt + lid_open)

    def lxf(dx: float, dy: float) -> tuple[float, float]:
        return (hx0 + dx * lca - dy * lsa, hy0 + dx * lsa + dy * lca)

    shape(c, [lxf(-88, 0), lxf(-68, -14), lxf(-16, -14), lxf(0, 0)], Body(lum * 0.9))
    shape(c, [lxf(-48, -14), lxf(-53, -25), lxf(-35, -25), lxf(-40, -14)], hx("#2b262d"))

    fx, fy = xf(-2, -77)
    blush(c, s, (fx - 22, fx + 22), fy + 8, 7, 4)
    eyes(c, s, fx, fy, 13, 6.5, Body(lum * 0.84))
    mouth(c, s, fx, fy + 11, 6.5)

    sx0, sy0 = xf(-54, -110)

    if tier in (2, 3):
        cup_x, cup_y = CX - 64, G + 1
        pour_pts = [
            (
                lerp(sx0, cup_x + 2, i / 12) + 2.0 * math.sin(TAU * (t * 3 - i / 12)) * (i / 12) * (1 - i / 12),
                lerp(sy0, cup_y - 24, i / 12) - 24 * (i / 12) * (1 - i / 12),
            )
            for i in range(13)
        ]
        c.line(pour_pts, 7.5, hx("#5c2f16"))
        c.line(pour_pts, 3.2, hx("#dfa066"))
        _demitasse(c, cup_x, cup_y, lum, t)
        for i in range(2):
            ph = (t + i * 0.5) % 1
            env = math.sin(math.pi * ph)
            c.ellipse(cup_x + 5 * math.sin(TAU * ph), cup_y - 34 - ph * 28, 6 * env, 5 * env, WHITE)
        if tier >= 3:
            for i in range(3):
                ph = (t + i / 3) % 1
                env = math.sin(math.pi * ph)
                hx_p = CX - 18 + 16 * math.sin(TAU * ph + i)
                heart(c, hx_p, by - 112 - ph * 28, 3.5 + 6.5 * env, WHITE if i % 2 == 0 else Body(lum))
    elif tier == 4:
        top_x, top_y = xf(-6, -110)
        for side in (-1, 1):
            arc = [
                (top_x + side * (8 + 52 * (i / 10)), top_y - 26 * math.sin(math.pi * i / 10) + 18 * (i / 10) ** 2)
                for i in range(11)
            ]
            c.line(arc, 6.5, hx("#5c2f16"))
            c.line(arc, 3.0, GOLD)
            c.ellipse(arc[-1][0], arc[-1][1], 5, 5, GOLD)
        for i in range(3):
            ph = (t + i / 3) % 1
            env = math.sin(math.pi * ph)
            heart(c, px_c + 9 * math.sin(TAU * ph + i), top_y - 8 - ph * 24, 4 + 7 * env, WHITE if i == 0 else GOLD)
    elif tier == 1:
        for i in range(3):
            ph = (t + i / 3) % 1
            env = math.sin(math.pi * ph)
            rx_p = sx0 - 4 - ph * 12 + 5 * math.sin(TAU * ph)
            ring = ring_poly(rx_p, sy0 - 6 - ph * 28, 5 + 8 * ph, 3.5 + 5 * ph, max(2.5, 4.2 * env), 18)
            c.poly(ring, WHITE if i % 2 == 0 else Body(lum))
    else:
        puffs = 0 if asleep else (5 if s.kind in ("exercise", "react") else int(v * 4))
        for i in range(puffs):
            ph = (t * (2 if s.kind == "exercise" else 1) + i / max(1, puffs)) % 1
            env = math.sin(math.pi * ph)
            px = sx0 - 6 - ph * 16 + math.sin(TAU * (ph + i * 0.3)) * 6
            pr = env * (6 + 5 * v)
            if pr > 1.2:
                c.ellipse(px, sy0 - 6 - ph * 42, pr, pr * 0.85, WHITE if ph < 0.5 else hx("#dce4f0"))

    if asleep:
        zzz(c, s, CX + 34, by - 108)
    elif s.kind == "react":
        env = math.sin(math.pi * t)
        heart(c, CX - 54, by - 116 - 16 * t, 4 + 6 * env)
        heart(c, CX + 46, by - 112 - 14 * t, 3 + 5 * env)
