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
    env = mood.clock(hour) | {"STEP_COUNT": value, "STEP_GOAL": goal}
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
def test_tones_keep_their_order_and_hue_fidelity_for_every_colorway(pet):
    for c in pet.PALETTE:
        t = Tones.of(c)
        lum = {k: oklch(getattr(t, k))[0] for k in ("fill", "owe", "track", "ink", "text", "muted")}
        assert lum["track"] < lum["owe"] < lum["fill"] < lum["ink"], c
        s_hex, a_hex = (c, None) if isinstance(c, str) else c
        s_chr = oklch(hx(s_hex))[1]
        ref_hex = a_hex if (s_chr < 0.045 and a_hex) else s_hex
        hue_diff = abs((oklch(t.fill)[2] - oklch(hx(ref_hex))[2] + 180) % 360 - 180)
        assert hue_diff < 5 or oklch(hx(ref_hex))[1] < 0.03, f"{c}: fill drifted off-hue"
        # Earned reward always contrasts noticeably in hue against the active need bar.
        rew_diff = abs((oklch(t.reward)[2] - oklch(t.fill)[2] + 180) % 360 - 180)
        assert rew_diff >= 28 or oklch(t.fill)[1] < 0.05, f"{c}: reward lacks hue separation from fill"


def test_crimson_stays_rich_and_silver_livery_promotes_accent():
    crimson = Tones.of(("#ef233c", "#ffd166"))
    assert oklch(crimson.fill)[1] >= 0.20  # stays vivid crimson, never bleached to pastel salmon
    silver = Tones.of(("#dce3ee", "#00d2be"))
    assert oklch(silver.skin)[1] < 0.03  # body stays crisp neutral silver
    assert abs((oklch(silver.fill)[2] - oklch(hx("#00d2be"))[2] + 180) % 360 - 180) < 3


def test_preview_renders_rim_composited_sheet_and_cheer_gifs(tmp_path):
    from watchpet.build import render_all
    from watchpet.preview import write

    paths = write(render_all(CFG, only={"apex"}), tmp_path)
    names = {p.name for p in paths}
    assert {
        "sheet.png",
        "palettes.png",
        "apex_vector.gif",
        "apex_pixel.gif",
        "apex_cheers_vector.gif",
        "apex_cheers_pixel.gif",
    } == names
    assert all(p.stat().st_size > 0 for p in paths)


def test_daily_rotation_visits_every_pet_and_palette_pair_and_syncs_tones():
    from watchpet.pets import rotation_order
    from watchpet.tones import color_slot, cycle_len, references, today

    pets = {name: mod.PALETTE for name, mod in discover().items()}
    order = rotation_order(pets)
    assert set(order) == set(pets) and len(order) == len(pets)
    cyc = cycle_len(pets)

    seen_pairs = set()
    for slot in range(cyc):
        pet = order[slot % len(order)]
        c_idx = mood.evaluate(today(len(pets[pet]), len(pets)), {"REFERENCE.day": slot + 1})
        assert c_idx == color_slot(slot, len(pets[pet]), len(pets))
        seen_pairs.add((pet, c_idx))
        next_idx = mood.evaluate(today(len(pets[pet]), len(pets)), {"REFERENCE.day": ((slot + 1) % cyc) + 1})
        assert next_idx != c_idx
    assert len(seen_pairs) == sum(len(pal) for pal in pets.values())

    ref_exprs = {}
    for node in references(pets, order):
        name = node.find("Reference").attrib["name"]
        ref_exprs[name] = node.find("Transform").attrib["value"]
    for slot in range(cyc):
        pet = order[slot % len(order)]
        env = {"REFERENCE.day": slot + 1}
        assert mood.evaluate(ref_exprs["daily_fill"], env) == mood.evaluate(ref_exprs[f"{pet}_fill"], env)


def test_picker_preview_and_build_cache_key_track_inputs():
    from watchpet.build import _cache_key, _picker_preview
    from watchpet.render import Placement

    mochi = discover()["mochi"]
    im = _picker_preview(CFG, "mochi", "vector", mochi.PALETTE[0])
    assert im.size == (456, 456) and im.mode == "RGB"
    k1 = _cache_key(str(mochi.__file__), "vector", Placement(1.6, 230), 4, list(mochi.PALETTE))
    k2 = _cache_key(str(mochi.__file__), "pixel", Placement(1.6, 230), 4, list(mochi.PALETTE))
    k3 = _cache_key(str(mochi.__file__), "vector", Placement(1.5, 230), 4, list(mochi.PALETTE))
    assert len({k1, k2, k3}) == 3
