"""Contract every pet must meet. A new pet passes these or it doesn't ship."""

from dataclasses import replace

import pytest
from PIL import ImageChops

from watchpet.canvas import DESIGN, State
from watchpet.config import load
from watchpet.pets import discover
from watchpet.render import AMBIENT, STYLES, Placement, catalogue, frame

CFG = load()
PLACE = Placement(CFG.pet_scale, CFG.pet_y)
CLIPS = catalogue(len(CFG.milestones))
PETS = discover()
CASES = [(p, s, c) for p in PETS for s in STYLES for c in CLIPS]


def test_pets_declare_a_palette():
    for name, pet in PETS.items():
        assert len(pet.PALETTE) >= 2, name
        assert all(len(c) == 7 and c.startswith("#") for c in pet.PALETTE), name


@pytest.mark.parametrize(("pet", "style", "clip"), CASES, ids=lambda v: getattr(v, "name", v))
def test_clip_renders_on_both_layers_inside_the_face(pet, style, clip):
    for t in (0.0, 0.5):
        st = replace(clip.state, t=t)
        body = frame(PETS[pet], style, st, "body", PLACE)
        detail = frame(PETS[pet], style, st, "detail", PLACE)
        assert body.getbbox(), "body layer is empty"
        assert detail.getbbox(), "detail layer is empty (no face?)"
        x0, y0, x1, y1 = body.getbbox()
        assert x0 > 0 and y0 > 0 and x1 < DESIGN and y1 < DESIGN, "pet touches the face edge"


@pytest.mark.parametrize("pet", PETS)
@pytest.mark.parametrize("style", STYLES)
def test_body_layer_is_grey_so_it_tints(pet, style):
    im = frame(PETS[pet], style, State("idle", energy=0.75), "body", PLACE)
    r, g, b, _ = im.split()
    assert not ImageChops.difference(r, g).getbbox() and not ImageChops.difference(g, b).getbbox()


@pytest.mark.parametrize("pet", PETS)
def test_ambient_renders(pet):
    assert frame(PETS[pet], "vector", AMBIENT, "all", PLACE).getbbox()
