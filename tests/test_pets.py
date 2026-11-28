"""Contract every pet must meet. A new pet passes these or it doesn't ship."""

from dataclasses import replace
from itertools import pairwise

import pytest
from PIL import ImageChops

from watchpet.canvas import DESIGN, State
from watchpet.config import load
from watchpet.pets import discover
from watchpet.render import AMBIENT, STYLES, Placement, catalogue, frame

CFG = load()
PLACE = Placement(CFG.pet_scale, CFG.pet_y)
CLIPS = catalogue(len(CFG.milestones))
CHEERS = [c for c in CLIPS if c.state.kind == "celebrate"]
PETS = discover()
CASES = [(p, s, c) for p in PETS for s in STYLES for c in CLIPS]


def test_pets_declare_a_palette():
    for name, pet in PETS.items():
        assert len(pet.PALETTE) >= 2, name
        assert all(len(c) == 7 and c.startswith("#") for c in pet.PALETTE), name


@pytest.mark.parametrize(("pet", "style", "clip"), CASES, ids=lambda v: getattr(v, "name", v))
def test_clip_renders_on_both_layers_within_stage_bounds(pet, style, clip):
    for t in (0.0, 0.25, 0.5, 0.75):
        st = replace(clip.state, t=t)
        body = frame(PETS[pet], style, st, "body", PLACE)
        detail = frame(PETS[pet], style, st, "detail", PLACE)
        assert body.getbbox(), f"body layer is empty at t={t}"
        assert detail.getbbox(), f"detail layer is empty at t={t}"
        x0, y0, x1, y1 = body.getbbox()
        assert x0 >= 20 and y0 >= 36 and x1 <= DESIGN - 20 and y1 <= 388, (
            f"body box {(x0, y0, x1, y1)} at t={t} crowds the rim or clock"
        )
        if pet not in ("mochi", "ember"):
            dx0, dy0, dx1, dy1 = detail.getbbox()
            assert dx0 >= 20 and dy0 >= 36 and dx1 <= DESIGN - 20 and dy1 <= 388, (
                f"detail box {(dx0, dy0, dx1, dy1)} at t={t} crowds the rim or clock"
            )


@pytest.mark.parametrize("pet", PETS)
@pytest.mark.parametrize("style", STYLES)
def test_celebration_tiers_escalate_visibly(pet, style):
    renders = [
        frame(PETS[pet], style, replace(c.state, t=0.25), "all", PLACE)
        for c in sorted(CHEERS, key=lambda c: c.state.tier)
    ]
    for prev, curr in pairwise(renders):
        diff = ImageChops.difference(prev, curr)
        assert any(ch.getbbox() for ch in diff.split()), f"{pet}/{style} has identical adjacent cheer tiers"


@pytest.mark.parametrize("pet", PETS)
@pytest.mark.parametrize("style", STYLES)
def test_body_layer_is_grey_so_it_tints(pet, style):
    im = frame(PETS[pet], style, State("idle", energy=0.75), "body", PLACE)
    r, g, b, _ = im.split()
    assert not ImageChops.difference(r, g).getbbox() and not ImageChops.difference(g, b).getbbox()


@pytest.mark.parametrize("pet", PETS)
def test_ambient_renders(pet):
    assert frame(PETS[pet], "vector", AMBIENT, "all", PLACE).getbbox()
