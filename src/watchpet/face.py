"""Assemble the Watch Face Format document.

Scene, back to front:
  hidden data slots  -> publish metric values as [REFERENCE.<metric>_v/_g]
  energy & day nodes -> publish [REFERENCE.energy] and [REFERENCE.day] (waking-day cycle)
  tone nodes         -> publish each pet's (and daily mode's) colours as [REFERENCE.<pet>_<tone>]
  pet                -> ListConfiguration pet (daily | each pet) > style: the pet, tap reaction,
                        need lanes across the top and the clock at the bottom (see rim.py)
  utility slots      -> six user complications hugging the rim
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass

from . import mood, rim
from .config import Config
from .pets import rotation_order
from .render import Rendered, Strip
from .tones import Colorway, cycle_len, references, today, tone
from .wff import W, ambient_hidden, compute, condition, el, group, listing, transform

DAILY = "daily"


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


@dataclass(frozen=True)
class StyleBuild:
    """Rendered assets for one pet in one style."""

    clips: dict[str, Rendered]
    ambient_box: tuple[int, int, int, int]
    reacts: list[Strip]  # the tap reaction, pre-tinted once per palette colour


# Playback. Every animation frame redraws the whole face, so calm clips play a short burst each time they
# appear and then hold still; celebrations loop for as long as they last; the reaction plays once per tap.
BURST = dict(play="ON_VISIBLE", repeat="FALSE", loopCount=2, afterPlaying="FIRST_FRAME")
LOOP = dict(play="ON_VISIBLE", repeat="TRUE")
TAP = dict(play="TAP", repeat="FALSE", beforePlaying="HIDE", afterPlaying="HIDE")


def anim(resource: str, box, ctl: dict, *kids: ET.Element, **attrs) -> ET.Element:
    x, y, w, h = box
    return el(
        "PartAnimatedImage",
        *kids,
        el("AnimatedImage", resource=resource, format="WEBP"),
        el("AnimationController", **ctl),
        x=x,
        y=y,
        width=w,
        height=h,
        **attrs,
    )


def clip_parts(res_prefix: str, r: Rendered, tint_expr: str) -> list[ET.Element]:
    """A clip: tinted body layer under a fixed-colour detail layer, started together."""
    name = f"{res_prefix}_{r.clip.name}"
    ctl = LOOP if r.clip.state.kind == "celebrate" else BURST
    return [
        anim(f"{name}_body", r.body.box, ctl, transform("tintColor", tint_expr), tintColor="#ffffffff"),
        anim(f"{name}_detail", r.detail.box, ctl),
    ]


def reaction(res_prefix: str, reacts: list[Strip], n_pets: int) -> ET.Element:
    """Tap reaction. A tap starts only the topmost element, so it is one pre-tinted layer per colour."""
    idx = today(len(reacts), n_pets)
    parts = [[anim(f"{res_prefix}_react_{i}", s.box, TAP)] for i, s in enumerate(reacts)]
    return condition([(f"({idx} == {i})", p) for i, p in enumerate(parts[1:], 1)], parts[0])


def _pet_actor(cfg: Config, pet: str, style: str, sb: StyleBuild, n_pets: int) -> tuple[list[ET.Element], ET.Element]:
    """(awake pet + reaction elements, ambient PartImage) referencing ``pet``'s shared assets."""
    res_prefix, t = f"{pet}_{style}", tone(pet, "skin")
    cases = [(cond, clip_parts(res_prefix, sb.clips[clip], t)) for clip, cond in mood.branches(cfg)]
    awake_parts = [
        condition(cases, clip_parts(res_prefix, sb.clips["idle0"], t)),
        reaction(res_prefix, sb.reacts, n_pets),
    ]
    ax, ay, aw, ah = sb.ambient_box
    amb = el(
        "PartImage",
        el("Variant", mode="AMBIENT", target="alpha", value=255),
        el("Image", resource=f"{res_prefix}_ambient"),
        x=ax,
        y=ay,
        width=aw,
        height=ah,
        alpha=0,
    )
    return awake_parts, amb


def pet_tree(cfg: Config, pet: str, style: str, sb: StyleBuild, n_pets: int) -> ET.Element:
    """One pinned pet with its need lanes (hidden in ambient) and the clock (always shown)."""
    prefix = f"{pet}_{style}"
    actor, amb = _pet_actor(cfg, pet, style, sb, n_pets)
    awake = group(f"{prefix}_awake", ambient_hidden(), *actor, *rim.needs(cfg, style, pet, prefix))
    return group(prefix, awake, amb, rim.clock(style, pet, prefix))


def daily_tree(cfg: Config, ordered: list["PetBuild"], style: str) -> ET.Element:
    """Daily rotating pet: switches the pet actor at ``cfg.wake`` and shares one daily-toned rim."""
    n = len(ordered)
    prefix = f"{DAILY}_{style}"
    actors, ambs = zip(*(_pet_actor(cfg, p.name, style, p.styles[style], n) for p in ordered), strict=True)
    pet_idx = f"({mood.DAY} % {n})"
    actor_cond = condition([(f"({pet_idx} == {i})", list(a)) for i, a in enumerate(actors[1:], 1)], list(actors[0]))
    amb_cond = condition([(f"({pet_idx} == {i})", [a]) for i, a in enumerate(ambs[1:], 1)], [ambs[0]])
    awake = group(f"{prefix}_awake", ambient_hidden(), actor_cond, *rim.needs(cfg, style, DAILY, prefix))
    return group(prefix, awake, amb_cond, rim.clock(style, DAILY, prefix))


# --- document -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class PetBuild:
    name: str
    palette: list[Colorway]
    styles: dict[str, StyleBuild]


def watchface(cfg: Config, pets: list[PetBuild], *, defaults=None) -> ET.Element:
    """``defaults`` overrides the settings' initial values, e.g. {"pet": "ember", "style": "pixel"}."""
    d = {"pet": cfg.default_pet, "style": cfg.default_style} | (defaults or {})
    styles = list(pets[0].styles)
    by_name = {p.name: p for p in pets}
    order = rotation_order(by_name)
    ordered = [by_name[name] for name in order]
    palettes = {p.name: p.palette for p in pets}
    cyc = cycle_len(palettes)

    data = data_slots(cfg)
    assert len(data) + len(rim.SLOTS) <= 8, "WFF allows at most 8 complication slots"

    pet_options = {
        DAILY: group(
            f"pet_{DAILY}",
            listing("style", {s: daily_tree(cfg, ordered, s) for s in styles}),
        ),
        **{
            p.name: group(
                f"pet_{p.name}",
                listing("style", {s: pet_tree(cfg, p.name, s, p.styles[s], len(pets)) for s in styles}),
            )
            for p in pets
        },
    }
    option_ids = [DAILY, *(p.name for p in pets)]
    configs = el(
        "UserConfigurations",
        el(
            "ListConfiguration",
            *(el("ListOption", id=pid, displayName=f"pet_{pid}") for pid in option_ids),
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
    )
    scene = el(
        "Scene",
        *data,
        compute("energy", mood.energy(cfg)),
        compute("day", mood.day_counter(cfg, cyc)),
        *references(palettes, order),
        listing("pet", pet_options),
        *(rim.utility(i, s, option_ids, styles) for i, s in enumerate(rim.SLOTS)),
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
    s = {"app_name": "Watch Pet", "cfg_pet": "Pet", "cfg_style": "Style", f"pet_{DAILY}": "Daily"}
    s |= {f"pet_{p.name}": p.name.capitalize() for p in pets}
    s |= {f"style_{st}": st.capitalize() for st in pets[0].styles}
    s |= {f"slot_{slot.name}": slot.label for slot in rim.SLOTS}
    s |= {f"data_{m.name}": f"Pet data: {m.name}" for m in cfg.metrics if m.source in mood.FITBIT}
    return s
