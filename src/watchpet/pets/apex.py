"""Apex: a ground-effect Formula 1 car. Energy shows as tyre compound, aero rake, brake glow and DRS."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, Color, State, hx, lerp, mix
from ..parts import GOLD, INK, WHITE, body_lum, chequered_flag, firework, shadow, shape, vigor, visor_eyes, zzz

NAME = "apex"
PALETTE = [
    ("#ef233c", "#ffd166"),  # Scuderia Rosso Corsa + Modena yellow
    ("#ff7a1a", "#38bdf8"),  # Papaya orange + Gulf cyan
    ("#dce3ee", "#00d2be"),  # Silver Arrow + Petronas emerald-teal
    ("#00a878", "#b5f44a"),  # British Racing Green + AMR lime
    ("#2d7ff9", "#ffb703"),  # Milton Keynes cobalt + turbo gold
    ("#ff4d94", "#38bdf8"),  # Alpine rose-magenta + aero blue
    ("#f5c438", "#ef233c"),  # Senna / Lotus yellow + crimson
    ("#7c5cff", "#2ec4ff"),  # Night-GP ultraviolet + telemetry cyan
]

CX, G = ANCHOR[0], ANCHOR[1] + 56
CARBON, CARBON_HI, RUBBER = hx("#1e2029"), hx("#313545"), hx("#181920")
VISOR, RED, GREEN, BLUE, ORANGE = hx("#eaf3ff"), hx("#ff4d4d"), hx("#2ecc71"), hx("#4cc9f0"), hx("#ff6b35")


def _wheel_side(
    c: Canvas,
    cx: float,
    cy: float,
    r: float,
    compound_col: Color,
    rot: float,
    asleep: bool,
    blanket_col: Color,
    brake_glow: float,
) -> None:
    """18-inch side-profile Pirelli wheel with compound arcs, aero cover and Brembo brake glow."""
    if asleep:
        if c.outline:
            c.ellipse(cx, cy, r + c.stroke, r + c.stroke, INK)
        c.ellipse(cx, cy, r, r, blanket_col)
        c.line([(cx - r + 3, cy), (cx + r - 3, cy)], 3.2, CARBON)
        c.ellipse(cx, cy - r * 0.45, 2.8, 2.8, ORANGE)
        return

    if c.outline:
        c.ellipse(cx, cy, r + c.stroke, r + c.stroke, INK)
    c.ellipse(cx, cy, r, r, RUBBER)
    c.ellipse(cx, cy, r * 0.88, r * 0.88, hx("#222530"))

    r_ring = r * 0.71
    for base_a in (0.0, math.pi):
        arc = [
            (cx + r_ring * math.cos(rot + base_a + k / 6 * 1.8), cy + r_ring * math.sin(rot + base_a + k / 6 * 1.8))
            for k in range(7)
        ]
        c.line(arc, 2.8, compound_col)

    r_cov = r * 0.56
    c.ellipse(cx, cy, r_cov, r_cov, CARBON)

    if brake_glow > 0.12:
        bcol = mix(ORANGE, GOLD, brake_glow)
        b_arc = [
            (cx + r_cov * 0.68 * math.cos(-0.9 + k / 5 * 1.8), cy + r_cov * 0.68 * math.sin(-0.9 + k / 5 * 1.8))
            for k in range(6)
        ]
        c.line(b_arc, 3.8, bcol)

    c.line(
        [
            (cx + r_cov * 0.85 * math.cos(rot), cy + r_cov * 0.85 * math.sin(rot)),
            (cx - r_cov * 0.85 * math.cos(rot), cy - r_cov * 0.85 * math.sin(rot)),
        ],
        2.2,
        CARBON_HI,
    )
    c.ellipse(cx, cy, 3.2, 3.2, RED if compound_col == RED else hx("#9fa8bb"))


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s, 0.92), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    surge_x, ride_lift, pitch_deg = 0.0, 0.0, 0.0
    drs_open = False
    match s.kind:
        case "asleep" | "ambient":
            ride_lift = 3.5
        case "idle":
            ride_lift = lerp(2.5, -1.0, v) + 0.8 * math.sin(TAU * t * 2) * v
            pitch_deg = lerp(0.0, 1.2, v)
            surge_x = math.sin(TAU * t) * lerp(0.5, 4.0, v)
        case "exercise":
            ride_lift = -1.2 + 1.2 * abs(math.sin(TAU * t * 4))
            pitch_deg, surge_x, drs_open = 1.4, 4.0 * math.sin(TAU * t * 2), True
        case "celebrate":
            drs_open = tier in (1, 4)
            if tier == 2:
                pitch_deg = -1.8 + 0.6 * math.sin(TAU * t * 4)
                surge_x = 3.0 * math.sin(TAU * t * 2)
            else:
                pitch_deg, ride_lift = 0.8, 1.5 * abs(math.sin(TAU * t * 2))
        case "react":
            pop = math.sin(math.pi * t)
            pitch_deg, surge_x, drs_open = -2.8 * pop, 10.0 * pop, True

    cx0, by = CX + surge_x, (G - 4.0) - ride_lift
    pitch = math.radians(pitch_deg)
    ca, sa = math.cos(pitch), math.sin(pitch)

    def xf(dx: float, dy: float) -> tuple[float, float]:
        return (cx0 + dx * ca - dy * sa, by + dx * sa + dy * ca)

    if tier >= 4:
        for side in (-1, 1):
            sw = 14 * math.sin(TAU * t + side)
            beam = [
                (CX + side * 78, G - 18),
                (CX + side * 16 + sw - 18, G - 150),
                (CX + side * 16 + sw + 18, G - 150),
            ]
            c.poly(beam, Body(lum * 0.28))
        for fw_i, (fx_f, fy_f, off) in enumerate(((CX - 52, G - 132, 0.0), (CX + 50, G - 136, 0.5))):
            firework(c, fx_f, fy_f, (t + off) % 1, 22.0, GOLD, WHITE if fw_i == 0 else Body(lum))

    if tier >= 3:
        for side in (-1, 1):
            pts_spray = [
                (CX + side * (8 + 68 * (j / 12)), (G - 68) - 56 * math.sin(math.pi * j / 12) + 36 * (j / 12) ** 2)
                for j in range(13)
            ]
            c.line(pts_spray, 6.5, Body(lum * 0.65))
            c.line(pts_spray, 3.2, WHITE)
            for d_i in range(3):
                ph = (t * 2 + d_i / 3) % 1
                env = math.sin(math.pi * ph)
                dx_d = CX + side * (8 + 68 * ph)
                dy_d = (G - 68) - 56 * math.sin(math.pi * ph) + 36 * ph * ph - 5 * env
                c.ellipse(dx_d, dy_d, 4.0 * env + 1, 4.0 * env + 1, GOLD if d_i % 2 == 0 else WHITE)

    if tier in (1, 4):
        chequered_flag(c, CX - 56, G - 76, 1, t, 0.95)

    c.poly([(CX - 94, G - 20), (CX + 94, G - 20), (CX + 98, G + 12), (CX - 98, G + 12)], hx("#1a1d27"))
    c.line([(CX - 94, G - 19), (CX + 94, G - 19)], 2.0, hx("#3a4054"))

    if asleep or tier == 3:
        scroll_spd = 0.0
    elif s.kind == "exercise":
        scroll_spd = 4.0
    else:
        scroll_spd = 2.0 if tier > 0 else float(round(1 + 2 * v))
    for k in range(8):
        u0 = ((k / 8 - t * scroll_spd / 2) % 1) * 2 - 1
        kx = CX + u0 * 90
        if abs(u0) < 0.93:
            kerb = [(kx - 10, G + 4), (kx + 10, G + 4), (kx + 8, G + 11), (kx - 8, G + 11)]
            c.poly(kerb, RED if k % 2 == 0 else WHITE)
    c.line([(CX - 94, G + 3), (CX + 94, G + 3)], 2.0, WHITE)

    if tier == 1:
        fx_line = CX + 76 - ((t * 2) % 1) * 152
        for r_i in range(4):
            y_a, y_b = lerp(G - 18, G + 2, r_i / 4), lerp(G - 18, G + 2, (r_i + 1) / 4)
            stripe = [(fx_line - 6, y_a), (fx_line + 6, y_a), (fx_line + 2, y_b), (fx_line - 10, y_b)]
            c.poly(stripe, WHITE if r_i % 2 == 0 else CARBON)

    if asleep:
        c.line([(cx0 + 74, G - 2), (cx0 + 88, G - 2), (cx0 + 84, G - 12)], 2.5, GOLD)
        c.line([(cx0 - 82, G - 2), (cx0 - 94, G - 8)], 3.5, RED)
        c.line([(cx0 + 84, G - 2), (cx0 + 96, G - 6)], 3.5, RED)

    if tier == 2:
        c.line([(CX - 92, G - 2), (cx0 - 46, G - 2)], 5.5, hx("#0f1016"))
        for k in range(6):
            ph = (t * 2 + k / 6) % 1
            env = math.sin(math.pi * ph)
            sx = (cx0 - 58) - ph * 36
            sy = (by - 14) - ph * 68 + 7 * math.sin(TAU * ph + k)
            sr = (10 + 16 * ph) * env
            if sr > 1.8:
                c.ellipse(sx, sy, sr, sr * 0.82, WHITE if k % 2 == 0 else Body(lum * 0.82))

    shadow(c, cx0 + 2, G - 2, 82, 5.5, hx("#14161d"))

    c.ellipse(*xf(-48, -24), 19.5, 19.5, hx("#11131a"))
    c.ellipse(*xf(55, -23), 18.5, 18.5, hx("#11131a"))

    if s.kind == "react":
        fl = 24 * math.sin(math.pi * t)
        if fl > 3:
            c.poly([xf(-78, -22), xf(-78 - fl, -19), xf(-78, -15)], ORANGE)
            c.line([xf(-78, -18.5), xf(-78 - fl * 0.65, -18.5)], 4.0, BLUE)

    c.line([xf(-56, -38), xf(-68, -62), xf(-75, -64)], 3.5, CARBON_HI)
    shape(c, [xf(-66, -16), xf(-80, -15), xf(-80, -10), xf(-64, -8)], CARBON)
    if not asleep and (v < 0.35 or s.kind == "exercise") and int(t * 4) % 2 == 0:
        c.ellipse(*xf(-81, -12.5), 3.0, 2.5, RED)

    shape(c, [xf(-85, -49), xf(-68, -47), xf(-69, -43), xf(-84, -44)], Body(lum * 0.76))
    if drs_open:
        shape(c, [xf(-87, -63), xf(-68, -63), xf(-69, -59), xf(-87, -59)], Body(lum))
        c.ellipse(*xf(-76, -54), 3.2, 2.0, GREEN)
    else:
        shape(c, [xf(-87, -64), xf(-70, -52), xf(-72, -49), xf(-87, -59)], Body(lum))

    shape(c, [xf(-88, -65), xf(-81, -65), xf(-76, -24), xf(-82, -24)], CARBON)
    c.line([xf(-86, -63), xf(-80, -28)], 2.4, Body(lum * 0.92))

    if (s.kind == "idle" and v > 0.72) or s.kind == "exercise":
        vortex = [xf(-88 - k * 2.2, -63 + 3.5 * math.sin(TAU * (t * 3 - k / 6))) for k in range(8)]
        c.line(vortex, 2.4, WHITE)

    shape(c, [xf(-75, -13), xf(-62, -6), xf(40, -5), xf(46, -8), xf(-60, -11)], CARBON)
    c.line([xf(-46, -7.5), xf(24, -7)], 2.2, CARBON_HI)

    if s.kind == "exercise" or tier == 1 or (s.kind == "idle" and v > 0.82):
        n_sp = 6 if s.kind == "exercise" else 3
        for sp_i in range(n_sp):
            ph = (t * 3 + sp_i / n_sp) % 1
            env = math.sin(math.pi * ph)
            sx0, sy0 = xf(10 - sp_i * 11 - ph * 28, -5 - ph * (10 + sp_i * 2))
            spark_col = GOLD if sp_i % 2 == 0 else ORANGE
            c.line([(sx0, sy0), (sx0 - 11 * env, sy0 - 4 * env)], max(c.px, 2.5 * env), spark_col)

    chassis = [
        xf(-64, -17),
        xf(-58, -42),
        xf(-24, -49),
        xf(-8, -60),
        xf(0, -58),
        xf(-3, -43),
        xf(22, -38),
        xf(58, -25),
        xf(87, -12),
        xf(74, -8),
        xf(36, -14),
        xf(-60, -11),
    ]
    shape(c, chassis, Body(lum * 0.90))
    c.poly([xf(-57, -41), xf(-24, -48), xf(-13, -55), xf(-46, -34)], Body(lum * 0.72))
    shape(c, [xf(-1, -58), xf(3, -52), xf(-3, -51)], CARBON)
    c.line([xf(-11, -63), xf(-3, -63)], 3.2, GOLD)
    c.line([xf(-7, -60), xf(-7, -63)], 2.5, CARBON)
    c.line([xf(23, -37), xf(58, -24), xf(85, -12)], 2.5, Body(min(1.0, lum * 1.15)))

    c.poly([xf(-48, -11), xf(24, -11), xf(26, -24), xf(8, -24), xf(-36, -14)], CARBON)
    sidepod = [xf(-50, -13), xf(-18, -32), xf(16, -37), xf(25, -36), xf(21, -24), xf(-14, -20)]
    shape(c, sidepod, Body(lum))
    shape(c, [xf(22, -36), xf(26, -35), xf(23, -24), xf(19, -24)], CARBON)

    hx0, hy0 = xf(5, -44)
    c.ellipse(hx0, hy0, 8.8, 8.2, Body(lum * 0.98))
    vx0, vy0 = xf(8.2, -43.5)
    c.ellipse(vx0, vy0, 5.2, 3.8, VISOR)
    visor_eyes(c, s, vx0 + 0.5, vy0, 2.2, 2.1, VISOR)

    c.line([xf(-4, -44), xf(9, -51), xf(23, -38)], 4.2, CARBON_HI)
    c.line([xf(12, -50), xf(19, -38)], 3.5, CARBON_HI)
    if not asleep:
        led_c = BLUE if (s.kind == "exercise" or tier > 0) else (RED if v > 0.7 else GREEN)
        c.ellipse(*xf(16, -44), 2.0, 2.0, led_c)

    c.line([xf(37, -43), xf(46, -47), xf(54, -46)], 3.2, CARBON_HI)
    c.line([xf(34, -31), xf(52, -21.5)], 3.0, CARBON)
    c.line([xf(36, -18), xf(52, -21.5)], 3.0, CARBON)

    compound = RED if (v > 0.68 or tier > 0 or s.kind == "exercise") else (GOLD if v > 0.3 else WHITE)
    rot_ang = 0.0 if asleep else -(TAU * t * (4 if s.kind in ("exercise", "celebrate") else round(1 + 2 * v)))
    brake_k = 0.0 if asleep else (1.0 if s.kind in ("exercise", "react") else max(0.0, (v - 0.45) * 1.6))

    _wheel_side(c, *xf(-52, -22.5), 22.5, compound, rot_ang, asleep, Body(lum * 0.65), brake_k * 0.7)
    _wheel_side(c, *xf(52, -21.5), 21.5, compound, rot_ang, asleep, Body(lum * 0.65), brake_k)

    shape(c, [xf(68, -7), xf(93, -5), xf(91, -10), xf(70, -13)], Body(lum * 0.92))
    c.line([xf(72, -9), xf(90, -7)], 2.2, WHITE)
    shape(c, [xf(72, -7), xf(78, -7), xf(75, -21), xf(69, -20)], Body(lum))
    c.line([xf(72, -20), xf(77, -20)], 2.2, WHITE)

    if s.kind == "exercise":
        for k_s, (sx_a, sy_a) in enumerate(((26, -58), (-18, -68))):
            ph = (t * 2 + k_s * 0.5) % 1
            env = math.sin(math.pi * ph)
            c.line([xf(sx_a - ph * 44, sy_a), xf(sx_a - ph * 44 - 24 * env - 4, sy_a)], 2.2, hx("#9fb4d8"))

    if tier >= 3:
        bx_p, by_p = CX + 84, G - 2
        shape(c, [(bx_p - 11, by_p), (bx_p - 9, by_p - 24), (bx_p + 9, by_p - 24), (bx_p + 11, by_p)], GOLD)
        c.poly([(bx_p - 7, by_p - 6), (bx_p + 7, by_p - 6), (bx_p + 6, by_p - 20), (bx_p - 6, by_p - 20)], CARBON)
        c.line([(bx_p, by_p - 9), (bx_p, by_p - 17)], 2.5, GOLD)

    if asleep:
        zzz(c, s, cx0 + 18, by - 88)
