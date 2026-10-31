"""Typed view of config/watchpet.toml."""

import os
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "watchpet.toml"


@dataclass(frozen=True)
class Metric:
    name: str
    source: str
    mode: str = "pace"
    curve: str = "waking"
    weight: float = 1.0
    bands: tuple[float, ...] = (0.5, 0.8, 1.1, 1.4)
    grace: float = 0.05
    celebrate: bool = True
    icon: str = ""  # a rim.ICONS name; empty picks one from the source

    def __post_init__(self):
        assert self.mode in ("pace", "progress"), f"{self.name}: bad mode {self.mode}"
        assert self.curve in ("waking", "day"), f"{self.name}: bad curve {self.curve}"
        assert len(self.bands) == 4 and list(self.bands) == sorted(self.bands), f"{self.name}: need 4 ascending bands"


@dataclass(frozen=True)
class Config:
    wake: float
    sleep: float
    pet_scale: float
    pet_y: float
    exercise_hr: float
    milestones: tuple[float, ...]
    celebrate_window: float
    metrics: tuple[Metric, ...]
    default_pet: str = "mochi"
    default_style: str = "vector"


def load(path: Path | None = None) -> Config:
    """Read the config: ``path``, else $WATCHPET_CONFIG, else config/watchpet.toml."""
    path = path or Path(os.environ.get("WATCHPET_CONFIG", CONFIG))
    raw = tomllib.loads(path.read_text(encoding="utf-8"))
    mood = raw["mood"]
    return Config(
        wake=raw["day"]["wake"],
        sleep=raw["day"]["sleep"],
        pet_scale=raw["layout"]["pet_scale"],
        pet_y=raw["layout"]["pet_y"],
        exercise_hr=mood["exercise_hr"],
        milestones=tuple(mood["milestones"]),
        celebrate_window=mood["celebrate_window"],
        default_pet=raw["face"]["pet"],
        default_style=raw["face"]["style"],
        metrics=tuple(Metric(name=k, **{**v, "bands": tuple(v["bands"])}) for k, v in raw["metrics"].items()),
    )
