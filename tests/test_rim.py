from dataclasses import replace

import pytest
from PIL import ImageFont

from watchpet import mood, rim
from watchpet.canvas import hx
from watchpet.config import load
from watchpet.pets import discover
from watchpet.tones import Tones, oklch

CFG = load()


def fredoka(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(rim.FONTS / "fredoka.ttf"), size)


def test_every_icon_is_in_the_bundled_font_and_has_pixel_art():
    assert set(rim.PIXEL_ICONS) == set(rim.ICONS)
    icons = ImageFont.truetype(str(rim.FONTS / "icons.ttf"), 24)
    for name, cp in rim.ICONS.items():
        assert icons.getmask(chr(cp)).getbbox(), f"{name} missing from icons.ttf; rerun tools/fonts.py"
    for name in (m.icon for m in CFG.metrics if m.icon):
        assert name in rim.ICONS


def test_digits_are_equal_width_so_numbers_never_jitter():
    f = fredoka(rim.NUM)
    assert len({f.getlength(d) for d in "0123456789"}) == 1


@pytest.mark.parametrize("value", [0, 7, 914, 1455, 12345, 1234567])
def test_number_width_on_the_watch_matches_the_font(value):
    for size in (rim.NUM, rim.GOAL):
        width = mood.evaluate(rim.number_px(str(value), size), {})
        assert width == pytest.approx(fredoka(size).getlength(f"{value:,}"))


def test_need_lanes_share_the_top_arc():
    assert rim.lanes(1, rim.NEED_ARC) == [rim.NEED_ARC]
    (a0, a1), (b0, b1) = rim.lanes(2, rim.NEED_ARC)
    assert a0 == rim.NEED_ARC[0] and b1 == pytest.approx(rim.NEED_ARC[1])
    assert b0 - a1 == pytest.approx(rim.LANE_GAP)


def need_state(value, goal, hour):
    m = replace(CFG.metrics[0], source="native:steps", mode="pace", curve="day")
    n = rim.Need.of(CFG, m)
    env = {"STEP_COUNT": value, "STEP_GOAL": goal, "SECONDS_IN_DAY": hour * 3600}
    return {k: mood.evaluate(getattr(n, k), env) for k in ("p", "e", "done", "has")}


def test_need_states():
    behind = need_state(600, 2746, 12)
    assert behind["p"] < behind["e"] and not behind["done"]
    reached = need_state(2770, 2746, 19.5)
    assert reached["done"] and reached["p"] < 1.02  # goal reached, no second lap yet
    assert need_state(3480, 2746, 21)["p"] > 1.02  # second lap
    assert not need_state(-1, -1, 12)["has"]


def test_utility_slots_fit_the_face_and_the_slot_budget():
    fitbit = [m for m in CFG.metrics if m.source in mood.FITBIT]
    assert len(fitbit) + len(rim.SLOTS) <= 8
    for s in rim.SLOTS:
        x, y, w, h = rim.slot_box(s)
        assert x >= 0 and y >= 0 and x + w <= rim.W and y + h <= rim.W, s.name


@pytest.mark.parametrize("pet", discover().values(), ids=lambda p: p.NAME)
def test_tones_keep_their_order_for_every_palette_colour(pet):
    for c in pet.PALETTE:
        t = Tones.of(c)
        lum = {k: oklch(getattr(t, k))[0] for k in ("fill", "owe", "track", "ink", "text", "icon", "muted")}
        assert lum["track"] < lum["owe"] < lum["fill"] < lum["ink"], c
        assert lum["icon"] < lum["text"], c
        assert abs(oklch(t.fill)[2] - oklch(hx(c))[2]) < 3 or oklch(hx(c))[1] < 0.03, f"{c}: fill drifted off-hue"


def test_reward_is_the_material_tertiary():
    for c in ("#ff9fb2", "#7bd389", "#9ad1f5"):
        hue = oklch(hx(c))[2]
        assert abs((oklch(Tones.of(c).reward)[2] - hue - 60 + 180) % 360 - 180) < 4, c
