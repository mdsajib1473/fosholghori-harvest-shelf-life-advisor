"""
Subset the two interface fonts to self-hosted woff2 files.

Display font: Anek Bangla by Ek Type (OFL), variable. The width axis is
pinned to 100 (normal) and dropped; the weight axis is kept, limited to
600 to 700, because every semibold or bold text uses this font.
Body font: Hind Siliguri by Indian Type Foundry (OFL), Regular only.
Hinting is dropped from both: it more than doubles the Hind Siliguri file
and modern browsers render unhinted outlines well.

Both are cut to Bangla, Basic Latin (which holds the digits) and the few
punctuation marks the interface uses. Output goes to static/vendor/fonts/.

Needs fonttools with woff2 support (pip install "fonttools[woff]"), a build
time tool only, not a runtime dependency.

Run: python scripts/make_fonts.py SOURCE_DIR
SOURCE_DIR holds the files from github.com/google/fonts, ofl/anekbangla and
ofl/hindsiliguri: AnekBangla[wdth,wght].ttf, HindSiliguri-Regular.ttf and each family's OFL.txt saved as
AnekBangla-OFL.txt and HindSiliguri-OFL.txt.
"""

import io
import shutil
import sys
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer

OUT = Path(__file__).resolve().parent.parent / "static" / "vendor" / "fonts"

# Bangla block, danda marks, joiners and the dotted circle used for
# combining marks, Basic Latin, no-break space, degree, multiplication sign,
# en dash, curly quotes, bullet, ellipsis and minus.
UNICODES = (
    "U+0020-007E,U+00A0,U+00A9,U+00B0,U+00D7,U+0964-0965,U+0980-09FE,"
    "U+200C-200D,U+2013,U+2018-201D,U+2022,U+2026,U+2212,U+25CC"
)


def subset_font(font: TTFont, target: Path) -> None:
    """Keep only the needed characters plus their shaping rules, save as woff2."""
    options = subset.Options()
    options.flavor = "woff2"
    options.layout_features = ["*"]  # Bangla conjuncts need every shaping feature.
    options.name_IDs = ["*"]  # Keep copyright and licence names (OFL).
    options.notdef_outline = True
    options.hinting = False
    subsetter = subset.Subsetter(options)
    subsetter.populate(unicodes=subset.parse_unicodes(UNICODES))
    subsetter.subset(font)
    font.flavor = "woff2"
    font.save(target)
    print(f"{target.name}: {target.stat().st_size} bytes")


def main(source: Path) -> None:
    """Build the display and body woff2 files and copy the licences."""
    OUT.mkdir(parents=True, exist_ok=True)
    anek = TTFont(source / "AnekBangla[wdth,wght].ttf")
    anek = instancer.instantiateVariableFont(anek, {"wdth": 100, "wght": (600, 700)})
    # Reload the instanced font so the subsetter sees a consistent glyph set.
    buffer = io.BytesIO()
    anek.save(buffer)
    buffer.seek(0)
    anek = TTFont(buffer)
    subset_font(anek, OUT / "anek-bangla-wght.woff2")
    subset_font(TTFont(source / "HindSiliguri-Regular.ttf"), OUT / "hind-siliguri-400.woff2")
    shutil.copy(source / "AnekBangla-OFL.txt", OUT / "OFL-anek-bangla.txt")
    shutil.copy(source / "HindSiliguri-OFL.txt", OUT / "OFL-hind-siliguri.txt")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
