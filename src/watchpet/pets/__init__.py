"""Pet registry: every module in this package that defines NAME, PALETTE and draw() is a pet."""

import importlib
import pkgutil
from collections.abc import Iterable
from types import ModuleType

# Genre-interleaved daily rotation ring so consecutive days vary silhouette and mood.
ROTATION = (
    "mochi",
    "apex",
    "moka",
    "orbit",
    "swish",
    "bonsai",
    "spin",
    "lean",
    "drip",
    "origami",
    "redline",
    "beacon",
    "ember",
    "tempo",
)


def discover() -> dict[str, ModuleType]:
    pets = {}
    for info in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{info.name}")
        if all(hasattr(mod, a) for a in ("NAME", "PALETTE", "draw")):
            pets[mod.NAME] = mod
    return dict(sorted(pets.items()))


def rotation_order(names: Iterable[str]) -> list[str]:
    """Curated interleaved order for known pets, plus any newly discovered pets appended alphabetically."""
    known = set(names)
    head = [p for p in ROTATION if p in known]
    tail = sorted(known - set(head))
    return head + tail
