"""Bonsai: a miniature tree in a ceramic pot. Energy shows as canopy fullness, sway and sakura bloom."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, glow, mouth, shadow, shape, vigor, zzz

NAME = "bonsai"
PALETTE = [
    ("#22c55e", "#86efac"),  # Midsummer shinryoku pine green
    ("#ff6b9d", "#fde68a"),  # Somei-Yoshino sakura canopy
    ("#ef233c", "#fb923c"),  # Autumn momiji maple crimson
    ("#eab308", "#fef08a"),  # Golden icho ginkgo canopy
    ("#10b981", "#6ee7b7"),  # Kokedera moss-garden jade
    ("#f97316", "#fde047"),  # Late-October persimmon blaze
    ("#a855f7", "#f5d0fe"),  # Spring fuji wisteria cascade
    ("#38bdf8", "#e0f2fe"),  # First-frost rime-ice blue pine
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def _blossom(c: Canvas, x: float, y: float, r: float = 5.5) -> None:
    for k in range(5):
        a = k / 5 * TAU - math.pi / 2
        c.ellipse(x + r * 0.58 * math.cos(a), y + r * 0.58 * math.sin(a), r * 0.48, r * 0.48, hx("#ff8fab"))
    c.ellipse(x, y, r * 0.36, r * 0.36, GOLD)


def _butterfly(c: Canvas, x: float, y: float, flap: float, col: Color) -> None:
    w = 3.5 + 4.5 * abs(flap)
    c.ellipse(x - w * 0.65, y - 2, w * 0.65, 4.5, col)
    c.ellipse(x + w * 0.65, y - 2, w * 0.65, 4.5, col)
    c.ellipse(x, y, 1.8, 4.0, WHITE)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0
    by = G + 2

    if asleep:
        sway = 0.0
    elif s.kind == "exercise":
        sway = 12 * math.sin(TAU * t * 2)
    else:
        sway = lerp(1.5, 6.0, v) * math.sin(TAU * t)
    if tier > 0:
        sway = 5.5 * math.sin(TAU * t)
    elif s.kind == "react":
        sway = 14 * math.sin(math.pi * t * 3) * (1 - t)

    if tier >= 3:
        mx, my, mr = CX + 30, by - 112, 22.0
        glow(c, mx, my, mr + 4, mr + 4, 0.95)
        c.ellipse(mx, my, mr + 3.5, mr + 3.5, Body(lum * 0.45))
        c.ellipse(mx, my, mr, mr, GOLD)
        c.ellipse(mx - 3, my - 3, mr * 0.82, mr * 0.82, hx("#fff3c4"))

    if tier >= 4:
        for h_i in (0, 1):
            back_pts = [
                (
                    CX + (68 - h_i * 12) * math.cos(math.pi + k / 12 * math.pi + TAU * t),
                    by - 64 - h_i * 28 + 16 * math.sin(math.pi + k / 12 * math.pi + TAU * t),
                )
                for k in range(13)
            ]
            c.line(back_pts, 5.0, hx("#ff8fab") if h_i == 0 else Body(lum * 0.72))

    shadow(c, CX, by + 4, 54, 7)

    for side in (-1, 1):
        c.ellipse(CX + side * 34, by + 1, 8, 4, hx("#272430"))
    shape(c, [(CX - 46, by), (CX - 54, by - 24), (CX + 54, by - 24), (CX + 46, by)], hx("#353242"))
    shape(c, [(CX - 57, by - 22), (CX - 57, by - 29), (CX + 57, by - 29), (CX + 57, by - 22)], hx("#484459"))

    c.ellipse(CX, by - 29, 44, 7, Body(lum * 0.58))
    trunk = [
        (CX - 16, by - 28),
        (CX - 10, by - 58),
        (CX - 28 + sway * 0.3, by - 82),
        (CX - 18 + sway * 0.4, by - 88),
        (CX - 2 + sway * 0.3, by - 68),
        (CX + 6 + sway * 0.6, by - 104),
        (CX + 16 + sway * 0.6, by - 102),
        (CX + 12 + sway * 0.2, by - 62),
        (CX + 28 + sway * 0.4, by - 76),
        (CX + 34 + sway * 0.4, by - 70),
        (CX + 14, by - 48),
        (CX + 18, by - 28),
    ]
    shape(c, trunk, hx("#6b4634"))

    pad_k = 0.62 if asleep else (1.12 if tier > 0 else lerp(0.65, 1.08, v))
    droop = 8 if asleep else (-5 if tier > 0 else lerp(7, -4, v))
    pads = [
        (CX - 30 + sway * 0.5, by - 86 + droop, 28 * pad_k, 16 * pad_k, 0.76),
        (CX + 32 + sway * 0.6, by - 76 + droop, 26 * pad_k, 15 * pad_k, 0.72),
        (CX + 4 + sway * 0.8, by - 112 + droop, 36 * pad_k, 21 * pad_k, 0.96),
    ]
    for px0, py0, prx, pry, shade_k in pads:
        if c.outline:
            c.ellipse(px0, py0, prx + c.stroke, pry + c.stroke, INK)
        c.ellipse(px0, py0 + 2, prx, pry, Body(lum * shade_k * 0.78))
        c.ellipse(px0 - 2, py0 - 2, prx * 0.9, pry * 0.86, Body(lum * shade_k))
        if tier >= 3:
            c.ellipse(px0 + prx * 0.32, py0 - pry * 0.35, prx * 0.42, pry * 0.32, Body(min(1.0, lum * 1.15)))

    if tier >= 1:
        pts_b = [(-36, -88), (-18, -82), (24, -78), (40, -72), (-14, -116), (6, -122), (22, -110), (-2, -102)]
        for bx, by_off in pts_b:
            _blossom(c, CX + bx + sway * 0.65, by + by_off + droop, 6.2)
    elif s.kind == "idle" and v > 0.72:
        for bx, by_off in ((-28, -90), (28, -80), (4, -114)):
            _blossom(c, CX + bx + sway * 0.6, by + by_off + droop, 5.0)

    fy = by - 13
    blush(c, s, (CX - 22, CX + 22), fy + 4, 6, 3)
    eyes(c, s, CX, fy - 1, 13, 5.2, hx("#353242"))
    mouth(c, s, CX, fy + 7, 5.2)

    if tier >= 2:
        for b_i, (ox, oy, dir_k) in enumerate(((-54, -98, 1), (56, -92, -1))):
            bx0 = CX + ox + 12 * math.sin(TAU * t + b_i * 1.7)
            by0 = by + oy + 10 * math.sin(TAU * t * 2 + b_i)
            _butterfly(c, bx0, by0, math.sin(TAU * t * 4 + dir_k), GOLD if b_i == 0 else hx("#ff8fab"))

    if tier >= 4:
        for h_i in (0, 1):
            front_pts = [
                (
                    CX + (68 - h_i * 12) * math.cos(k / 12 * math.pi + TAU * t),
                    by - 64 - h_i * 28 + 16 * math.sin(k / 12 * math.pi + TAU * t),
                )
                for k in range(13)
            ]
            c.line(front_pts, 5.5, hx("#ff8fab") if h_i == 0 else GOLD)
        for w_i in range(4):
            ph = (t + w_i / 4) % 1
            env = math.sin(math.pi * ph)
            wx = CX + (-48 + w_i * 32) + 8 * math.sin(TAU * ph + w_i)
            c.ellipse(wx, by - 34 - ph * 88, 4.5 * env + 1, 4.5 * env + 1, WHITE if w_i % 2 == 0 else GOLD)

    drift_n = {"exercise": 5, "celebrate": 4, "react": 5}.get(s.kind, 2 if v > 0.75 and not asleep else 0)
    for i in range(drift_n):
        ph = (t + i / max(1, drift_n)) % 1
        env = math.sin(math.pi * ph)
        dx = CX + (-38 + i * 22) + (28 * ph if s.kind == "exercise" else 14 * math.sin(TAU * ph + i))
        if env > 0.15:
            c.ellipse(dx, by - 112 + ph * 76, 5.2 * env, 3.2 * env, hx("#ff8fab") if tier > 0 else Body(lum))

    if asleep:
        zzz(c, s, CX + 30, by - 110)
