#!/usr/bin/env python3
"""Cuts the monogram face "Bond Seal" out of Bodoni Moda (SIL OFL 1.1, see theme/fonts).

  python3 tools/seal-font.py        writes theme/fonts/BondSeal.woff2   (needs fontTools and brotli)

The seals in the message list carry the first letter of the sender. CSS can only float that
letter from the left, so to sit in the middle of a round seal every letter has to be equally
wide. This takes the capitals and figures of Bodoni Moda (weight 600, optical size 14),
gives each the same advance of 0.6 em, the width of Geist Mono, which stands in for any
letter missing here, and centres the drawing in it. Nothing else is changed.
"""
from pathlib import Path

from fontTools import subset
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

FONTS = Path(__file__).resolve().parent.parent / "theme" / "fonts"
KEEP = [c for c in range(0x30, 0x3A)] + [c for c in range(0x41, 0x5B)] + [0x26, 0x3F] + \
       [c for c in range(0xC0, 0xDF) if c != 0xD7] + \
       [c for c in range(0x100, 0x180)] + [0x1E9E]


def main():
    font = instantiateVariableFont(TTFont(FONTS / "BodoniModa-Variable.woff2"), {"wght": 600, "opsz": 14})
    upper = {c for c in KEEP if c in font.getBestCmap() and chr(c).upper() == chr(c)}
    opts = subset.Options(layout_features=[], name_IDs=[1, 2, 3, 4, 6], notdef_outline=True, hinting=False,
                          drop_tables=["STAT", "MVAR", "HVAR", "avar", "gasp", "DSIG"])
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=sorted(upper))
    sub.subset(font)

    width = round(font["head"].unitsPerEm * 0.6)
    glyphs, glyf, hmtx = font.getGlyphSet(), font["glyf"], font["hmtx"]
    drawn = {}
    for name in font.getGlyphOrder():
        rec = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(rec)
        g = glyf[name]
        if g.numberOfContours == 0 or not hasattr(g, "xMin"):
            drawn[name] = (TTGlyphPen(None).glyph(), 0)
            continue
        dx = round((width - (g.xMax - g.xMin)) / 2 - g.xMin)
        pen = TTGlyphPen(None)
        rec.replay(TransformPen(pen, (1, 0, 0, 1, dx, 0)))
        drawn[name] = (pen.glyph(), g.xMin + dx)
    for name, (glyph, lsb) in drawn.items():
        glyf[name] = glyph
        hmtx[name] = (width, lsb)
    font["hhea"].advanceWidthMax = width
    font["post"].isFixedPitch = 1
    for table in ("fpgm", "prep", "cvt ", "kern", "GPOS", "GSUB", "GDEF", "hdmx", "VDMX", "LTSH"):
        if table in font:
            del font[table]
    for rec in font["name"].names:
        text = {1: "Bond Seal", 2: "Regular", 3: "Bond Seal 1.0", 4: "Bond Seal", 6: "BondSeal-Regular"}.get(rec.nameID)
        if text:
            rec.string = text
    font.flavor = "woff2"
    out = FONTS / "BondSeal.woff2"
    font.save(out)
    print(out.name, out.stat().st_size, "bytes,", len(upper), "characters")


if __name__ == "__main__":
    main()
