"""Tempo: a mechanical pyramid metronome. Energy shows as sliding brass weight height and pendulum BPM."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp
from ..parts import GOLD, WHITE, blush, body_lum, eyes, mouth, note, ring_poly, shadow, shape, vigor, zzz

NAME = "tempo"
PALETTE = [
    ("#d97736", "#ffd166"),  # Satin mahogany + polished brass
    ("#ef233c", "#ffd166"),  # Concert lacquer crimson + gold
    ("#10b981", "#fde68a"),  # Conservatory emerald + brass
    ("#3b82f6", "#bae6fd"),  # Blue Note jazz cobalt
    ("#e2e8f0", "#f59e0b"),  # Bauhaus ivory lacquer + brass weight
    ("#eab308", "#fed7aa"),  # Honey maple wood
    ("#8b5cf6", "#f5d0fe"),  # Nocturne plum lacquer
    ("#ff6b4a", "#fde047"),  # Sunburst studio vermilion
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def _brass_bell(c: Canvas, x: float, y: float, side: int, ring_k: float) -> None:
    """Side-mounted mechanical accent bell."""
    c.line([(x - side * 8, y), (x + side * 3, y)], 4, hx("#7c7487"))
    wig = side * 3.0 * ring_k
    c.ellipse(x + side * 6 + wig, y, 9, 11, GOLD)
    c.ellipse(x + side * 4 + wig, y - 3, 4, 5, WHITE)
    if ring_k > 0.25:
        for k in (1, 2):
            rad = 13 + k * 6 * ring_k
            pts = [
                (x + side * 6 + side * rad * math.cos(a), y + rad * math.sin(a))
                for a in ((-0.55 + 1.1 * i / 8) for i in range(9))
            ]
            c.line(pts, 2.5, WHITE if k == 1 else GOLD)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    hop = 0.0
    if tier > 0:
        hop = abs(math.sin(TAU * t * 2)) * (5 + 2 * tier)
    elif s.kind == "react":
        hop = 12 * math.sin(math.pi * t)

    by = G - hop
    shadow(c, CX, G + 5, 58 * (1 - hop * 0.01), 7)

    if tier >= 4:
        for i in range(-4, 5):
            bx = CX + i * 19
            wave = 0.55 + 0.45 * math.cos(TAU * (t * 2 - abs(i) * 0.14))
            bh = (118 - abs(i) * 11) * wave
            col = GOLD if abs(i) % 2 == 1 else Body(lum * 0.48)
            c.poly([(bx - 6, by - 14), (bx + 6, by - 14), (bx + 6, by - 14 - bh), (bx - 6, by - 14 - bh)], col)

    if tier >= 3:
        for k in range(3):
            ph = (t * 2 + k / 3) % 1
            env = math.sin(math.pi * ph)
            col = GOLD if k == 0 else Body(lum * (0.4 + 0.45 * env))
            c.poly(ring_poly(CX, by - 70, 34 + 58 * ph, 26 + 44 * ph, max(2.2, 5.0 * env), 28), col)

    if tier >= 2:
        for line_i, dy_s in enumerate((-10, 0, 10)):
            pts = [
                (CX + (j / 10 - 1) * 94, by - 76 + dy_s + 16 * math.sin(math.pi * (j / 10 - 1) + TAU * t))
                for j in range(21)
            ]
            c.line(pts, 3.5 if line_i == 1 else 2.2, GOLD if line_i == 1 else Body(lum * 0.78))

    ang, w_frac = 0.0, 0.5
    if not asleep:
        match s.kind:
            case "exercise":
                ang, w_frac = 0.56 * math.sin(TAU * t * 3), 0.32
            case "celebrate":
                ang, w_frac = 0.60 * math.sin(TAU * t * 2), 0.35
            case "react":
                ang, w_frac = 0.68 * math.sin(TAU * t * 2) * (1 - 0.35 * t), 0.42
            case _:
                amp = lerp(0.10, 0.50, v)
                bias = lerp(0.28, 0.0, min(1.0, v * 1.6))
                ang = bias + amp * math.sin(TAU * t * (1 if v < 0.6 else 2))
                w_frac = lerp(0.82, 0.38, v)

    if tier >= 1:
        _brass_bell(c, CX + 40, by - 88, 1, max(0.0, math.sin(TAU * t * 2)))
    if tier >= 4:
        _brass_bell(c, CX - 40, by - 88, -1, max(0.0, -math.sin(TAU * t * 2)))

    for side in (-1, 1):
        c.ellipse(CX + side * 40, by + 1, 9, 5, hx("#2a242b"))

    shape(c, [(CX - 54, by), (CX - 22, by - 134), (CX + 22, by - 134), (CX + 54, by)], Body(lum * 0.68))
    c.poly([(CX - 52, by - 2), (CX - 21, by - 132), (CX + 8, by - 132), (CX + 32, by - 2)], Body(lum * 0.95))

    if asleep:
        c.poly([(CX - 34, by - 16), (CX - 14, by - 122), (CX + 14, by - 122), (CX + 34, by - 16)], Body(lum * 0.80))
        c.ellipse(CX, by - 114, 5, 5, GOLD)
        eyes(c, s, CX, by - 54, 14, 6.5, Body(lum * 0.80))
        mouth(c, s, CX, by - 42, 6)
        zzz(c, s, CX + 30, by - 108)
        return

    c.poly([(CX - 25, by - 38), (CX - 11, by - 122), (CX + 11, by - 122), (CX + 25, by - 38)], hx("#23202b"))
    for k in range(6):
        ty = by - 50 - k * 12
        c.line([(CX - 5, ty), (CX + 5, ty)], 2, hx("#7c7487"))

    px0, py0, rod_len = CX, by - 36, 104.0
    rx1, ry1 = px0 + rod_len * math.sin(ang), py0 - rod_len * math.cos(ang)
    c.line([(px0, py0), (rx1, ry1)], 3.5, hx("#d8dee9"))

    wx, wy = px0 + rod_len * w_frac * math.sin(ang), py0 - rod_len * w_frac * math.cos(ang)
    nx, ny = math.cos(ang), math.sin(ang)
    ux, uy = math.sin(ang), -math.cos(ang)
    shape(
        c,
        [
            (wx - nx * 10 - ux * 8, wy - ny * 10 - uy * 8),
            (wx + nx * 10 - ux * 8, wy + ny * 10 - uy * 8),
            (wx + nx * 7 + ux * 8, wy + ny * 7 + uy * 8),
            (wx - nx * 7 + ux * 8, wy - ny * 7 + uy * 8),
        ],
        GOLD,
    )

    shape(c, [(CX - 48, by - 2), (CX - 37, by - 42), (CX + 37, by - 42), (CX + 48, by - 2)], Body(lum * 0.88))
    c.line([(CX + 46, by - 18), (CX + 57, by - 18)], 4, GOLD)
    c.ellipse(CX + 58, by - 18, 4, 7, GOLD)

    fy = by - 23
    blush(c, s, (CX - 22, CX + 22), fy + 6, 7, 3.5)
    eyes(c, s, CX, fy, 13, 6, Body(lum * 0.88))
    mouth(c, s, CX, fy + 10, 6)

    if tier >= 1:
        n_notes = 2 + tier
        for i in range(n_notes):
            ph = (t + i / n_notes) % 1
            env = math.sin(math.pi * ph)
            side = 1 if (tier == 1 or i % 2 == 0) else -1
            nx0 = CX + side * (48 + 38 * ph)
            ny0 = by - 68 - 54 * ph + 6 * math.sin(TAU * ph * 2)
            note(c, nx0, ny0, 0.55 + 0.55 * env, GOLD if i % 2 == 0 else WHITE)
    else:
        notes_n = {"exercise": 3, "react": 3}.get(s.kind, 2 if v > 0.65 else 0)
        for i in range(notes_n):
            ph = (t + i / max(1, notes_n)) % 1
            env = math.sin(math.pi * ph)
            side = -1 if i % 2 == 0 else 1
            col = GOLD if i % 2 == 0 else hx("#ff8fab")
            note(c, CX + side * (46 + ph * 26), by - 74 - ph * 46, 0.5 + 0.55 * env, col)
