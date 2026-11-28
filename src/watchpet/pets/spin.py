"""Spin: a vinyl turntable plinth. Energy shows as platter RPM, tonearm track position and beat bounce."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, mouth, note, ring_poly, shadow, shape, sparkle, vigor, zzz

NAME = "spin"
PALETTE = [
    ("#ef233c", "#ffd166"),  # 180g translucent ruby pressing + gold label
    ("#2ec4ff", "#f472b6"),  # City-pop electric blue + neon pink
    ("#eab308", "#ef4444"),  # Sun Records amber-gold wax
    ("#10b981", "#a3e635"),  # Acid-jazz emerald vinyl
    ("#9b6bff", "#22d3ee"),  # Synthwave purple wax + cyan strobe
    ("#ff6b2b", "#fde047"),  # 70s funk sunset-orange pressing
    ("#ff4d94", "#fde68a"),  # Shibuya-kei hot-pink 12-inch
    ("#dce3ee", "#2ec4ff"),  # SL-1200 brushed aluminium + strobe blue
]

CX, G = ANCHOR[0], ANCHOR[1] + 56


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    beat = 0.0
    if s.kind in ("exercise", "celebrate"):
        beat = abs(math.sin(TAU * t * 2)) * 8
    elif s.kind == "idle" and v > 0.5:
        beat = abs(math.sin(TAU * t)) * (v - 0.5) * 8
    elif s.kind == "react":
        beat = 10 * math.sin(math.pi * t)

    by = G - beat

    if tier >= 3:
        for k in range(2):
            ph = (t * 2 + k * 0.5) % 1
            env = math.sin(math.pi * ph)
            c.poly(ring_poly(CX, G + 2, 58 + 34 * ph, 8 + 7 * ph, max(2.0, 4.0 * env), 24), Body(lum * 0.6))
        for side in (-1, 1):
            sw = 0.35 * math.sin(TAU * t * 2 + (0 if side == -1 else 1.2))
            bx0, by0 = CX + side * 44, by - 96
            tx1, ty1 = CX - side * 58 + 46 * sw, G - 154
            c.poly([(bx0, by0), (tx1 - 14, ty1), (tx1 + 14, ty1)], Body(lum * 0.32))
            c.line([(bx0, by0), (tx1, ty1)], 2.8, GOLD if side == 1 else WHITE)

    if tier >= 2:
        for b_i in range(-3, 4):
            bx = CX + b_i * 17
            bh = 18 + 36 * (0.5 + 0.5 * math.sin(TAU * (t * 2 + b_i * 0.21)))
            y_base = by - 102
            c.poly([(bx - 6, y_base), (bx + 6, y_base), (bx + 6, y_base - bh), (bx - 6, y_base - bh)], Body(lum * 0.78))
            py_cap = y_base - bh - 5
            c.poly([(bx - 6, py_cap), (bx + 6, py_cap), (bx + 6, py_cap - 3.5), (bx - 6, py_cap - 3.5)], GOLD)

    shadow(c, CX, G + 4, 66 * (1 - beat * 0.01), 7)

    shape(c, [(CX - 66, by), (CX - 66, by - 22), (CX + 66, by - 22), (CX + 66, by)], Body(lum * 0.65))
    shape(c, [(CX - 66, by - 22), (CX - 50, by - 102), (CX + 54, by - 102), (CX + 66, by - 22)], Body(lum * 0.92))

    px, py, prx, pry = CX - 8, by - 62, 44.0, 31.0
    c.ellipse(px, py + 3, prx + 2, pry + 2, GOLD if tier >= 1 else hx("#d8dee9"))
    c.ellipse(px, py, prx, pry, hx("#1d1c24"))

    if not asleep:
        rpm = 3 if s.kind == "exercise" else (2 if v > 0.55 or tier > 0 else 1)
        rot = TAU * t * rpm + (0.6 * math.sin(TAU * t * 3) if s.kind == "react" else 0.0)
        groove_col = Body(lum * 0.75) if tier >= 1 else hx("#4f4d63")
        for base_a in (0.0, math.pi):
            pts = [
                (
                    px + prx * 0.76 * math.cos(rot + base_a + k * 0.12),
                    py + pry * 0.76 * math.sin(rot + base_a + k * 0.12),
                )
                for k in range(-3, 4)
            ]
            c.line(pts, 2.8 if tier >= 1 else 2.5, groove_col)
        if tier >= 1:
            for d_i in range(12):
                da = d_i / 12 * TAU + TAU * t
                if math.sin(da) > -0.2:
                    c.ellipse(px + (prx + 1) * math.cos(da), py + 2 + (pry + 1) * math.sin(da), 2.2, 1.8, GOLD)

    c.ellipse(px, py, 16, 11.5, GOLD if tier >= 4 else Body(lum))
    c.ellipse(px, py, 3, 2.2, WHITE)

    ax0, ay0 = CX + 44, by - 88
    c.ellipse(ax0, ay0, 7, 5, hx("#3a3846"))
    if asleep:
        ax1, ay1 = ax0 + 3, by - 36
    else:
        groove = lerp(0.92, 0.52, v)
        ax1, ay1 = px + prx * groove * 0.78, py + pry * 0.42
    c.line([(ax0, ay0), (ax1, ay1)], 3.5, hx("#d8dee9"))
    c.ellipse(ax1, ay1, 4.5, 3.5, GOLD)

    c.ellipse(CX - 52, by - 30, 3.5, 2.5, hx("#555368") if asleep else hx("#2ecc71"))

    fy = by - 11
    blush(c, s, (CX - 24, CX + 24), fy + 4, 6.5, 3)
    eyes(c, s, CX, fy - 1, 14, 5.5, Body(lum * 0.65))
    mouth(c, s, CX, fy + 7, 5.5)

    if tier == 1:
        for k in range(3):
            ph = (t * 2 + k / 3) % 1
            env = math.sin(math.pi * ph)
            wy, w_span = by - 98 - ph * 42, 22 + 26 * ph
            pts = [(px + w_span * (j / 4 - 1), wy - 8 * math.cos((j / 4 - 1) * 1.3)) for j in range(9)]
            c.line(pts, max(2.0, 4.0 * env), GOLD if k == 0 else Body(lum))

    if tier >= 4:
        db_x, db_y, db_r = CX, G - 132, 16.0
        c.line([(db_x, db_y - db_r - 8), (db_x, db_y - db_r)], 2.5, hx("#d8dee9"))
        if c.outline:
            c.ellipse(db_x, db_y, db_r + c.stroke, db_r + c.stroke, INK)
        c.ellipse(db_x, db_y, db_r, db_r, hx("#9fa8bb"))
        for row_y in (-9, -3, 3, 9):
            w_row = math.sqrt(max(0.0, db_r * db_r - row_y * row_y))
            for m_i in range(4):
                u = ((m_i / 4 + t * 2) % 1) * 2 - 1
                col_tile = WHITE if (m_i + int(row_y)) % 2 == 0 else GOLD
                c.ellipse(db_x + u * w_row * 0.75, db_y + row_y, 3.2, 2.4, col_tile)
        for g_i in range(5):
            ga = g_i / 5 * TAU - TAU * t
            gx, gy = db_x + 56 * math.cos(ga), db_y + 12 + 18 * math.sin(ga)
            sparkle(c, gx, gy, 5.5 + 2.5 * math.sin(TAU * t * 2 + g_i), WHITE if g_i % 2 == 0 else GOLD)

    notes_n = {"exercise": 4, "celebrate": 3, "react": 3}.get(s.kind, int(v * 3) if not asleep else 0)
    for i in range(notes_n):
        ph = (t + i / max(1, notes_n)) % 1
        env = math.sin(math.pi * ph)
        side = -1 if i % 2 == 0 else 1
        note(c, CX + side * (36 + 34 * ph), by - 88 - ph * 46, 0.5 + 0.55 * env, GOLD if i % 2 == 0 else hx("#ff8fab"))

    if asleep:
        zzz(c, s, CX + 28, by - 112)
