"""Redline: a motorsport tachometer and shift-LED pod. Energy shows as RPM sweep, shift lights and boost."""

import math

from ..canvas import ANCHOR, TAU, Body, Canvas, State, hx, lerp
from ..parts import GOLD, INK, WHITE, blush, body_lum, eyes, mouth, ring_poly, shadow, shape, vigor, zzz

NAME = "redline"
PALETTE = [
    ("#ef233c", "#ffd166"),  # Maranello redline + Giallo dial
    ("#f5b700", "#ef233c"),  # GT3 Giallo Modena + red needle
    ("#2ec4ff", "#ff6b2b"),  # Gulf telemetry blue + boost orange
    ("#10b981", "#ffd166"),  # Classic racing green + brass bezel
    ("#ff6b1a", "#2ec4ff"),  # Track papaya + shift-light cyan
    ("#9b6bff", "#ff4d94"),  # Midnight Wangan titanium-violet + rose
    ("#dce3ee", "#ef233c"),  # Stuttgart brushed aluminium + Guards red
    ("#22d3ee", "#a3e635"),  # Hybrid KERS cyan + volt lime
]

CX, G = ANCHOR[0], ANCHOR[1] + 56
CARBON = hx("#1e2029")
RED, GREEN, BLUE, ORANGE = hx("#ff4d4d"), hx("#2ecc71"), hx("#4cc9f0"), hx("#ff6b35")


def _turbo_wheel(c: Canvas, cx: float, cy: float, r: float, rot: float, lum: float) -> None:
    """Spinning billet turbocharger compressor wheel."""
    if c.outline:
        c.ellipse(cx, cy, r + c.stroke, r + c.stroke, INK)
    c.ellipse(cx, cy, r, r, hx("#43485c"))
    c.ellipse(cx, cy, r * 0.74, r * 0.74, CARBON)
    for k in range(6):
        a = rot + k / 6 * TAU
        blade_col = GOLD if k % 2 == 0 else Body(lum)
        c.line([(cx, cy), (cx + r * 0.68 * math.cos(a), cy + r * 0.68 * math.sin(a))], 2.4, blade_col)
    c.ellipse(cx, cy, 3.5, 3.5, WHITE)


def draw(c: Canvas, s: State) -> None:
    v, lum, t = vigor(s, 0.92), body_lum(s), s.t
    asleep = s.kind in ("asleep", "ambient")
    tier = s.tier if s.kind == "celebrate" else 0

    vib = 2.5 * math.sin(TAU * t * 4) if (tier > 0 or s.kind == "exercise") else 0.0
    cy = G - 68 + (math.sin(TAU * t) * 3.0 if not asleep else 0.0)
    cx, r_pod = CX + vib * 0.4, 64.0

    if tier >= 3:
        for k in range(2):
            ph = (t * 2 + k * 0.5) % 1
            env = math.sin(math.pi * ph)
            c.poly(ring_poly(CX, cy, 68 + 26 * ph, 68 + 26 * ph, max(2.2, 4.5 * env), 28), Body(lum * 0.58))
        for i in range(10):
            a = i / 10 * TAU + 0.15
            ph = (t * 2 + i * 0.1) % 1
            env = math.sin(math.pi * ph)
            r0, r1 = 70 + 10 * ph, 78 + 18 * ph
            pts = [(CX + r0 * math.cos(a), cy + r0 * math.sin(a)), (CX + r1 * math.cos(a), cy + r1 * math.sin(a))]
            c.line(pts, max(c.px, 2.8 * env), GOLD if i % 2 == 0 else Body(lum))

    if tier >= 4:
        for side in (-1, 1):
            px_e = cx + side * 52
            fl_h = 44 + 12 * math.sin(TAU * t * 4 + side)
            c.poly([(px_e - 12, cy - 32), (px_e + 12, cy - 32), (px_e + side * 6, cy - 32 - fl_h)], ORANGE)
            c.poly([(px_e - 6, cy - 32), (px_e + 6, cy - 32), (px_e + side * 3, cy - 32 - fl_h * 0.65)], GOLD)

    if tier >= 1 or s.kind == "react":
        pop_k = abs(math.sin(TAU * t * 4)) if tier >= 1 else math.sin(math.pi * t)
        for side in (-1, 1):
            ex_x, ex_y = cx + side * 62, cy + 16
            c.line([(cx + side * 50, ex_y), (ex_x, ex_y)], 8, hx("#52586e"))
            if pop_k > 0.2:
                fl_w = (14 + 14 * pop_k) * side
                c.poly([(ex_x, ex_y - 6), (ex_x + fl_w, ex_y), (ex_x, ex_y + 6)], ORANGE)
                c.poly([(ex_x, ex_y - 3), (ex_x + fl_w * 0.6, ex_y), (ex_x, ex_y + 3)], BLUE)

    shadow(c, CX, G + 4, 56, 7, hx("#14161d"))

    shape(c, [(CX - 28, G + 2), (CX - 18, cy + 52), (CX + 18, cy + 52), (CX + 28, G + 2)], CARBON)

    brow_pts = [
        (cx + (r_pod + 8) * math.cos(a), cy + (r_pod + 8) * math.sin(a))
        for a in (-math.pi * 0.82 + i / 12 * math.pi * 0.64 for i in range(13))
    ]
    c.line(brow_pts, 12, CARBON)

    if c.outline:
        c.ellipse(cx, cy, r_pod + c.stroke, r_pod + c.stroke, INK)
    c.ellipse(cx, cy, r_pod, r_pod, Body(lum * 0.72))
    c.ellipse(cx - 2, cy - 2, r_pod * 0.94, r_pod * 0.94, Body(lum))
    r_dial = r_pod * 0.80
    c.ellipse(cx, cy, r_dial, r_dial, CARBON)

    match s.kind:
        case "asleep" | "ambient":
            rpm = 0.02
        case "exercise":
            rpm = 0.56 + 0.40 * ((t * 2) % 1)
        case "celebrate":
            rpm = (1.06 if tier >= 4 else 0.94) + 0.05 * math.sin(TAU * t * 4)
        case "react":
            rpm = 0.35 + 0.63 * math.sin(math.pi * t)
        case _:
            flutter = 0.03 * math.sin(TAU * t * 3) if v > 0.7 else 0.015 * math.sin(TAU * t)
            rpm = lerp(0.14, 0.88, v) + flutter

    a_start, a_span = math.radians(135), math.radians(270)
    a_now = a_start + a_span * rpm

    if not asleep:
        n_seg = max(3, int(20 * min(rpm, 1.0)))
        arc_pts = [
            (
                cx + (r_dial - 8) * math.cos(a_start + a_span * min(rpm, 1.0) * i / n_seg),
                cy + (r_dial - 8) * math.sin(a_start + a_span * min(rpm, 1.0) * i / n_seg),
            )
            for i in range(n_seg + 1)
        ]
        c.line(arc_pts, 7.5, Body(lum * 0.85))

    for tk in range(10):
        ta = a_start + a_span * (tk / 9)
        r_in = r_dial - 13 if tk % 2 == 0 else r_dial - 10
        tick = [
            (cx + r_in * math.cos(ta), cy + r_in * math.sin(ta)),
            (cx + (r_dial - 3) * math.cos(ta), cy + (r_dial - 3) * math.sin(ta)),
        ]
        c.line(tick, 2.8 if tk >= 7 else 2.0, RED if tk >= 7 else WHITE)

    led_palette = (GREEN, GREEN, GOLD, GOLD, RED, RED, BLUE)
    lit_n = 0 if asleep else min(7, round(rpm * 7.2))
    for i in range(7):
        la = -math.pi * 0.74 + i / 6 * math.pi * 0.48
        lx0, ly0 = cx + (r_pod + 6) * math.cos(la), cy + (r_pod + 6) * math.sin(la)
        if tier >= 1 and int(t * 8) % 2 == 0:
            col_l = GOLD if tier == 4 else BLUE
        else:
            col_l = led_palette[i] if i < lit_n else hx("#2c3040")
        c.ellipse(lx0, ly0, 3.6, 3.6, col_l)

    if not asleep:
        tip = (cx + (r_dial - 4) * math.cos(a_now), cy + (r_dial - 4) * math.sin(a_now))
        c.line([(cx, cy), tip], 4.0, RED if rpm > 0.78 else GOLD)
    else:
        tip = (cx + (r_dial - 8) * math.cos(a_start), cy + (r_dial - 8) * math.sin(a_start))
        c.line([(cx, cy), tip], 3.5, hx("#6c7288"))

    r_hub = 24.0
    if c.outline:
        c.ellipse(cx, cy, r_hub + c.stroke, r_hub + c.stroke, INK)
    c.ellipse(cx, cy, r_hub, r_hub, Body(lum * 0.92))
    blush(c, s, (cx - 14, cx + 14), cy + 4, 4.5, 2.5)
    eyes(c, s, cx, cy - 2, 9.0, 4.6, Body(lum * 0.92))
    mouth(c, s, cx, cy + 6.5, 4.8)

    if tier >= 2:
        for side in (-1, 1):
            _turbo_wheel(c, cx + side * 52, cy + 44, 18.0, TAU * t * 3 * side, lum)

    if asleep:
        zzz(c, s, cx + 34, cy - 38)
