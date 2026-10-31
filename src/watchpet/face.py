"""Assemble the Watch Face Format document.

Scene, back to front:
  hidden data slots  -> publish metric values as [REFERENCE.<metric>_v/_g]
  energy node        -> publishes [REFERENCE.energy]
  tone nodes         -> publish each pet's colours for today as [REFERENCE.<pet>_<tone>] (see tones.py)
  pet                -> ListConfiguration pet > style: the pet (Condition picks the clip; TAP plays react),
                        its need lanes across the top and the clock at the bottom (see rim.py)
  utility slots      -> six user complications hugging the rim
"""

import xml.etree.ElementTree as ET
from dataclasses import dataclass

from . import mood, rim
from .config import Config
from .render import Rendered, Strip
from .tones import references, today, tone
from .wff import W, ambient_hidden, compute, condition, el, group, listing, transform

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
BURST = dict(play="ON_VISIBLE", repeat="FALSE", loopCount=3, afterPlaying="FIRST_FRAME")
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


def clip_parts(prefix: str, r: Rendered, tint_expr: str) -> list[ET.Element]:
    """A clip: tinted body layer under a fixed-colour detail layer, started together."""
    name = f"{prefix}_{r.clip.name}"
    ctl = LOOP if r.clip.state.kind == "celebrate" else BURST
    return [
        anim(f"{name}_body", r.body.box, ctl, transform("tintColor", tint_expr), tintColor="#ffffffff"),
        anim(f"{name}_detail", r.detail.box, ctl),
    ]


def reaction(prefix: str, reacts: list[Strip]) -> ET.Element:
    """Tap reaction. A tap starts only the topmost element, so it is one pre-tinted layer per colour."""
    n = len(reacts)
    parts = [[anim(f"{prefix}_react_{i}", s.box, TAP)] for i, s in enumerate(reacts)]
    return condition([(f"({today(n)} == {i})", p) for i, p in enumerate(parts[1:], 1)], parts[0])


def pet_tree(cfg: Config, pet: str, style: str, sb: StyleBuild) -> ET.Element:
    """The pet with its need lanes (hidden in ambient) and the clock (always shown)."""
    prefix, t = f"{pet}_{style}", tone(pet, "skin")
    cases = [(cond, clip_parts(prefix, sb.clips[clip], t)) for clip, cond in mood.branches(cfg)]
    awake = group(
        f"{prefix}_awake",
        ambient_hidden(),
        condition(cases, clip_parts(prefix, sb.clips["idle0"], t)),
        reaction(prefix, sb.reacts),  # the topmost tappable element: a tap starts only that one
        *rim.needs(cfg, style, pet, prefix),  # above the reaction, so its glow never veils the rim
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
    return group(prefix, awake, amb, rim.clock(style, pet, prefix))


# --- document -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class PetBuild:
    name: str
    palette: list[str]
    styles: dict[str, StyleBuild]


def watchface(cfg: Config, pets: list[PetBuild], *, defaults=None) -> ET.Element:
    """``defaults`` overrides the settings' initial values, e.g. {"pet": "ember", "style": "pixel"}."""
    d = {"pet": cfg.default_pet, "style": cfg.default_style} | (defaults or {})
    styles = list(pets[0].styles)
    data = data_slots(cfg)
    assert len(data) + len(rim.SLOTS) <= 8, "WFF allows at most 8 complication slots"
    pet_options = {
        p.name: group(
            f"pet_{p.name}",
            listing("style", {s: pet_tree(cfg, p.name, s, p.styles[s]) for s in styles}),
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
    )
    scene = el(
        "Scene",
        *data,
        compute("energy", mood.energy(cfg)),
        *references({p.name: p.palette for p in pets}),
        listing("pet", pet_options),
        *(rim.utility(i, s, [p.name for p in pets], styles) for i, s in enumerate(rim.SLOTS)),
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
    s = {"app_name": "Watch Pet", "cfg_pet": "Pet", "cfg_style": "Style"}
    s |= {f"pet_{p.name}": p.name.capitalize() for p in pets}
    s |= {f"style_{st}": st.capitalize() for st in pets[0].styles}
    s |= {f"slot_{slot.name}": slot.label for slot in rim.SLOTS}
    s |= {f"data_{m.name}": f"Pet data: {m.name}" for m in cfg.metrics if m.source in mood.FITBIT}
    return s
