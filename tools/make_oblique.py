"""Create a synthetic oblique (italic) face from DejaVu Sans.

DejaVu ships no oblique in this sandbox; a shear transform gives a readable
italic for emphasis without inventing glyphs.
"""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.transformPen import TransformPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.misc.transform import Transform


def make(src, dst, skew=0.20):
    font = TTFont(src)
    glyf = font["glyf"]
    for name in font.getGlyphOrder():
        glyph = glyf[name]
        if glyph.numberOfContours == 0:
            continue
        pen = TransformPen(RecordingPen(), Transform().skew(skew))
        glyph.draw(pen, glyf)
        glyph.recalcBounds(glyf)
    # Give the derived face its own PostScript name so reportlab does not
    # collapse it onto the original DejaVu Sans face when embedding.
    name_table = font["name"]
    name_table.setName("DejaVu Sans Oblique", 1, 1, 0, 0)
    name_table.setName("DejaVu Sans Oblique", 4, 1, 0, 0)
    name_table.setName("DejaVuSans-Oblique", 6, 1, 0, 0)
    name_table.setName("DejaVu Sans Oblique", 1, 3, 1, 0x409)
    name_table.setName("DejaVu Sans Oblique", 4, 3, 1, 0x409)
    name_table.setName("DejaVuSans-Oblique", 6, 3, 1, 0x409)
    name_table.setName("DejaVu Sans", 16, 3, 1, 0x409)
    name_table.setName("Regular Oblique", 17, 3, 1, 0x409)
    font.save(dst)


if __name__ == "__main__":
    make(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 0.20)
    print("wrote", sys.argv[2])
