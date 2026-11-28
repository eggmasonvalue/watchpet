"""Mochi: a squishy daifuku wagashi spirit. Energy shows as posture (pancake -> plump -> bouncy) and face."""

import math

from ..canvas import TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import (
    BLUSH,
    GOLD,
    INK,
    WHITE,
    blush,
    body_lum,
    eyes,
    glints,
    glow,
    heart,
    mouth,
    ring_poly,
    shadow,
    shape,
    sparkle,
    zzz,
)

NAME = "mochi"
PALETTE = [
    ("#ff5478", "#ffd166"),  # Ichigo daifuku strawberry + yuzu gold
    ("#34d399", "#fbcfe8"),  # Uji matcha + sakura petal
    ("#fbbf24", "#fb7185"),  # Yuzu honey + ume coral
    ("#38bdf8", "#a5f3fc"),  # Ramune soda sky blue
    ("#9b6bff", "#f9a8d4"),  # Ube / murasaki-imo purple yam
    ("#ff8552", "#fde047"),  # Mikan persimmon-tangerine
    ("#ff7aa2", "#a7f3d0"),  # Hanami sakuramochi pink + young leaf
    ("#2dd4bf", "#fde68a"),  # Kissaten melon-float + cream
]

U, CX, BASE = 70.0, 228.0, 316.0


def _daifuku_pts(
    cx: float, base_y: float, rx: float, ry: float, flat: float, cheek: float = 0.17, n: int = 40
) -> list[tuple[float, float]]:
    """Gravity-settled daifuku rice-cake contour: plump lower cheeks and cushioned ground contact."""
    cy = base_y - ry * (1.0 - 0.14 * flat)
    pts = []
    for i in range(n):
        a = i / n * TAU
        cs, sn = math.cos(a), math.sin(a)
        w_k = 1.0 + cheek * max(0.0, sn + 0.30) * (1.0 - 0.38 * max(0.0, sn))
        sn_eff = sn - 0.14 * flat * (sn**3) if sn > 0 else sn
        pts.append((cx + cs * rx * w_k, cy + sn_eff * ry))
    return pts


def _pose(s: State) -> tuple[float, float, float, float]:
    """(width, height, hop, flat_cushion) in body units."""
    t, e = s.t, s.energy
    breathe = math.sin(TAU * t)
    match s.kind:
        case "asleep" | "ambient":
            return 1.24 * (1 - 0.015 * breathe), 0.68 * (1 + 0.04 * breathe), 0.0, 1.0
        case "exercise":
            hop = abs(math.sin(TAU * t * 2))
            land = max(0.0, 0.28 - hop) / 0.28
            return 1.0 + 0.13 * land, 0.98 - 0.14 * land, hop * 0.34, land
        case "celebrate":
            hop = abs(math.sin(TAU * t * 2))
            land = max(0.0, 0.26 - hop) / 0.26
            amp = 0.24 + 0.04 * min(s.tier, 3)
            return 1.0 + 0.11 * land, 1.0 - 0.11 * land, hop * amp, land
        case "react":
            wob = math.sin(math.pi * t * 3) * math.exp(-3.0 * t)
            hop = 0.34 * max(0.0, math.sin(math.pi * min(1.0, t * 2)))
            return 1.0 + 0.24 * wob, 1.0 - 0.21 * wob, hop, max(0.0, 1.0 - hop * 3.0)
        case _:
            hop = max(0.0, breathe) * max(0.0, e - 0.55) * 0.52
            flat = max(0.0, 1.0 - e * 0.45 - hop * 2.2)
            return lerp(1.20, 0.97, e) * (1 - 0.02 * breathe), lerp(0.74, 1.0, e) * (1 + 0.035 * breathe), hop, flat


def _hachimaki(c: Canvas, cx: float, crown_y: float, rx: float, ry: float, t: float) -> None:
    """Curved Japanese headband with front knot and fluttering phase-lagged tails."""
    crimson = hx("#ef233c")
    y0 = crown_y + ry * 0.50
    band = [(cx + rx * (-0.90 + 1.80 * i / 12), y0 - ry * 0.10 * math.sin(math.pi * i / 12)) for i in range(13)]
    c.line(band, 8.5, crimson)
    tx, ty = band[-1]
    flap = math.sin(TAU * t * 2 - 0.8)
    c.line([(tx, ty), (tx + 14, ty - 7 + 5 * flap), (tx + 24, ty - 4 + 8 * flap)], 5.0, crimson)
    c.line([(tx, ty + 2), (tx + 15, ty + 6 + 4 * flap), (tx + 25, ty + 11 + 7 * flap)], 5.0, crimson)
    # Crisp central white-and-crimson twist knot pad
    c.ellipse(cx, y0 - ry * 0.10, 7.5, 5.5, WHITE)
    c.ellipse(cx, y0 - ry * 0.10, 4.2, 3.2, crimson)


def _sweat_drops(c: Canvas, cx: float, crown_y: float, rx: float, t: float) -> None:
    col = hx("#7dd3fc")
    for side, off in ((-1, 0.0), (1, 0.5)):
        ph = (t * 2 + off) % 1.0
        env = math.sin(math.pi * ph)
        if env > 0.15:
            x = cx + side * (rx * 0.92 + 16 * ph)
            y = crown_y + 24 - 14 * math.sin(math.pi * ph) + 18 * ph
            r = 4.5 * env
            c.ellipse(x, y, r, r, col)
            c.poly([(x - r, y - 1), (x + r, y - 1), (x - side * 2, y - r * 2.5)], col)


def _mini_mochi(c: Canvas, cx: float, base_y: float, r: float, t: float, phase: float, lum: float) -> None:
    hop = max(0.0, math.sin(TAU * (t * 2 + phase)))
    flat = 1.0 - hop
    rx, ry = r * (1.10 - 0.14 * hop), r * (0.82 + 0.22 * hop)
    b_y = base_y - hop * 18
    shadow(c, cx, base_y + 3, rx * (1.0 - 0.35 * hop), 4.5)
    shape(c, _daifuku_pts(cx, b_y, rx, ry, flat), Body(lum * 0.74))
    c.poly(
        _daifuku_pts(cx - rx * 0.05, b_y - ry * 0.08, rx * 0.91, ry * 0.88, flat),
        Body(lum),
    )
    cy = b_y - ry * (1.0 - 0.14 * flat)
    c.ellipse(cx - rx * 0.38, cy - ry * 0.45, rx * 0.18, ry * 0.11, WHITE)
    for sx in (-1, 1):
        ex = cx + sx * rx * 0.34
        c.line([(ex - 3.5, cy + 2), (ex, cy - 2.2), (ex + 3.5, cy + 2)], max(c.px, 2.0), INK)


def _sakura_blossom(c: Canvas, x: float, y: float, r: float, rot: float, col: Color) -> None:
    if r <= 1.2:
        return
    if r < 4.5:
        c.ellipse(x, y, r, r * 0.72, col)
        return
    for k in range(5):
        a = rot + k / 5 * TAU
        c.ellipse(x + math.cos(a) * r * 0.55, y + math.sin(a) * r * 0.55, r * 0.46, r * 0.46, col)
    c.ellipse(x, y, r * 0.24, r * 0.24, GOLD)


def _chochin_lantern(c: Canvas, cx: float, cy: float, t: float, phase: float) -> None:
    sway = 5.5 * math.sin(TAU * t + phase)
    lx = cx + sway
    glow(c, lx, cy, 15, 19, 0.55 + 0.2 * math.sin(TAU * t * 2 + phase))
    c.line([(cx, cy - 26), (lx, cy - 18)], max(c.px, 2.2), INK)
    shape(
        c,
        [(lx - 14, cy), (lx - 10, cy - 17), (lx + 10, cy - 17), (lx + 14, cy), (lx + 10, cy + 17), (lx - 10, cy + 17)],
        hx("#ff5478"),
    )
    c.ellipse(lx, cy, 8.5, 12.5, GOLD)
    c.line([(lx - 12, cy - 6), (lx + 12, cy - 6)], max(c.px, 1.6), hx("#d9385a"))
    c.line([(lx - 12, cy + 6), (lx + 12, cy + 6)], max(c.px, 1.6), hx("#d9385a"))
    c.line([(lx - 7, cy - 18), (lx + 7, cy - 18)], max(c.px, 3.2), INK)
    c.line([(lx - 7, cy + 18), (lx + 7, cy + 18)], max(c.px, 3.2), INK)
    c.line([(lx, cy + 19), (lx + sway * 0.35, cy + 28)], max(c.px, 2.5), GOLD)


def _daidai_crown(c: Canvas, cx: float, crown_y: float, t: float) -> None:
    """Lucky Kagami-mochi mikan tangerine + emerald leaf perched atop Mochi's head."""
    bob = 2.5 * abs(math.sin(TAU * t * 2 - 0.35))
    ty = crown_y - 9 - bob
    # Emerald leaf tucked behind stem
    leaf = [(cx + 2, ty - 9), (cx + 15, ty - 16), (cx + 21, ty - 9), (cx + 10, ty - 5)]
    shape(c, leaf, hx("#10b981"))
    # Plump mikan citrus
    if c.outline:
        c.ellipse(cx, ty, 15 + c.stroke, 11.5 + c.stroke, INK)
    c.ellipse(cx, ty, 15, 11.5, hx("#ff7a1a"))
    c.ellipse(cx - 2, ty - 1.5, 12, 9, hx("#ff9f1c"))
    c.ellipse(cx - 5.5, ty - 4.5, 3.8, 2.4, WHITE)


def draw(c: Canvas, s: State) -> None:
    w, h, hop, flat = _pose(s)
    rx, ry = U * w, U * h
    b_y = BASE - hop * U
    cy = b_y - ry * (1.0 - 0.14 * flat)
    crown_y = cy - ry
    e, t = s.energy, s.t
    lum = body_lum(s)
    body, shade = Body(lum), Body(lum * 0.72)

    if s.kind == "celebrate" and s.tier >= 4:
        glow(c, CX, cy, 52.0, 44.0, 0.72 + 0.25 * math.sin(TAU * t * 2))

    # Ground shadow + celebratory landing ripple
    shadow(c, CX, BASE + 5, rx * 0.88 * (1 - hop * 0.45), 7.5)
    if s.kind == "celebrate" and flat > 0.25:
        c.poly(ring_poly(CX, BASE + 5, rx * (0.95 + 0.25 * (1 - flat)), 8.5, 2.8), Body(0.48 * flat))

    # Cheer 2+: Flanking mini-mochi dango friends in a 3-beat wave
    if s.kind == "celebrate" and s.tier >= 2:
        _mini_mochi(c, CX - 94, BASE + 2, 20.5, t, -0.22, 0.90)
        _mini_mochi(c, CX + 94, BASE + 2, 20.5, t, 0.22, 0.84)

    # Cheer 4: Flanking festival chochin paper lanterns
    if s.kind == "celebrate" and s.tier >= 4:
        _chochin_lantern(c, 130.0, 178.0, t, 0.0)
        _chochin_lantern(c, 326.0, 178.0, t, 2.4)

    # Main sculpted daifuku body: shade silhouette -> plump lit interior -> katakuriko rice-starch sheen
    shape(c, _daifuku_pts(CX, b_y, rx, ry, flat), shade)
    c.poly(_daifuku_pts(CX - rx * 0.06, b_y - ry * 0.08, rx * 0.92, ry * 0.90, flat), body)
    c.ellipse(CX - rx * 0.42, cy - ry * 0.48, rx * 0.17, ry * 0.10, WHITE)
    c.ellipse(CX - rx * 0.22, cy - ry * 0.62, rx * 0.06, ry * 0.04, WHITE)

    ey = cy + ry * 0.02
    blush(c, s, (CX - rx * 0.56, CX + rx * 0.56), ey + 15)
    eyes(c, s, CX, ey, rx * 0.36, 8.8, body)
    mouth(c, s, CX, ey + 16, 8.8)

    match s.kind:
        case "asleep" | "ambient":
            if s.kind == "asleep":
                # Cozy breathing hana-chochin sleep bubble + zzz
                bub = 9.0 + 3.5 * (0.5 + 0.5 * math.sin(TAU * t))
                bx, by = CX - rx * 0.52, ey + 2
                c.ellipse(bx, by, bub, bub, Body(lum * 0.95))
                c.ellipse(bx - bub * 0.32, by - bub * 0.32, bub * 0.28, bub * 0.28, WHITE)
            zzz(c, s, CX + rx * 0.72, crown_y - 2)
        case "exercise":
            _hachimaki(c, CX, crown_y, rx, ry, t)
            _sweat_drops(c, CX, crown_y, rx, t)
        case "celebrate":
            # Tier 1+: Joyful heart & sparkle puffs synced to bounce
            for i, (sx, off) in enumerate(((-1, 0.0), (1, 0.5))):
                ph = (t * 2 + off) % 1.0
                env = math.sin(math.pi * ph)
                if env > 0.12:
                    px = CX + sx * (rx * 0.85 + 18 * ph)
                    py = crown_y + 18 - 34 * ph
                    if i % 2 == 0:
                        heart(c, px, py, 7.5 * env, BLUSH)
                    else:
                        sparkle(c, px, py, 8.5 * env, GOLD)
            # Tier 3+: Swirling Hanami sakura blossom breeze
            if s.tier >= 3:
                n_petals = 7 if s.tier == 3 else 10
                for k in range(n_petals):
                    ph = (t + k / n_petals) % 1.0
                    env = math.sin(math.pi * ph)
                    ang = ph * TAU + k * 1.15
                    rad_x = 88 + 22 * math.sin(TAU * ph + k)
                    rad_y = 54 + 14 * math.cos(TAU * ph + k)
                    px = CX + rad_x * math.cos(ang)
                    py = 228 + rad_y * math.sin(ang)
                    col: Color = GOLD if (s.tier >= 4 and k % 3 == 0) else (WHITE if k % 4 == 1 else hx("#ff8fab"))
                    _sakura_blossom(c, px, py, (4.2 + 3.2 * (k % 2)) * env, ang * 2, col)
            # Tier 4: Lucky Kagami-mochi daidai citrus crown
            if s.tier >= 4:
                _daidai_crown(c, CX, crown_y, t)
        case "react":
            for i, dx in enumerate((-0.92, 0.96)):
                ph = min(1.0, max(0.0, t * 1.35 - i * 0.15))
                env = math.sin(math.pi * ph)
                if env > 0.1:
                    heart(c, CX + rx * dx, crown_y + 12 - ph * 42, (6.5 + 3.5 * ph) * env)
        case "idle" if e > 0.7:
            glints(c, s, CX, cy, rx, ry)
