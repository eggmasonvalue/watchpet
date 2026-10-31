"""Assemble the Watch Face Format document.

Scene, back to front:
  hidden data slots  -> publish metric values as [REFERENCE.<metric>_v/_g]
  energy node        -> publishes [REFERENCE.energy]
  pet                -> ListConfiguration pet > style > Condition picks the clip; TAP plays react
  clock              -> ListConfiguration clock: ground | arc | off
  rim slots          -> four user complications hugging the bezel (empty by default)
"""

import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass

from . import mood
from .canvas import DESIGN, hx
from .config import Config
from .render import Rendered, Strip

W = DESIGN
C = W / 2
RIM = [60, 120, 240, 300]  # clock-degree centres of the rim slots
SPAN, RIM_R = 50, 214  # degrees per rim slot; radius of its arc
DEMO_PROVIDERS = [
    ("WATCH_BATTERY", "RANGED_VALUE"),
    ("STEP_COUNT", "SHORT_TEXT"),
    ("DAY_OF_WEEK", "SHORT_TEXT"),
    ("SUNRISE_SUNSET", "SHORT_TEXT"),
]


def el(tag: str, *children: ET.Element | None, **attrs) -> ET.Element:
    e = ET.Element(tag, {k.rstrip("_"): str(v) for k, v in attrs.items()})
    e.extend(c for c in children if c is not None)
    return e


def font(text: str | ET.Element = "", size: float = 16, color: str = "#ffffffff", **kw) -> ET.Element:
    f = el("Font", family="SYNC_TO_DEVICE", size=size, color=color, **kw)
    if isinstance(text, str):
        f.text = text
    else:
        f.append(text)
    return f


def template(fmt: str, *exprs: str) -> ET.Element:
    t = el("Template", *(el("Parameter", expression=e) for e in exprs))
    t.text = fmt
    return t


def compute(name: str, expr: str) -> ET.Element:
    """An invisible node whose width carries ``expr``; readable anywhere as [REFERENCE.name]."""
    return el(
        "PartDraw",
        el("Transform", target="width", value=expr),
        el("Reference", name=name, source="width", defaultValue="-1"),
        el("Rectangle", el("Fill", color="#00000000"), x=0, y=0, width=1, height=1),
        x=0,
        y=0,
        width=1,
        height=1,
    )


def condition(cases: list[tuple[str, list[ET.Element]]], default: list[ET.Element]) -> ET.Element:
    exprs = el("Expressions", *(el("Expression", name=f"c{i}") for i in range(len(cases))))
    for e, (expr, _) in zip(exprs, cases, strict=True):
        e.text = expr
    compares = [el("Compare", *parts, expression=f"c{i}") for i, (_, parts) in enumerate(cases)]
    return el("Condition", exprs, *compares, el("Default", *default))


# --- data ---------------------------------------------------------------------------------------


def data_slots(cfg: Config) -> list[ET.Element]:
    """One invisible, non-editable slot per Fitbit metric, bound to its provider by default."""
    out = []
    for i, m in enumerate(m for m in cfg.metrics if m.source in mood.FITBIT):
        exports = [
            compute(f"{m.name}_v", "[COMPLICATION.GOAL_PROGRESS_VALUE]"),
            compute(f"{m.name}_g", "[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE]"),
        ]
        out.append(
            el(
                "ComplicationSlot",
                el(
                    "DefaultProviderPolicy",
                    defaultSystemProvider="EMPTY",
                    defaultSystemProviderType="EMPTY",
                    primaryProvider=mood.FITBIT[m.source],
                    primaryProviderType="GOAL_PROGRESS",
                ),
                el("BoundingBox", x=0, y=0, width=24, height=16),
                el("Complication", *exports, type="GOAL_PROGRESS"),
                el("Complication", type="EMPTY"),
                slotId=100 + i,
                displayName=f"data_{m.name}",
                x=216,
                y=0,
                width=24,
                height=16,
                alpha=0,
                supportedTypes="GOAL_PROGRESS EMPTY",
                isCustomizable="FALSE",
            )
        )
    return out


# --- pet ----------------------------------------------------------------------------------------


def today(n: int) -> str:
    """Index of today's palette colour."""
    return f"([DAY_OF_YEAR] % {n})"


def tint(palette: list[str]) -> str:
    """Today's tint: palette[today], built channel-wise so it's exact."""
    day = today(len(palette))
    rgb = [hx(p) for p in palette]
    chan = [" + ".join(f"({day} == {i}) * {c[ch]}" for i, c in enumerate(rgb)) for ch in range(3)]
    return f"colorRgb({chan[0]}, {chan[1]}, {chan[2]})"


@dataclass(frozen=True)
class StyleBuild:
    """Rendered assets for one pet in one style."""

    clips: dict[str, Rendered]
    ambient_box: tuple[int, int, int, int]
    reacts: list[Strip]  # the tap reaction, pre-tinted once per palette colour


def anim(resource: str, box, *kids: ET.Element, tap: bool = False, **attrs) -> ET.Element:
    ctl = (
        dict(play="TAP", repeat="FALSE", beforePlaying="HIDE", afterPlaying="HIDE")
        if tap
        else dict(play="ON_VISIBLE", repeat="TRUE")
    )
    x, y, w, h = box
    return el(
        "PartAnimatedImage",
        *kids,
        el("AnimatedImage", resource=resource, format="WEBP"),
        el("AnimationController", loopCount=1, **ctl),
        x=x,
        y=y,
        width=w,
        height=h,
        **attrs,
    )


def clip_parts(prefix: str, r: Rendered, tint_expr: str) -> list[ET.Element]:
    """A looping clip: tinted body layer under a fixed-colour detail layer, started together."""
    name = f"{prefix}_{r.clip.name}"
    tinter = el("Transform", target="tintColor", value=tint_expr)
    return [
        anim(f"{name}_body", r.body.box, tinter, tintColor="#ffffffff"),
        anim(f"{name}_detail", r.detail.box),
    ]


def reaction(prefix: str, reacts: list[Strip]) -> ET.Element:
    """Tap reaction. A tap starts only the topmost element, so it is one pre-tinted layer per colour."""
    n = len(reacts)
    parts = [[anim(f"{prefix}_react_{i}", s.box, tap=True)] for i, s in enumerate(reacts)]
    return condition([(f"({today(n)} == {i})", p) for i, p in enumerate(parts[1:], 1)], parts[0])


def pet_tree(cfg: Config, prefix: str, palette: list[str], sb: StyleBuild) -> ET.Element:
    t = tint(palette)
    cases = [(cond, clip_parts(prefix, sb.clips[clip], t)) for clip, cond in mood.branches(cfg)]
    awake = el(
        "Group",
        el("Variant", mode="AMBIENT", target="alpha", value=0),
        condition(cases, clip_parts(prefix, sb.clips["idle0"], t)),
        reaction(prefix, sb.reacts),
        name=f"{prefix}_awake",
        x=0,
        y=0,
        width=W,
        height=W,
    )
    ax, ay, aw, ah = sb.ambient_box
    amb = el(
        "PartImage",
        el("Variant", mode="AMBIENT", target="alpha", value=255),
        el("Image", resource=f"{prefix}_ambient"),
        x=ax,
        y=ay,
        width=aw,
        height=ah,
        alpha=0,
    )
    return el("Group", awake, amb, name=prefix, x=0, y=0, width=W, height=W)


def listing(cid: str, options: dict[str, ET.Element]) -> ET.Element:
    return el("ListConfiguration", *(el("ListOption", body, id=k) for k, body in options.items()), id=cid)


# --- clock --------------------------------------------------------------------------------------


def clock_ground() -> ET.Element:
    text = el(
        "TimeText",
        font(size=40, weight="MEDIUM"),
        format="hh:mm",
        hourFormat="SYNC_TO_DEVICE",
        align="CENTER",
        x=0,
        y=0,
        width=200,
        height=50,
    )
    return el(
        "Group",
        el("DigitalClock", text, x=128, y=378, width=200, height=50),
        name="clock_ground",
        x=0,
        y=0,
        width=W,
        height=W,
    )


def clock_arc() -> ET.Element:
    def arc(hour: str) -> list[ET.Element]:
        circ = el(
            "TextCircular",
            font(template("%s:%s", hour, "[MINUTE_Z]"), size=34, weight="MEDIUM"),
            centerX=C,
            centerY=C,
            width=376,
            height=376,
            startAngle=-40,
            endAngle=40,
            align="CENTER",
        )
        return [el("PartText", circ, x=0, y=0, width=W, height=W)]

    return el(
        "Group",
        condition([("[IS_24_HOUR_MODE]", arc("[HOUR_0_23_Z]"))], arc("[HOUR_1_12]")),
        name="clock_arc",
        x=0,
        y=0,
        width=W,
        height=W,
    )


def clock() -> ET.Element:
    return listing(
        "clock",
        {
            "ground": clock_ground(),
            "arc": clock_arc(),
            "off": el("Group", name="clock_off", x=0, y=0, width=1, height=1),
        },
    )


# --- rim complications --------------------------------------------------------------------------


def arc_box(a0: float, a1: float, r_in: float, r_out: float) -> tuple[int, int, int, int]:
    """Integer (x, y, w, h) around a ring segment between clock angles a0..a1."""
    pts = [
        (C + r * math.sin(math.radians(a)), C - r * math.cos(math.radians(a)))
        for a in [a0, a1, *range(math.ceil(a0 / 90) * 90, math.floor(a1 / 90) * 90 + 1, 90)]
        for r in (r_in, r_out)
    ]
    x0, y0 = math.floor(min(p[0] for p in pts)), math.floor(min(p[1] for p in pts))
    x1, y1 = math.ceil(max(p[0] for p in pts)), math.ceil(max(p[1] for p in pts))
    return x0, y0, x1 - x0, y1 - y0


def rim_slot(i: int, centre: float, demo: bool) -> ET.Element:
    """A rim complication. Its slot is only the ring segment's box, so taps elsewhere reach the pet."""
    a0, a1 = centre - SPAN / 2, centre + SPAN / 2
    bottom = 90 < centre < 270
    d = 2 * RIM_R
    sx, sy, sw, sh = arc_box(a0, a1, RIM_R - 30, RIM_R + 8)
    cx, cy = C - sx, C - sy  # face centre in slot coordinates

    def arc(end: str | float, color: str, stroke: float = 6) -> ET.Element:
        a = el(
            "Arc",
            el("Stroke", color=color, thickness=stroke, cap="ROUND"),
            centerX=cx,
            centerY=cy,
            width=d,
            height=d,
            startAngle=a0,
            endAngle=a1,
        )
        if not isinstance(end, float | int):
            a.insert(0, el("Transform", target="endAngle", value=end))
        return el("PartDraw", a, x=0, y=0, width=sw, height=sh)

    def label(expr: str) -> ET.Element:
        start, end = (a1, a0) if bottom else (a0, a1)
        circ = el(
            "TextCircular",
            font(template("%s", expr), size=15),
            centerX=cx,
            centerY=cy,
            width=d - 32,
            height=d - 32,
            startAngle=start,
            endAngle=end,
            align="CENTER",
            direction="COUNTER_CLOCKWISE" if bottom else "CLOCKWISE",
        )
        return el("PartText", circ, x=0, y=0, width=sw, height=sh)

    def gauge(val: str, lo: str, hi: str) -> list[ET.Element]:
        frac = f"clamp(({val} - {lo}) / ({hi} - {lo}), 0, 1)"
        return [arc(a1, "#ff2c2c36"), arc(f"{a0} + {SPAN} * {frac}", "#ffe8e8f0"), label("[COMPLICATION.TEXT]")]

    prov, ptype = DEMO_PROVIDERS[i] if demo else ("EMPTY", "EMPTY")
    return el(
        "ComplicationSlot",
        el("DefaultProviderPolicy", defaultSystemProvider=prov, defaultSystemProviderType=ptype),
        el("BoundingArc", centerX=cx, centerY=cy, width=d, height=d, thickness=36, startAngle=a0, endAngle=a1),
        el(
            "Complication",
            *gauge(
                "[COMPLICATION.RANGED_VALUE_VALUE]",
                "[COMPLICATION.RANGED_VALUE_MIN]",
                "[COMPLICATION.RANGED_VALUE_MAX]",
            ),
            type="RANGED_VALUE",
        ),
        el(
            "Complication",
            *gauge("[COMPLICATION.GOAL_PROGRESS_VALUE]", "0", "[COMPLICATION.GOAL_PROGRESS_TARGET_VALUE]"),
            type="GOAL_PROGRESS",
        ),
        el("Complication", arc(a1, "#ff2c2c36"), label("[COMPLICATION.TEXT]"), type="SHORT_TEXT"),
        el("Complication", type="EMPTY"),
        slotId=i,
        displayName=f"slot_{i}",
        x=sx,
        y=sy,
        width=sw,
        height=sh,
        supportedTypes="RANGED_VALUE GOAL_PROGRESS SHORT_TEXT EMPTY",
        isCustomizable="TRUE",
    )


# --- document -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class PetBuild:
    name: str
    palette: list[str]
    styles: dict[str, StyleBuild]


def watchface(cfg: Config, pets: list[PetBuild], *, demo: bool = False, defaults=None) -> ET.Element:
    """``defaults`` overrides the settings' initial values, e.g. {"pet": "ember", "clock": "arc"}."""
    d = {"pet": cfg.default_pet, "style": cfg.default_style, "clock": "ground"} | (defaults or {})
    styles = list(pets[0].styles)
    data = data_slots(cfg)
    assert len(data) + len(RIM) <= 8, "WFF allows at most 8 complication slots"
    pet_options = {
        p.name: el(
            "Group",
            listing("style", {s: pet_tree(cfg, f"{p.name}_{s}", p.palette, p.styles[s]) for s in styles}),
            name=f"pet_{p.name}",
            x=0,
            y=0,
            width=W,
            height=W,
        )
        for p in pets
    }
    configs = el(
        "UserConfigurations",
        el(
            "ListConfiguration",
            *(el("ListOption", id=p.name, displayName=f"pet_{p.name}") for p in pets),
            id="pet",
            displayName="cfg_pet",
            defaultValue=d["pet"],
        ),
        el(
            "ListConfiguration",
            *(el("ListOption", id=s, displayName=f"style_{s}") for s in styles),
            id="style",
            displayName="cfg_style",
            defaultValue=d["style"],
        ),
        el(
            "ListConfiguration",
            *(el("ListOption", id=k, displayName=f"clock_{k}") for k in ("ground", "arc", "off")),
            id="clock",
            displayName="cfg_clock",
            defaultValue=d["clock"],
        ),
    )
    scene = el(
        "Scene",
        *data,
        compute("energy", mood.energy(cfg)),
        listing("pet", pet_options),
        clock(),
        *(rim_slot(i, a, demo) for i, a in enumerate(RIM)),
        backgroundColor="#ff000000",
    )
    return el(
        "WatchFace",
        el("Metadata", key="CLOCK_TYPE", value="DIGITAL"),
        el("Metadata", key="PREVIEW_TIME", value="10:08:32"),
        configs,
        scene,
        width=W,
        height=W,
    )


def strings(cfg: Config, pets: list[PetBuild]) -> dict[str, str]:
    s = {
        "app_name": "Watch Pet",
        "cfg_pet": "Pet",
        "cfg_style": "Style",
        "cfg_clock": "Clock",
        "clock_ground": "Below pet",
        "clock_arc": "Top arc",
        "clock_off": "Off",
    }
    s |= {f"pet_{p.name}": p.name.capitalize() for p in pets}
    s |= {f"style_{st}": st.capitalize() for st in pets[0].styles}
    s |= {f"slot_{i}": f"Rim {i + 1}" for i in range(len(RIM))}
    s |= {f"data_{m.name}": f"Pet data: {m.name}" for m in cfg.metrics if m.source in mood.FITBIT}
    return s


def to_xml(root: ET.Element) -> bytes:
    ET.indent(root)
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)
