"""Everything around the pet: need lanes across the top, utility complications hugging the rim, and the
clock at the bottom. Both styles share positions:

    vector  Fredoka along the rim; smooth arcs
    pixel   Press Start 2P on a 2-px grid; bars built from cells on the pet's own 4-px grid

Text widths are computed on the watch from ``textLength`` (Fredoka's digits are made equal-width by
tools/fonts.py; Press Start 2P is monospaced), so icons and bars sit snugly against variable text.
"""

import math
import xml.etree.ElementTree as ET
from copy import deepcopy
from dataclasses import dataclass
from functools import cache

from PIL import Image, ImageDraw, ImageFont

from . import mood
from .config import ROOT, Config, Metric
from .tones import tone
from .wff import C, W, el, font, group, listing, template, transform

FONTS = ROOT / "face" / "res" / "font"
R = 207  # centre line of the rim band
TEXT_DR = 2  # TextCircular sits digits this far inside its circle; compensate so text centres on R
BAR = 16  # need bar thickness
NEED_ARC = (-58.0, 58.0)  # clock degrees the need lanes share (vector)
PIXEL_NEED_ARC = (-46.0, 46.0)  # pixel bars leave room for the upright labels at their ends
LANE_GAP = 6.0  # degrees between need lanes
GAP = 3.0  # degrees between a lane's head, bar and goal
NUM, GOAL, UTIL, CLOCK = 27, 18, 22, 46  # Fredoka sizes
UTIL_ICON = 21  # vector utility icon size
PX, PX_CLOCK = 16, 32  # Press Start 2P sizes: 2-px pixels, and the pet's own 4-px
GRID = 4  # the pet's pixel size
CELLS = 14  # pixel cells across the full need arc

# Material Symbols codepoints bundled in icons.ttf (subset by tools/fonts.py) and drawn as pixel art.
ICONS = {
    "local_fire_department": 0xEF55,
    "footprint": 0xF87D,
    "ecg_heart": 0xF6E9,
    "stairs": 0xF1A9,
    "route": 0xEACD,
    "check_circle": 0xE86C,
}
PIXEL_ICONS = {  # 7x7, drawn at 2 px per pixel
    "local_fire_department": "...#...|...##..|..####.|.#####.|###.###|##...##|.#####.",
    "footprint": ".##....|.###...|..##...|.......|...##..|...###.|....##.",
    "ecg_heart": ".##.##.|#######|##.#.##|#.#.#.#|.#####.|..###..|...#...",
    "stairs": "......#|.....##|....###|...####|..#####|.######|#######",
    "route": "##.....|##..###|....#.#|...##..|..##...|#.#....|###..##",
    "check_circle": "......#|.....##|#...##.|##.##..|.###...|..#....|.......",
}
DEFAULT_ICON = {
    "calories": "local_fire_department",
    "steps": "footprint",
    "azm": "ecg_heart",
    "floors": "stairs",
    "distance": "route",
}


@dataclass(frozen=True)
class Slot:
    """A utility complication: its vector lane centre (clock degrees) and its pixel placement."""

    name: str
    label: str
    angle: float
    pixel: tuple[str, float, float]  # ("left" | "right" | "corner", centre x, centre y)
    chars: int  # text is cut to this many characters
    default: tuple[str, str]  # system provider and type until the user picks one


SLOTS = [
    Slot("left_top", "Left, upper", 280, ("left", 38, 186), 5, ("SUNRISE_SUNSET", "SHORT_TEXT")),
    Slot("left_low", "Left, lower", 247, ("left", 38, 276), 5, ("HEART_RATE", "SHORT_TEXT")),
    Slot("bottom_left", "Bottom left", 215, ("corner", 106, 358), 6, ("DAY_AND_DATE", "SHORT_TEXT")),
    Slot("right_top", "Right, upper", 80, ("right", W - 38, 186), 5, ("WATCH_BATTERY", "RANGED_VALUE")),
    Slot("right_low", "Right, lower", 113, ("right", W - 38, 276), 5, ("STEP_COUNT", "SHORT_TEXT")),
    Slot("bottom_right", "Bottom right", 145, ("corner", W - 106, 358), 6, ("UNREAD_NOTIFICATION_COUNT", "SHORT_TEXT")),
]
UTIL_SPAN = 34  # degrees per vector utility lane
UTIL_TYPES = ["SHORT_TEXT", "RANGED_VALUE", "GOAL_PROGRESS", "MONOCHROMATIC_IMAGE"]


# --- measuring ---------------------------------------------------------------------------------------


@cache
def _font(name: str, size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / f"{name}.ttf"), size)


def advance(name: str, size: int, s: str) -> float:
    return _font(name, size).getlength(s)


def deg(px: float | str, r: float = R) -> str:
    """Angle (degrees) subtended by ``px`` along radius ``r``."""
    return f"(({px}) * {180 / math.pi / r:.6f})"


def number(expr: str) -> str:
    return f'numberFormat("#,##0", {expr})'


def number_px(expr: str, size: int) -> str:
    """Width of number(expr) in Fredoka: equal-width digits, narrow commas."""
    d, c = advance("fredoka", size, "0"), advance("fredoka", size, ",")
    n = f"textLength({number(expr)})"
    commas = f"floor(({n} - 1) / 4)"
    return f"(({n} - {commas}) * {d:g} + {commas} * {c:g})"


def icon_name(m: Metric) -> str:
    name = m.icon or DEFAULT_ICON.get(m.source.split(":")[-1], "local_fire_department")
    assert name in ICONS, f"{m.name}: icon {name!r} not in rim.ICONS (then rerun tools/fonts.py)"
    return name


def glyph(name: str) -> str:
    return chr(ICONS[name])


def lanes(n: int, arc: tuple[float, float]) -> list[tuple[float, float]]:
    a0, a1 = arc
    span = (a1 - a0 - LANE_GAP * (n - 1)) / n
    return [(a0 + i * (span + LANE_GAP), a0 + i * (span + LANE_GAP) + span) for i in range(n)]


def at(angle: float, r: float) -> tuple[float, float]:
    return C + r * math.sin(math.radians(angle)), C - r * math.cos(math.radians(angle))


# --- small parts ----------------------------------------------------------------------------------


def tinted(name: str, color: str, *kids: ET.Element | None, alpha: str | None = None, box=(0, 0, W, W)) -> ET.Element:
    """A group tinted by a colour expression and optionally shown only while ``alpha`` (0/1) holds."""
    ts = [transform("tintColor", color)]
    if alpha:
        ts.append(transform("alpha", f"({alpha}) * 255"))
    return group(name, *ts, *kids, box=box, tintColor="#ffffffff")


OUTLINE = [(dx, dy) for dx in (-2, 0, 2) for dy in (-2, 0, 2) if dx or dy]  # one 2-px unit, all around


def silhouette(e: ET.Element) -> ET.Element:
    """A copy of ``e`` for drawing in one flat colour: image filters can't change it, so they're dropped."""
    e = deepcopy(e)
    for parent in e.iter():
        for f in parent.findall("ImageFilters"):
            parent.remove(f)
    return e


def outlined(name: str, color: str, *kids: ET.Element, alpha: str | None = None) -> ET.Element:
    """Pixel text the way games draw HUDs: a black outline, one unit wide, so it reads over the pet."""
    ring = [group(f"{name}_o{i}", *map(silhouette, kids), box=(dx, dy, W, W)) for i, (dx, dy) in enumerate(OUTLINE)]
    show = [transform("alpha", f"({alpha}) * 255")] if alpha else []
    outline = group(f"{name}_outline", *ring, tintColor="#ff000000")
    return group(name, *show, outline, tinted(f"{name}_ink", color, *kids))


def arc(start: str | float, end: str | float, thickness: float = BAR, r: float = R) -> ET.Element:
    """A white rim arc; angles may be expressions."""
    a = el(
        "Arc",
        el("Stroke", color="#ffffffff", thickness=thickness, cap="ROUND"),
        centerX=C,
        centerY=C,
        width=2 * r,
        height=2 * r,
        startAngle=0,
        endAngle=1,
    )
    for target, v in (("startAngle", start), ("endAngle", end)):
        if isinstance(v, str):
            a.insert(0, transform(target, v))
        else:
            a.set(target, f"{v:g}")
    return el("PartDraw", a, x=0, y=0, width=W, height=W)


def circular(fonts: list[ET.Element], a0: float, a1: float, align: str, r: float = R + TEXT_DR) -> ET.Element:
    """Text along the rim, reading clockwise between a0 and a1."""
    tc = el("TextCircular", *fonts, centerX=C, centerY=C, width=2 * r, height=2 * r, startAngle=a0, endAngle=a1)
    tc.set("align", align)
    return el("PartText", tc, x=0, y=0, width=W, height=W)


def image(resource: str, box, *kids: ET.Element) -> ET.Element:
    x, y, w, h = box
    return el("PartImage", *kids, el("Image", resource=resource), x=x, y=y, width=w, height=h)


def provider_icon(box, *kids: ET.Element) -> ET.Element:
    """The complication's icon, greyed so today's tone colours it whatever the provider's own colour."""
    grey = el("ImageFilters", el("HsbFilter", saturate=0))
    return image("[COMPLICATION.MONOCHROMATIC_IMAGE]", box, grey, *kids)


def text(s: ET.Element | str, box, size: int = PX, family: str = "pixel", align: str = "CENTER", **kw) -> ET.Element:
    x, y, w, h = box
    return el("PartText", el("Text", font(s, size, family), align=align), x=x, y=y, width=w, height=h, **kw)


# --- need lanes -------------------------------------------------------------------------------------


@dataclass(frozen=True)
class Need:
    """One need's expressions."""

    v: str  # value
    g: str  # goal
    p: str  # progress (value / goal)
    e: str | None  # expected progress by now; None when the metric doesn't pace
    has: str  # data available
    done: str

    @classmethod
    def of(cls, cfg: Config, m: Metric) -> "Need":
        v, g = mood.value_goal(m)
        has = mood.available(m)
        p = mood.progress(m)
        e = mood.expected(cfg, m.curve) if m.mode == "pace" else None
        return cls(v, g, p, e, has, f"({has} && {p} >= 1)")


def need_vector(cfg: Config, m: Metric, lane: tuple[float, float], pet: str, key: str) -> ET.Element:
    n = Need.of(cfg, m)
    a, b = lane
    ico = glyph(icon_name(m))
    head_px = advance("icons", NUM, ico) + advance("fredoka", NUM, " ")
    check_px = advance("icons", GOAL, glyph("check_circle")) + advance("fredoka", GOAL, " ")
    b0 = f"({a:g} + {deg(head_px)} + {deg(number_px(n.v, NUM))} + {GAP:g})"
    b1 = f"({b:g} - {deg(number_px(n.g, GOAL))} - {n.done} * {deg(check_px)} - {GAP:g})"

    def along(f: str) -> str:
        return f"({b0} + ({b1} - {b0}) * clamp({f}, 0, 1))"

    t = {k: tone(pet, k) for k in ("fill", "owe", "track", "tertiary", "muted")}
    parts = [tinted(f"{key}_track", t["track"], arc(b0, b1))]
    if n.e:
        owe = f"({n.has} && {n.p} < {n.e})"
        parts.append(tinted(f"{key}_owe", t["owe"], arc(along(n.p), along(n.e)), alpha=owe))
    parts.append(tinted(f"{key}_fill", t["fill"], arc(b0, along(n.p)), alpha=n.has))
    parts.append(tinted(f"{key}_lap", t["tertiary"], arc(b0, along(f"{n.p} - 1"), thickness=6), alpha=f"{n.p} > 1.02"))
    if n.e:  # behind, the owe stretch shows pace; ahead, a notch in the fill does
        notch = el("Line", el("Stroke", color="#ff000000", thickness=4), startX=C, startY=C - R - BAR / 2 - 1,
                   endX=C, endY=C - R + BAR / 2 + 1)  # fmt: skip
        notch = el("PartDraw", transform("angle", along(n.e)), notch, x=0, y=0, width=W, height=W)
        ahead = f"({n.has} && {n.p} > {n.e} && {n.p} < 1)"
        parts.append(group(f"{key}_notch", transform("alpha", f"{ahead} * 255"), notch))
    sparkles = []
    for i, f in enumerate((0.14, 0.38, 0.62, 0.86)):
        size = 14 if i % 2 else 18
        x, y = at(a + (b - a) * f, R + (13 if i % 2 else -15))
        sparkles.append(image("rim_sparkle", (round(x - size / 2), round(y - size / 2), size, size)))
    parts.append(tinted(f"{key}_sparkles", t["tertiary"], *sparkles, alpha=n.done))

    def label(*fonts: ET.Element, align: str) -> ET.Element:
        return circular(list(fonts), a, b, align)

    num = font(template(" %s", number(n.v)), NUM)
    parts.append(tinted(f"{key}_head", t["fill"], label(font(ico, NUM, "icons"), num, align="START"), alpha=n.has))
    dash = font(" --", NUM)
    parts.append(
        tinted(f"{key}_nodata", t["muted"], label(font(ico, NUM, "icons"), dash, align="START"), alpha=f"!{n.has}")
    )
    goal = font(template("%s", number(n.g)), GOAL)
    parts.append(tinted(f"{key}_goal", t["muted"], label(goal, align="END"), alpha=f"{n.has} && !{n.done}"))
    reached = [font(glyph("check_circle"), GOAL, "icons"), font(template(" %s", number(n.g)), GOAL)]
    parts.append(tinted(f"{key}_reached", t["tertiary"], label(*reached, align="END"), alpha=n.done))
    return group(key, *parts)


@dataclass(frozen=True)
class Sprite:
    name: str
    image: Image.Image
    box: tuple[int, int, int, int]


def _sprite(name: str, pixels: set[tuple[int, int]], shade: dict[tuple[int, int], int] | None = None) -> Sprite:
    """Grid pixels -> a white RGBA sprite (greys from ``shade`` multiply the tint) and its face box."""
    xs, ys = [p[0] for p in pixels], [p[1] for p in pixels]
    x0, y0 = min(xs), min(ys)
    im = Image.new("RGBA", (max(xs) - x0 + 1, max(ys) - y0 + 1), (0, 0, 0, 0))
    for x, y in pixels:
        v = (shade or {}).get((x, y), 255)
        im.putpixel((x - x0, y - y0), (v, v, v, 255))
    big = im.resize((im.width * GRID, im.height * GRID), Image.Resampling.NEAREST)
    return Sprite(name, big, (x0 * GRID, y0 * GRID, big.width, big.height))


@dataclass(frozen=True)
class Bar:
    """A segmented ring on the 4-px grid. Cells have a bright outer row and a shaded inner row."""

    track: Sprite  # all cells as one sprite: the empty bar
    cells: list[Sprite]
    cores: list[Sprite]  # the cells' middle rows: the second-lap highlight

    @property
    def sprites(self) -> list[Sprite]:
        return [self.track, *self.cells, *self.cores]


@cache
def pixel_bar(key: str, a0: float, a1: float, n: int) -> Bar:
    N = W // GRID
    r0, r1 = (R - BAR / 2) / GRID, (R + BAR / 2) / GRID
    seg = (a1 - a0) / n
    cells: list[set] = [set() for _ in range(n)]
    shade: dict = {}
    cores: list[set] = [set() for _ in range(n)]
    for y in range(N):
        for x in range(N):
            dx, dy = x + 0.5 - N / 2, y + 0.5 - N / 2
            rr = math.hypot(dx, dy)
            ang = (math.degrees(math.atan2(dx, -dy)) + 180) % 360 - 180
            if not (r0 <= rr < r1 and a0 <= ang < a1):
                continue
            k = int((ang - a0) / seg)
            if (ang - a0) - k * seg < math.degrees(1.0 / rr):  # 1-px gap
                continue
            cells[k].add((x, y))
            if rr < r0 + 1:
                shade[x, y] = 190
            elif rr < r1 - 1:
                shade[x, y] = 228
                cores[k].add((x, y))
    return Bar(
        _sprite(f"{key}_track", set().union(*cells), shade),
        [_sprite(f"{key}_cell{k}", c, shade) for k, c in enumerate(cells)],
        [_sprite(f"{key}_core{k}", c) for k, c in enumerate(cores)],
    )


def pixel_icon(name: str) -> Image.Image:
    rows = PIXEL_ICONS[name].split("|")
    im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    for j, row in enumerate(rows):
        for i, ch in enumerate(row):
            if ch == "#":
                im.putpixel((i, j), (255, 255, 255, 255))
    return im.resize((im.width * 2, im.height * 2), Image.Resampling.NEAREST)


def cell_count(a: float, b: float) -> int:
    return max(4, round(CELLS * (b - a) / (PIXEL_NEED_ARC[1] - PIXEL_NEED_ARC[0])))


def need_pixel(cfg: Config, m: Metric, lane: tuple[float, float], pet: str, key: str) -> ET.Element:
    n = Need.of(cfg, m)
    a, b = lane
    count = cell_count(a, b)
    bar = pixel_bar(f"px_{m.name}", a, b, count)
    t = {k: tone(pet, k) for k in ("fill", "owe", "track", "tertiary", "muted")}

    def lit(f: str, k: int) -> str:
        return f"({n.has} && ({f}) * {count} >= {k + 0.5})"

    def layer(name: str, sprites: list[Sprite], color: str, when=None) -> ET.Element:
        imgs = [image(s.name, s.box, *([transform("alpha", f"{when(k)} * 255")] if when else [])) for k, s in
                enumerate(sprites)]  # fmt: skip
        return tinted(f"{key}_{name}", color, *imgs)

    parts = [layer("track", [bar.track], t["track"])]
    if n.e:
        parts.append(layer("owe", bar.cells, t["owe"], lambda k: lit(n.e, k)))
    parts += [
        layer("fill", bar.cells, t["fill"], lambda k: lit(n.p, k)),
        layer("lap", bar.cores, t["tertiary"], lambda k: lit(f"{n.p} - 1", k)),
    ]
    if n.e:  # behind, the owe cells show pace; ahead, the cell at pace dims
        ahead, at_pace = f"({n.p} > {n.e} && {n.p} < 1)", f"floor(clamp({n.e}, 0, 0.999) * {count})"
        parts.append(layer("notch", bar.cells, t["owe"], lambda k: f"({lit(n.p, k)} && {ahead} && {at_pace} == {k})"))
    plus = []
    for i, f in enumerate((0.12, 0.37, 0.63, 0.88)):
        x, y = at(a + (b - a) * f, R + (-16 if i % 2 == 0 else 14))
        plus.append(image("px_sparkle", (math.floor(x / GRID) * GRID - 4, math.floor(y / GRID) * GRID - 4, 12, 12)))
    parts.append(tinted(f"{key}_sparkles", t["tertiary"], *plus, alpha=n.done))

    # Upright labels at the bar's ends: head left-aligned at its start, goal right-aligned at its end.
    ya = round(at(a - 11, 186)[1] / 2) * 2
    yb = round(at(b + 11, 186)[1] / 2) * 2
    xa = round((C - math.sqrt((R + 4) ** 2 - (ya - C) ** 2) + 8) / 2) * 2
    xb = W - round((C - math.sqrt((R + 4) ** 2 - (yb - C) ** 2) + 8) / 2) * 2

    def head(s: ET.Element | str) -> list[ET.Element]:
        return [
            image(f"px_icon_{icon_name(m)}", (xa, ya - 7, 14, 14)),
            text(s, (xa + 20, ya - 12, 160, 24), align="START"),
        ]

    def goal() -> ET.Element:
        return text(template("%s", number(n.g)), (xb - 160, yb - 12, 160, 24), align="END")

    parts.append(outlined(f"{key}_head", t["fill"], *head(template("%s", number(n.v))), alpha=n.has))
    parts.append(outlined(f"{key}_nodata", t["muted"], *head("--"), alpha=f"!{n.has}"))
    parts.append(outlined(f"{key}_goal", t["muted"], goal(), alpha=f"{n.has} && !{n.done}"))
    check_x = f"{xb} - textLength({number(n.g)}) * {PX} - 20"
    check = image("px_icon_check_circle", (0, yb - 7, 14, 14), transform("x", check_x))
    parts.append(outlined(f"{key}_reached", t["tertiary"], goal(), check, alpha=n.done))
    return group(key, *parts)


def needs(cfg: Config, style: str, pet: str, prefix: str) -> list[ET.Element]:
    draw = need_pixel if style == "pixel" else need_vector
    arc_ = PIXEL_NEED_ARC if style == "pixel" else NEED_ARC
    return [
        draw(cfg, m, ln, pet, f"{prefix}_need_{m.name}")
        for m, ln in zip(cfg.metrics, lanes(len(cfg.metrics), arc_), strict=True)
    ]


# --- clock ------------------------------------------------------------------------------------------


def clock(style: str, pet: str, prefix: str) -> ET.Element:
    size, family, box = (
        (PX_CLOCK, "pixel", (88, 384, 280, 32)) if style == "pixel" else (CLOCK, "fredoka", (98, 373, 260, 56))
    )
    x, y, w, h = box
    tt = el("TimeText", font(size=size, family=family), format="hh:mm", hourFormat="SYNC_TO_DEVICE", align="CENTER",
            x=0, y=0, width=w, height=h)  # fmt: skip
    return tinted(f"{prefix}_clock", tone(pet, "ink"), el("DigitalClock", tt, x=x, y=y, width=w, height=h))


# --- utility complications ----------------------------------------------------------------------------


def _box(points: list[tuple[float, float]], pad: float = 0) -> tuple[int, int, int, int]:
    x0, y0 = math.floor(min(p[0] for p in points) - pad), math.floor(min(p[1] for p in points) - pad)
    x1, y1 = math.ceil(max(p[0] for p in points) + pad), math.ceil(max(p[1] for p in points) + pad)
    return x0, y0, x1 - x0, y1 - y0


def _vector_points(s: Slot) -> list[tuple[float, float]]:
    a0, a1 = s.angle - UTIL_SPAN / 2, s.angle + UTIL_SPAN / 2
    return [at(a0 + (a1 - a0) * i / 8, r) for i in range(9) for r in (R - 16, R + 16)]


def _pixel_points(s: Slot) -> list[tuple[float, float]]:
    kind, x, y = s.pixel
    half = (s.chars * PX + 20) / 2
    if kind == "corner":
        return [(x - half, y - 12), (x + half, y + 12)]
    return [(x - 12, y - half), (x + 12, y + half)]


def slot_box(s: Slot) -> tuple[int, int, int, int]:
    return _box(_vector_points(s) + _pixel_points(s), pad=2)


def _utility_vector(s: Slot, kind: str, t: dict[str, str], origin: tuple[int, int]) -> list[ET.Element]:
    """Icon + value along the rim, centred on the slot; the icon leads in reading order."""
    ox, oy = origin
    bottom = 90 < s.angle < 270
    sign = -1 if bottom else 1  # reading direction in clock degrees
    icon_px, gap_px = UTIL_ICON, 2
    has_text = kind != "MONOCHROMATIC_IMAGE"
    value = f"subText([COMPLICATION.TEXT], 0, {s.chars + 3})"
    shift = (icon_px + gap_px) / 2 * 180 / math.pi / R
    tc = s.angle + sign * shift if has_text else s.angle
    out = []
    if has_text:
        a0, a1 = (tc + 40, tc - 40) if bottom else (tc - 40, tc + 40)
        r = R + TEXT_DR
        circ = el(
            "TextCircular",
            font(template("%s", value), UTIL),
            centerX=C - ox,
            centerY=C - oy,
            width=2 * r,
            height=2 * r,
            startAngle=a0,
            endAngle=a1,
            align="CENTER",
            direction="COUNTER_CLOCKWISE" if bottom else "CLOCKWISE",
        )
        out.append(tinted(f"{s.name}_text", t["text"], el("PartText", circ, x=0, y=0, width=W, height=W)))
        d = advance("fredoka", UTIL, "0")
        half = f"(textLength({value}) * {d:g} / 2 + {gap_px + icon_px / 2:g})"
        ai = f"({tc:g} - {sign} * {deg(half)})"
    else:
        ai = f"{s.angle:g}"
    pos = [
        transform("x", f"{C - ox:g} + {R:g} * sin(rad({ai})) - {icon_px / 2:g}"),
        transform("y", f"{C - oy:g} - {R:g} * cos(rad({ai})) - {icon_px / 2:g}"),
        transform("angle", f"{ai} + {180 if bottom else 0}"),
    ]
    icon = provider_icon((0, 0, icon_px, icon_px), *pos)
    out.append(tinted(f"{s.name}_icon", t["tertiary"], icon))
    return out


def _utility_pixel(s: Slot, kind: str, t: dict[str, str], origin: tuple[int, int]) -> list[ET.Element]:
    """Upright (corners) or exactly ±90° (sides) so pixels stay on the grid; the icon leads."""
    ox, oy = origin
    side, cx, cy = s.pixel
    cx, cy = cx - ox, cy - oy
    value = f"subText([COMPLICATION.TEXT], 0, {s.chars})"
    has_text = kind != "MONOCHROMATIC_IMAGE"
    angle = {"left": -90, "right": 90, "corner": 0}[side]
    # u runs along the reading direction: up on the left, down on the right, rightwards in corners
    ux, uy = {"left": (0, -1), "right": (0, 1), "corner": (1, 0)}[side]
    length = s.chars * PX + 16
    out = []
    if has_text:
        tx, ty = cx + 10 * ux, cy + 10 * uy
        box = (round(tx - length / 2), round(ty - 10), length, 20)
        out.append(outlined(f"{s.name}_text", t["text"], text(template("%s", value), box, angle=angle)))
        u = f"(3 - textLength({value}) * {PX // 2})"
    else:
        u = "0"
    pos = [transform("x", f"{cx - 7:g} + {ux} * {u}"), transform("y", f"{cy - 7:g} + {uy} * {u}")]
    icon = provider_icon((0, 0, 14, 14), *pos)
    icon.set("angle", str(angle))
    out.append(outlined(f"{s.name}_icon", t["tertiary"], icon))
    return out


def utility(i: int, s: Slot, pets: list[str], styles: list[str]) -> ET.Element:
    """A user complication slot. Its look follows the pet (tones) and style (layout)."""
    sx, sy, sw, sh = slot_box(s)

    def content(kind: str) -> ET.Element:
        def styled(pet: str) -> ET.Element:
            t = {k: tone(pet, k) for k in ("text", "tertiary")}
            draw = {"vector": _utility_vector, "pixel": _utility_pixel}
            return listing("style", {st: group(f"{s.name}_{st}", *draw[st](s, kind, t, (sx, sy)), box=(0, 0, sw, sh))
                                     for st in styles})  # fmt: skip

        body = listing("pet", {p: group(f"{s.name}_{p}", styled(p), box=(0, 0, sw, sh)) for p in pets})
        return el("Complication", group(f"{s.name}_{kind.lower()}", body, box=(0, 0, sw, sh)), type=kind)

    return el(
        "ComplicationSlot",
        el("DefaultProviderPolicy", defaultSystemProvider=s.default[0], defaultSystemProviderType=s.default[1]),
        el("BoundingBox", x=0, y=0, width=sw, height=sh),
        *(content(k) for k in UTIL_TYPES),
        el("Complication", type="EMPTY"),
        el("Variant", mode="AMBIENT", target="alpha", value=0),
        slotId=i,
        displayName=f"slot_{s.name}",
        x=sx,
        y=sy,
        width=sw,
        height=sh,
        supportedTypes=" ".join([*UTIL_TYPES, "EMPTY"]),
        isCustomizable="TRUE",
    )


# --- assets -------------------------------------------------------------------------------------------


def sparkle(size: int = 18) -> Image.Image:
    """A four-point sparkle, white, supersampled."""
    k = 8
    im = Image.new("RGBA", (size * k, size * k), (0, 0, 0, 0))
    c, r = size * k / 2, size * k / 2
    pts = []
    for i in range(8):
        a = math.pi / 4 * i
        rr = r if i % 2 == 0 else r * 0.28
        pts.append((c + rr * math.sin(a), c - rr * math.cos(a)))
    ImageDraw.Draw(im).polygon(pts, fill=(255, 255, 255, 255))
    return im.resize((size, size), Image.Resampling.BOX)


def pixel_sparkle() -> Image.Image:
    im = Image.new("RGBA", (3, 3), (0, 0, 0, 0))
    for p in ((1, 0), (0, 1), (1, 1), (2, 1), (1, 2)):
        im.putpixel(p, (255, 255, 255, 255))
    return im.resize((12, 12), Image.Resampling.NEAREST)


def assets(cfg: Config) -> dict[str, Image.Image]:
    """Every drawable the rim references."""
    out = {"rim_sparkle": sparkle(), "px_sparkle": pixel_sparkle()}
    out |= {f"px_icon_{name}": pixel_icon(name) for name in PIXEL_ICONS}
    for m, (a, b) in zip(cfg.metrics, lanes(len(cfg.metrics), PIXEL_NEED_ARC), strict=True):
        out |= {s.name: s.image for s in pixel_bar(f"px_{m.name}", a, b, cell_count(a, b)).sprites}
    return out
