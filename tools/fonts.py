"""Prepare the face's fonts from upstream sources. Outputs are committed; rerun only to change them.

    uv run --with fonttools python tools/fonts.py

face/res/font/
  fredoka.ttf  Fredoka fixed at SemiBold, with equal-width digits so numbers and the clock never jitter
               and layout can compute text widths exactly
  pixel.ttf    Press Start 2P, unmodified (pixel-exact at multiples of 8)
  icons.ttf    Material Symbols Rounded, filled, subset to rim.ICONS
Licences are in face/licenses/.
"""

import sys
import urllib.request
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from watchpet.rim import ICONS  # noqa: E402

CACHE = ROOT / ".cache" / "fonts"
OUT = ROOT / "face" / "res" / "font"
GF = "https://raw.githubusercontent.com/google/fonts/main/ofl"
SOURCES = {
    "fredoka": f"{GF}/fredoka/Fredoka%5Bwdth%2Cwght%5D.ttf",
    "pixel": f"{GF}/pressstart2p/PressStart2P-Regular.ttf",
    "icons": "https://github.com/google/material-design-icons/raw/master/variablefont/"
    "MaterialSymbolsRounded%5BFILL,GRAD,opsz,wght%5D.ttf",
}


def fetch(name: str) -> Path:
    path = CACHE / f"{name}.ttf"
    if not path.exists():
        CACHE.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(SOURCES[name], path)
    return path


def rename(font: TTFont, family: str) -> None:
    for rec in font["name"].names:
        if rec.nameID in (1, 4, 16):
            rec.string = family
        elif rec.nameID == 6:
            rec.string = family.replace(" ", "")


def tabular_digits(font: TTFont) -> None:
    """Give 0-9 the widest digit's advance, centring each glyph in its new box."""
    cmap, glyf, hmtx = font.getBestCmap(), font["glyf"], font["hmtx"]
    digits = [cmap[ord(c)] for c in "0123456789"]
    width = max(hmtx[g][0] for g in digits)
    for g in digits:
        adv, _ = hmtx[g]
        dx = (width - adv) // 2
        glyph = glyf[g]
        if glyph.isComposite():
            for comp in glyph.components:
                comp.x += dx
        else:
            glyph.coordinates.translate((dx, 0))
        glyph.recalcBounds(glyf)
        hmtx[g] = (width, glyph.xMin)


def fredoka() -> None:
    font = instancer.instantiateVariableFont(TTFont(fetch("fredoka")), {"wght": 600, "wdth": 100})
    tabular_digits(font)
    font["OS/2"].usWeightClass = 400  # the face asks for NORMAL; this file *is* the weight
    rename(font, "Watch Pet Fredoka")
    font.save(OUT / "fredoka.ttf")


def icons() -> None:
    font = instancer.instantiateVariableFont(TTFont(fetch("icons")), {"FILL": 1, "GRAD": 0, "opsz": 24, "wght": 500})
    opts = subset.Options()
    opts.layout_features = []  # codepoints only; drop the ligature table
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=list(ICONS.values()))
    sub.subset(font)
    rename(font, "Watch Pet Icons")
    font.save(OUT / "icons.ttf")


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fredoka()
    icons()
    (OUT / "pixel.ttf").write_bytes(fetch("pixel").read_bytes())
    for f in sorted(OUT.iterdir()):
        print(f"{f.relative_to(ROOT)}  {f.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
