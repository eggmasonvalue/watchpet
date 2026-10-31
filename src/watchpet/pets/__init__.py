"""Pet registry: every module in this package that defines NAME, PALETTE and draw() is a pet."""

import importlib
import pkgutil
from types import ModuleType


def discover() -> dict[str, ModuleType]:
    pets = {}
    for info in pkgutil.iter_modules(__path__):
        mod = importlib.import_module(f"{__name__}.{info.name}")
        if all(hasattr(mod, a) for a in ("NAME", "PALETTE", "draw")):
            pets[mod.NAME] = mod
    return dict(sorted(pets.items()))
