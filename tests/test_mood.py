from dataclasses import replace

import pytest

from watchpet import mood
from watchpet.config import Metric, load

CFG = load()
GOAL = 2746


def clip(hour, cal=None, hr=70, cfg=CFG):
    metrics = {"calories": (cal, GOAL)} if cal is not None else None
    return mood.select(cfg, mood.Day(hour, hr, metrics))[0]


def test_night_is_asleep_regardless_of_activity():
    assert clip(4.9, cal=5000) == "asleep"
    assert clip(22.0, cal=5000) == "asleep"


def test_no_data_is_neutral():
    assert clip(12) == "idle2"


def test_pace_levels_rise_with_activity():
    noon = [clip(12, cal=GOAL * 0.5 * f) for f in (0.5, 0.8, 0.95, 1.05, 1.3)]
    assert noon == ["idle0", "idle1", "idle2", "idle3", "idle4"]


def test_celebrations_escalate_and_end():
    window = CFG.celebrate_window
    for tier, m in enumerate(CFG.milestones, start=1):
        assert clip(20, cal=GOAL * (m + window / 2)) == f"cheer{tier}"
    assert clip(20, cal=GOAL * (1 + window * 2)).startswith("idle")


def test_exercise_beats_mood_but_not_celebration():
    assert clip(12, cal=100, hr=CFG.exercise_hr) == "exercise"
    assert clip(20, cal=GOAL * 1.01, hr=CFG.exercise_hr) == "cheer1"


def test_energy_is_weighted_mean_of_available_metrics():
    cfg = replace(CFG, metrics=(*CFG.metrics, Metric("steps", "native:steps", weight=3.0)))
    day = mood.Day(12, metrics={"calories": (GOAL * 0.5 * 1.3, GOAL)})  # calories level 4, steps missing
    assert mood.select(cfg, day)[1] == pytest.approx(4, abs=0.01)
    env = day.env(cfg) | {"STEP_COUNT": 0, "STEP_GOAL": 10000}  # steps now present at level 0
    e = mood.evaluate(mood.energy(cfg), env)
    assert e == pytest.approx((1 * 4 + 3 * 0) / 4, abs=0.01)


def test_unknown_source_is_rejected():
    cfg = replace(CFG, metrics=(Metric("x", "fitbit:nope"),))
    with pytest.raises(ValueError, match="unknown source"):
        mood.energy(cfg)
