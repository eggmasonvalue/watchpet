"""Lean: a MotoGP prototype superbike and rider. Energy shows as cornering lean angle (0° to 62°)."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, Color, State, hx, lerp
from ..parts import GOLD, INK, WHITE, body_lum, chequered_flag, firework, shadow, shape, sparkle, vigor, visor_eyes, zzz

NAME = "lean"
PALETTE = [
    ("#ef233c", "#f8fafc"),  # Borgo Panigale Ducati red + Corse white
    ("#2563eb", "#38bdf8"),  # Iwata factory racing blue + cyan
    ("#ff6b1a", "#ffd166"),  # Repsol / Mattighofen orange + gold
    ("#2dd4bf", "#f43f5e"),  # Leopard / Aprilia turquoise + corsa rose
    ("#eab308", "#38bdf8"),  # Tavullia fluoro yellow + electric blue
    ("#8b5cf6", "#f43f8e"),  # Pramac ultraviolet + magenta
    ("#10b981", "#bef264"),  # Akashi racing emerald-lime
    ("#e2e8f0", "#ef233c"),  # Suzuka 8-Hour pearl silver + red
]

CX, G = ANCHOR[0], ANCHOR[1] + 56
CARBON, CARBON_HI, RUBBER = hx("#1e2029"), hx("#313545"), hx("#181920")
VISOR, RED, GREEN, BLUE, ORANGE = hx("#eaf3ff"), hx("#ff4d4d"), hx("#2ecc71"), hx("#4cc9f0"), hx("#ff6b35")


def _wheelie(c: Canvas, s: State, lum: float, t: float, tier: int) -> None:
    """Main-straight victory wheelie across all four celebration tiers."""
    rx0, ry0 = CX - 32.0, G - 20.0
    bob_ang = math.radians(36 + 3 * min(tier, 3) + 4.0 * math.sin(TAU * t * 2))

    if tier >= 4:
        wcx, wcy = CX, G - 76
        for i in range(12):
            a = i / 12 * TAU + t * TAU / 12
            r1 = 76 if i % 2 == 0 else 58
            ray = [
                (wcx + 24 * math.cos(a - 0.1), wcy + 24 * math.sin(a - 0.1)),
                (wcx + r1 * math.cos(a), wcy + r1 * math.sin(a)),
                (wcx + 24 * math.cos(a + 0.1), wcy + 24 * math.sin(a + 0.1)),
            ]
            c.poly(ray, GOLD if i % 2 == 0 else Body(lum * 0.42))
        firework(c, CX - 56, G - 134, t, 22.0, GOLD, WHITE)
        firework(c, CX + 58, G - 136, (t + 0.5) % 1, 22.0, Body(lum), GOLD)

    if tier >= 3:
        for k in range(5):
            ph = (t + k / 5) % 1
            env = math.sin(math.pi * ph)
            fx = CX - 56 + k * 28 + 10 * math.sin(TAU * ph + k)
            fr = (14 + 12 * ph) * env
            if fr > 2.0:
                c.ellipse(fx, G - 38 - ph * 92, fr, fr * 0.82, GOLD if k % 2 == 1 else Body(lum * (0.55 + 0.35 * env)))

    c.poly([(CX - 86, G - 22), (CX + 86, G - 22), (CX + 92, G + 12), (CX - 92, G + 12)], hx("#1b1e28"))
    c.line([(CX - 86, G - 21), (CX + 86, G - 21)], 2.0, hx("#3d4358"))
    for k in range(8):
        u0 = ((k / 8 - t * 2) % 1) * 2 - 1
        kx = CX + u0 * 84
        if abs(u0) < 0.92:
            c.poly(
                [(kx - 10, G + 5), (kx + 10, G + 5), (kx + 8, G + 12), (kx - 8, G + 12)], RED if k % 2 == 0 else WHITE
            )
    c.line([(CX - 88, G + 4), (CX + 88, G + 4)], 2.0, WHITE)

    shadow(c, rx0 + 12, G + 1, 46, 6, hx("#14161d"))

    if tier >= 2:
        for k in range(4):
            ph = (t * 2 + k / 4) % 1
            env = math.sin(math.pi * ph)
            sr = (8 + 12 * ph) * env
            if sr > 1.5:
                sy = G - 10 - ph * 42 + 6 * math.sin(TAU * ph)
                c.ellipse(rx0 - 16 - ph * 38, sy, sr, sr * 0.8, WHITE if k % 2 == 0 else Body(lum * 0.8))

    ca, sa = math.cos(-bob_ang), math.sin(-bob_ang)

    def bxf(dx: float, dy: float) -> tuple[float, float]:
        return (rx0 + dx * ca - dy * sa, ry0 + dx * sa + dy * ca)

    if tier >= 2:
        chequered_flag(c, *bxf(-12, -34), -1, t, 0.88)

    fl_len = 18 + 12 * abs(math.sin(TAU * t * 4))
    c.poly([bxf(-16, -19), bxf(-18 - fl_len, -10), bxf(-16, -9)], ORANGE)
    c.line([bxf(-18, -14), bxf(-18 - fl_len * 0.6, -12)], 4.5, BLUE)

    c.ellipse(rx0, ry0, 23, 23, RUBBER)
    c.ellipse(rx0, ry0, 12.5, 12.5, GOLD)
    c.ellipse(rx0, ry0, 5.5, 5.5, CARBON)

    shape(c, [bxf(0, -4), bxf(46, -8), bxf(44, 6), bxf(0, 5)], CARBON_HI)
    c.ellipse(*bxf(38, -8), 14, 12, hx("#3a3e4f"))

    fwx, fwy = bxf(94, 0)
    c.ellipse(fwx, fwy, 21, 21, RUBBER)
    c.ellipse(fwx, fwy, 12.5, 12.5, GOLD)
    c.ellipse(fwx, fwy, 7.5, 7.5, hx("#d8dee9"))
    sa0 = TAU * t * 3
    arc = [
        (fwx + 16 * math.cos(sa0), fwy + 16 * math.sin(sa0)),
        (fwx + 16 * math.cos(sa0 + 1.1), fwy + 16 * math.sin(sa0 + 1.1)),
    ]
    c.line(arc, 2.8, RED)
    c.line([bxf(66, -34), (fwx, fwy)], 5.5, GOLD)

    fairing = [bxf(24, -14), bxf(32, -38), bxf(66, -46), bxf(90, -30), bxf(74, -12), bxf(44, -4)]
    shape(c, fairing, Body(lum))
    c.poly([bxf(44, -4), bxf(74, -12), bxf(86, -24), bxf(54, -16)], Body(lum * 0.72))
    shape(c, [bxf(72, -26), bxf(88, -22), bxf(80, -16)], CARBON)
    shape(c, [bxf(-18, -32), bxf(26, -26), bxf(18, -14), bxf(-12, -18)], Body(lum * 0.9))

    shape(c, [bxf(14, -24), bxf(30, -50), bxf(48, -44), bxf(34, -20)], Body(lum * 0.65))
    c.line([bxf(40, -45), bxf(64, -36)], 6.0, Body(lum * 0.85))
    hx0, hy0 = bxf(41, -59)
    if c.outline:
        c.ellipse(hx0, hy0, 13.5 + c.stroke, 13.0 + c.stroke, INK)
    c.ellipse(hx0, hy0, 13.5, 13.0, Body(lum * 0.98))
    c.ellipse(hx0 + 2.5, hy0, 9.5, 6.5, VISOR)
    visor_eyes(c, s, hx0 + 2.5, hy0, 4.2, 2.8, VISOR)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s, 0.92), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")

    if s.kind == "celebrate":
        _wheelie(c, s, lum, t, s.tier)
        return

    match s.kind:
        case "asleep" | "ambient":
            lean_deg = 0.0
        case "exercise":
            lean_deg = 61.0 + 2.0 * math.sin(TAU * t * 2)
        case "react":
            lean_deg = 18.0 + 38.0 * math.sin(math.pi * t)
        case _:
            lean_deg = lerp(9.0, 54.0, v) + math.sin(TAU * t) * lerp(1.5, 3.0, v)

    phi = math.radians(lean_deg)
    cp, sp = math.cos(phi), math.sin(phi)
    y_hor = G - 46.0

    verge_top = [(CX - 82 + 164 * i / 16, y_hor - 5 - 3 * math.sin(math.pi * i / 16)) for i in range(17)]
    c.poly([*verge_top, (CX + 82, y_hor + 1), (CX - 82, y_hor + 1)], hx("#1a3528"))
    for b_i in range(10):
        bx0 = CX - 75 + b_i * 15
        c.line([(bx0, y_hor - 5), (bx0 + 13, y_hor - 5)], 2.5, RED if b_i % 2 == 0 else hx("#dce4f0"))

    bot_arc = [(CX + 88 * math.cos(i / 20 * math.pi), (G - 14) + 28 * math.sin(i / 20 * math.pi)) for i in range(21)]
    c.poly([(CX - 84, y_hor), (CX + 84, y_hor), *bot_arc], hx("#1b1e28"))
    c.line([(CX - 84, y_hor), (CX + 84, y_hor)], 2.0, hx("#3b4154"))

    px, py = CX + 8.0 + 28.0 * sp, G + 2.0
    groove_l = [(lerp(CX + 44, px - 14, (i / 10) ** 1.3), lerp(y_hor + 2, py, i / 10)) for i in range(11)]
    groove_r = [(lerp(CX + 64, px + 24, (i / 10) ** 1.3), lerp(y_hor + 2, py, i / 10)) for i in range(11)]
    c.poly(groove_l + groove_r[::-1], hx("#242938"))

    kerb_edge_in = [(lerp(CX + 18, CX - 84, (i / 10) ** 0.8), lerp(y_hor + 2, G - 6, i / 10)) for i in range(11)]
    c.line(kerb_edge_in, 2.2, WHITE)
    c.poly([(CX - 86, G - 12), (CX + 6, y_hor + 2), (CX - 82, y_hor + 2)], hx("#1d3e2d"))

    kerb_spd = 0.0 if asleep else (2.0 if s.kind == "exercise" else (0.5 + 1.5 * v))
    for k in range(6):
        u0 = (k / 6 + (t * kerb_spd / 3)) % 1
        u1 = min(1.0, u0 + 1 / 6)
        if u1 - u0 > 0.04:
            x_a, y_a = lerp(CX + 8, CX - 76, u0), lerp(y_hor + 3, G + 4, u0)
            x_b, y_b = lerp(CX + 8, CX - 76, u1), lerp(y_hor + 3, G + 4, u1)
            w_a, w_b = lerp(6, 24, u0), lerp(6, 24, u1)
            c.poly([(x_a - w_a, y_a), (x_a, y_a), (x_b, y_b), (x_b - w_b, y_b)], RED if k % 2 == 0 else WHITE)

    def rpt(lat: float, h: float, depth: float = 0.0) -> tuple[float, float]:
        dh = h - 7.0
        return (px + lat * cp - dh * sp + 24.0 * depth, py - lat * sp - dh * cp - 7.0 - 13.0 * depth)

    def tyre_drum(h_c: float, rad_w: float, rad_h: float, depth0: float, barrel: float, asleep_col: Color) -> None:
        for d_step, shade in ((barrel, RUBBER), (barrel * 0.5, hx("#20232e")), (0.0, RUBBER)):
            pts = [
                rpt(rad_w * math.cos(i / 18 * TAU), h_c + rad_h * math.sin(i / 18 * TAU), depth0 + d_step)
                for i in range(18)
            ]
            shape(c, pts, asleep_col if asleep else shade, outline=(d_step in (0.0, barrel)))
        if not asleep:
            hi = [
                rpt(
                    rad_w * 0.72 * math.cos(-0.7 + 1.4 * i / 6),
                    h_c + rad_h * 0.85 * math.sin(-0.7 + 1.4 * i / 6),
                    depth0 + barrel * 0.4,
                )
                for i in range(7)
            ]
            c.line(hi, 3.0, hx("#323748"))

    c.poly(
        [(px - 10 - 64 * sp, py + 3), (px + 18, py + 3), (px + 38, py - 11), (px + 12 - 52 * sp, py - 11)],
        hx("#101219"),
    )

    if asleep:
        c.line([rpt(-22, 1, 0.9), rpt(-16, 18, 0.9), rpt(16, 18, 0.9), rpt(22, 1, 0.9)], 4.0, RED)

    tyre_drum(19.0, 13.5, 19.0, 0.82, 0.22, Body(lum * 0.58))
    c.line([rpt(5, 34, 0.65), rpt(4, 52, 1.05)], 5.5, hx("#63697d"))
    shape(c, [rpt(-8, 44, 0.65), rpt(0, 58, 1.02), rpt(11, 46, 0.95), rpt(9, 34, 0.60)], Body(lum * 0.78))

    shape(c, [rpt(-13, 14, 0.12), rpt(13, 14, 0.12), rpt(14, 16, 0.65), rpt(-12, 16, 0.65)], CARBON)
    outer_flank = [rpt(13, 15, 0.14), rpt(18, 44, 0.22), rpt(13, 62, 0.52), rpt(12, 34, 0.68), rpt(13, 16, 0.64)]
    shape(c, outer_flank, Body(lum * 0.74))
    shape(c, [rpt(-10, 48, 0.35), rpt(0, 63, 0.45), rpt(12, 58, 0.48), rpt(11, 44, 0.35)], Body(lum * 0.90))

    hang = sp
    if not asleep:
        hip_p = rpt(-8 - 10 * hang, 44 - 4 * hang, 0.44)
        knee_p = rpt(-11 - 19 * hang, 27 - 2 * hang, 0.36)
        boot_p = rpt(-10 - 6 * hang, 20, 0.56)
        c.line([hip_p, knee_p], 10.0, Body(lum * 0.62))
        c.line([knee_p, boot_p], 7.5, CARBON)
        c.ellipse(*knee_p, 5.5, 4.2, GOLD if hang > 0.72 else WHITE)

        torso_pts = [
            rpt(-6 - 8 * hang, 46 - 4 * hang, 0.42),
            rpt(-8 - 20 * hang, 62 - 12 * hang, 0.30),
            rpt(-2 - 18 * hang, 70 - 14 * hang, 0.22),
            rpt(4 - 6 * hang, 54 - 6 * hang, 0.34),
        ]
        shape(c, torso_pts, Body(lum * 0.78))
        c.line([rpt(-7 - 17 * hang, 58 - 10 * hang, 0.28), rpt(-1 - 14 * hang, 65 - 12 * hang, 0.24)], 3.0, WHITE)

        sh_p = rpt(-7 - 19 * hang, 58 - 12 * hang, 0.22)
        elb_p = rpt(-10 - 20 * hang, 39 - 4 * hang, 0.14)
        c.line([sh_p, elb_p, rpt(-13, 47, 0.08)], 6.2, Body(lum * 0.88))
        if hang > 0.78:
            c.ellipse(*elb_p, 4.2, 3.2, WHITE)

        if hang > 0.72:
            for ox_s, oy_s in [knee_p, elb_p] if hang > 0.84 else [knee_p]:
                for sp_i in range(3):
                    ph = (t * 3 + sp_i / 3) % 1
                    env = math.sin(math.pi * ph)
                    end_p = (ox_s - (14 + 22 * ph) * env, oy_s - (4 + 12 * ph) * env)
                    c.line([(ox_s, oy_s), end_p], max(c.px, 2.6 * env), GOLD if sp_i % 2 == 0 else ORANGE)

        hx0, hy0 = rpt(-2 - 22 * hang, 76 - 24 * hang, 0.16)
        if c.outline:
            c.ellipse(hx0, hy0, 13.0 + c.stroke, 12.5 + c.stroke, INK)
        c.ellipse(hx0, hy0, 13.0, 12.5, Body(lum * 0.98))
        c.ellipse(hx0 - 1, hy0 + 1.5, 9.8, 6.2, VISOR)
        visor_eyes(c, s, hx0 - 1, hy0 + 1.5, 4.2, 2.7, VISOR)

    for side in (-1, 1):
        c.line([rpt(side * 10.5, 48, 0.05), rpt(side * 9.5, 19, 0.02)], 4.8, GOLD)

    tyre_drum(19.0, 11.5, 19.5, -0.04, 0.16, Body(lum * 0.58))
    if not asleep:
        disc_c = ORANGE if (v > 0.6 or s.kind == "exercise") else hx("#8a92a6")
        for side in (-1, 1):
            c.line([rpt(side * 11.8, 11, 0.02), rpt(side * 11.8, 27, 0.02)], 2.8, disc_c)
    fender = [rpt(-11, 30, -0.02), rpt(0, 39, -0.02), rpt(11, 30, -0.02), rpt(9, 24, 0.04), rpt(-9, 24, 0.04)]
    shape(c, fender, Body(lum * 0.86))

    cowl_in = [rpt(0, 35, -0.04), rpt(-18, 46, 0.04), rpt(-15, 68, 0.08), rpt(0, 72, 0.04)]
    cowl_out = [rpt(0, 35, -0.04), rpt(0, 72, 0.04), rpt(15, 68, 0.08), rpt(18, 46, 0.04)]
    shape(c, cowl_in + cowl_out[2:], Body(lum * 0.72))
    c.poly(cowl_out, Body(lum * 0.98))
    shape(c, [rpt(-4.5, 44, -0.05), rpt(4.5, 44, -0.05), rpt(3.5, 53, -0.05), rpt(-3.5, 53, -0.05)], CARBON)
    if not asleep:
        c.line([rpt(-15, 53, -0.02), rpt(-6, 48, -0.04)], 2.8, WHITE)
        c.line([rpt(15, 53, -0.02), rpt(6, 48, -0.04)], 2.8, WHITE)

    for side in (-1, 1):
        wing = [rpt(side * 16, 61, 0.06), rpt(side * 28, 56, 0.08), rpt(side * 26, 47, 0.08), rpt(side * 17, 49, 0.06)]
        shape(c, wing, CARBON if side == -1 else Body(lum * 0.85))

    shape(c, [rpt(-13, 67, 0.08), rpt(0, 84, 0.10), rpt(13, 67, 0.08)], CARBON_HI)
    if not asleep:
        c.line([rpt(-5, 71, 0.09), rpt(5, 71, 0.09)], 2.4, BLUE if s.kind == "exercise" else GREEN)

    if asleep:
        hx0, hy0 = rpt(0, 86, 0.22)
        if c.outline:
            c.ellipse(hx0, hy0, 12.5 + c.stroke, 12.0 + c.stroke, INK)
        c.ellipse(hx0, hy0, 12.5, 12.0, Body(lum * 0.96))
        c.ellipse(hx0, hy0 + 2, 9.0, 5.8, VISOR)
        visor_eyes(c, s, hx0, hy0 + 2, 3.8, 2.5, VISOR)
        zzz(c, s, px + 24, py - 102)
    elif s.kind == "react":
        sparkle(c, *rpt(10, 56, 1.05), 4 + 9 * math.sin(math.pi * t), GOLD)
