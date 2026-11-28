"""Swish: a street and arena basketball. Energy shows as court dribble bounce, crossover handle and buckets."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, glints, mouth, shadow, shape, sparkle, vigor, zzz

NAME = "swish"
PALETTE = [
    ("#e86a24", "#fbbf24"),  # Classic game-ball leather + hardwood gold
    ("#f5b700", "#a855f7"),  # Showtime gold + Forum violet
    ("#ef233c", "#f1f5f9"),  # Windy City crimson + court ice
    ("#10b981", "#fde68a"),  # Parquet emerald + warm cream
    ("#22d3ee", "#fb7185"),  # South-Beach neon cyan + sunset pink
    ("#3b82f6", "#ff7a1a"),  # Rucker Park / MSG royal blue + orange
    ("#8b5cf6", "#2dd4bf"),  # 90s Buzz City purple + Hornets teal
    ("#f43f5e", "#38bdf8"),  # All-Star money-ball crimson + sky blue
]

CX, G = ANCHOR[0], ANCHOR[1] + 56
RED, ORANGE = hx("#ff4d4d"), hx("#ff6b35")


def _basketball(
    c: Canvas, cx: float, cy: float, rx: float, ry: float, spin: float, lum: float, s: State, face_scale: float = 1.0
) -> None:
    if c.outline:
        c.ellipse(cx, cy, rx + c.stroke, ry + c.stroke, INK)
    c.ellipse(cx, cy, rx, ry, Body(lum * 0.72))
    c.ellipse(cx - rx * 0.08, cy - ry * 0.1, rx * 0.9, ry * 0.9, Body(lum))

    eq = [
        (cx + rx * (-0.95 + 1.9 * i / 12), cy - ry * 0.16 + ry * 0.14 * math.sin(math.pi * i / 12)) for i in range(13)
    ]
    c.line(eq, max(c.px, 2.4), INK)

    m_off = math.sin(spin) * 0.55
    mer = [
        (cx + rx * m_off * math.sqrt(max(0.0, 1 - u * u)), cy + ry * u * 0.95) for u in (-1 + i / 6 for i in range(13))
    ]
    c.line(mer, max(c.px, 2.4), INK)

    for side in (-1, 1):
        rib = [
            (cx + side * rx * (0.78 - 0.26 * math.cos(u)), cy + ry * 0.72 * math.sin(u))
            for u in (-1.2 + 2.4 * i / 8 for i in range(9))
        ]
        c.line(rib, max(c.px, 2.2), INK)

    c.ellipse(cx - rx * 0.42, cy - ry * 0.46, rx * 0.17, ry * 0.12, WHITE)

    ey = cy + ry * 0.04
    blush(c, s, (cx - rx * 0.48, cx + rx * 0.48), ey + 9 * face_scale, 6 * face_scale, 3 * face_scale)
    eyes(c, s, cx, ey, rx * 0.32, 6.2 * face_scale, Body(lum))
    mouth(c, s, cx, ey + 11 * face_scale, 6.0 * face_scale)


def _woven_net(c: Canvas, hx0: float, ry0: float, rw: float, nh: float, whip: float, col: Color) -> None:
    """Woven basketball cord net that flares as the ball splashes through."""
    bot_w = rw * (0.58 + 0.48 * whip)
    cur_h = nh * (1.0 - 0.32 * whip)
    flare_x = 8.0 * whip
    for i in range(5):
        u0 = i / 2 - 1
        x_top, x_bot = hx0 + u0 * rw, hx0 + u0 * bot_w + flare_x * u0
        c.line([(x_top, ry0), (x_bot, ry0 + cur_h)], 2.2, col)
        if i < 4:
            u_next = (i + 1) / 2 - 1
            xn_top, xn_bot = hx0 + u_next * rw, hx0 + u_next * bot_w + flare_x * u_next
            xm = (x_top + xn_bot) / 2
            c.line([(x_top, ry0), (xm, ry0 + cur_h * 0.55), (xn_bot, ry0 + cur_h)], 1.8, col)
            c.line([(xn_top, ry0), (xm, ry0 + cur_h * 0.55), (x_bot, ry0 + cur_h)], 1.8, col)


def _celebrate(c: Canvas, s: State, lum: float, t: float, tier: int) -> None:
    hx0 = CX if tier >= 4 else CX + 24.0
    ry0 = G - 78.0 if tier >= 4 else G - 84.0
    rw = 26.0

    if tier >= 4:
        for side in (-1, 1):
            c.poly([(CX + side * 76, G - 146), (CX - 18, G + 2), (CX + 18, G + 2)], Body(lum * 0.25))

    if tier >= 2:
        bw, bh, by_top = 52.0, 66.0, ry0 - 52.0
        frame_col = RED if (tier == 2 or int(t * 4) % 2 == 0) else GOLD
        shape(
            c, [(hx0 - bw, by_top), (hx0 + bw, by_top), (hx0 + bw, by_top + bh), (hx0 - bw, by_top + bh)], hx("#222634")
        )
        border = [
            (hx0 - bw + 2, by_top + 2),
            (hx0 + bw - 2, by_top + 2),
            (hx0 + bw - 2, by_top + bh - 2),
            (hx0 - bw + 2, by_top + bh - 2),
            (hx0 - bw + 2, by_top + 2),
        ]
        c.line(border, 3.5, frame_col)
        sq_w, sq_h = 18.0, 22.0
        c.line(
            [(hx0 - sq_w, ry0 - 4), (hx0 - sq_w, ry0 - 4 - sq_h), (hx0 + sq_w, ry0 - 4 - sq_h), (hx0 + sq_w, ry0 - 4)],
            2.5,
            WHITE,
        )
        if tier >= 4:
            slam_ph = (t - 0.38) % 1
            for sh_i in range(6):
                a = -math.pi * 0.85 + sh_i / 5 * math.pi * 1.7
                c.line([(hx0, ry0 - 12), (hx0 + 38 * math.cos(a), ry0 - 12 + 32 * math.sin(a))], 2.0, WHITE)
                env = math.sin(math.pi * slam_ph)
                sx = hx0 + (22 + 58 * slam_ph) * math.cos(a)
                sy = (ry0 - 12) + (18 + 44 * slam_ph) * math.sin(a)
                sr = 6.5 * env
                if sr > 1.2:
                    shard = [(sx, sy - sr), (sx + sr * 0.8, sy + sr * 0.6), (sx - sr * 0.7, sy + sr * 0.4)]
                    c.poly(shard, hx("#b8e8ff") if sh_i % 2 == 0 else WHITE)

    r_ball = 20.0
    if tier >= 4:
        if t < 0.42:
            u = t / 0.42
            bx = lerp(CX - 54, hx0, math.sin(u * math.pi / 2))
            by = lerp(G - 22, ry0 - 44, math.sin(u * math.pi)) - 22 * u
        elif t < 0.68:
            u = (t - 0.42) / 0.26
            bx, by = hx0, lerp(ry0 - 22, G - 22, u * u)
        else:
            u = (t - 0.68) / 0.32
            bx, by = lerp(hx0, CX - 54, u), G - 22 - 28 * math.sin(math.pi * u)
        whip = math.sin(math.pi * (t - 0.40) / 0.28) if 0.40 <= t <= 0.68 else 0.0
        rim_dip = 7.0 * whip
    else:
        if t < 0.52:
            u = t / 0.52
            bx, by = lerp(CX - 62, hx0, u), lerp(G - 26, ry0, u) - 72 * math.sin(math.pi * u)
        elif t < 0.74:
            u = (t - 0.52) / 0.22
            bx, by = hx0, lerp(ry0, G - 22, u * u)
        else:
            u = (t - 0.74) / 0.26
            bx, by = lerp(hx0, CX - 62, u), G - 24 - 24 * math.sin(math.pi * u)
        whip = math.sin(math.pi * (t - 0.48) / 0.26) if 0.48 <= t <= 0.74 else 0.0
        rim_dip = 0.0

    shadow(c, bx, G + 4, 24, 5, hx("#14161d"))

    rim_y_cur = ry0 + rim_dip
    back_rim = [
        (hx0 + rw * math.cos(math.pi + i / 12 * math.pi), rim_y_cur + 5 * math.sin(math.pi + i / 12 * math.pi))
        for i in range(13)
    ]
    c.line(back_rim, 5.0, ORANGE)

    if tier >= 3:
        for f_i in range(5, 0, -1):
            tx = bx - (5 if tier < 4 and t < 0.52 else 0) * f_i + 3 * math.sin(TAU * t * 3 + f_i)
            ty = by - (6 if t > 0.45 else -5) * f_i
            fr = r_ball * (1.15 - f_i * 0.14)
            c.ellipse(tx, ty, fr, fr, GOLD if f_i <= 2 else (ORANGE if f_i <= 4 else Body(lum)))

    _basketball(c, bx, by, r_ball, r_ball, TAU * t * 2, lum, s, face_scale=0.58)

    net_col = GOLD if (tier >= 3 and whip > 0.15) else WHITE
    _woven_net(c, hx0, rim_y_cur + 2, rw, 36.0, whip, net_col)
    front_rim = [(hx0 + rw * math.cos(i / 12 * math.pi), rim_y_cur + 5 * math.sin(i / 12 * math.pi)) for i in range(13)]
    c.line(front_rim, 5.5, GOLD if (tier >= 3 and whip > 0.2) else ORANGE)

    if whip > 0.25:
        for side in (-1, 1):
            sparkle(c, hx0 + side * (rw + 10 * whip), rim_y_cur + 14, 5.5 * whip + 2, GOLD)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s, 0.92), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")

    if s.kind == "celebrate":
        _celebrate(c, s, lum, t, s.tier)
        return

    r = 48.0
    cx, hop, sq_x, sq_y, spin = CX, 0.0, 1.0, 1.0, 0.4

    match s.kind:
        case "asleep" | "ambient":
            sq_x, sq_y = 1.08, 0.88
        case "exercise":
            b = abs(math.sin(TAU * t * 2))
            hop, impact = b * 36.0, max(0.0, 1.0 - b * 4.0)
            sq_x, sq_y, cx, spin = 1.0 + 0.14 * impact, 1.0 - 0.14 * impact, CX + 8.0, TAU * t * 2
            for k in range(3):
                ph = (t * 2 + k / 3) % 1
                env = math.sin(math.pi * ph)
                lx, ly = CX + 56 - ph * 118, G - 76 + k * 28
                c.line([(lx, ly), (lx + 22 * env + 4, ly)], 3.0, hx("#9fb4d8"))
        case "react":
            hop, spin = 44.0 * math.sin(math.pi * t), TAU * t * 5
        case _:
            if v < 0.25:
                hop, sq_x, sq_y = abs(math.sin(TAU * t)) * 5.0, 1.05, 0.93
            elif v < 0.72:
                b = abs(math.sin(TAU * t))
                hop, impact = b * lerp(14.0, 34.0, v), max(0.0, 1.0 - b * 4.0)
                sq_x, sq_y, spin = 1.0 + 0.11 * impact, 1.0 - 0.11 * impact, 0.4 + TAU * t
            else:
                cx = CX + 22.0 * math.sin(TAU * t)
                b = abs(math.cos(TAU * t))
                hop, impact = b * 36.0, max(0.0, 1.0 - b * 4.0)
                sq_x, sq_y, spin = 1.0 + 0.12 * impact, 1.0 - 0.12 * impact, TAU * t * 2

    rx, ry = r * sq_x, r * sq_y
    cy = G - ry - hop

    c.line([(CX - 66, G + 2), (CX + 66, G + 2)], 2.5, hx("#323646"))
    shadow(c, cx, G + 4, lerp(48, 24, min(1.0, hop / 44)), 7, hx("#14161d"))

    _basketball(c, cx, cy, rx, ry, spin, lum, s, face_scale=1.0)

    if asleep:
        zzz(c, s, CX + 34, cy - ry - 4)
    elif s.kind == "react":
        env = math.sin(math.pi * t)
        sparkle(c, cx - 54, cy - 28, 4 + 8 * env, GOLD)
        sparkle(c, cx + 54, cy - 18, 3 + 7 * env, WHITE)
    elif s.kind == "idle" and v > 0.72:
        glints(c, s, cx, cy, rx * 1.08, ry * 1.05)
