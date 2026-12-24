"""Print the font inside shared-font-faces.html as base64. Needs fontTools."""
import base64, io
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables.TupleVariation import TupleVariation

WIDTHS = {".notdef": 500, "a": 400, "b": 400, "a_b": 1000, "a.one": 550, "a.two": 700}


def box(width):
    pen = TTGlyphPen(None)
    pen.moveTo((40, 0)), pen.lineTo((40, 600)), pen.lineTo((width - 40, 600)), pen.lineTo((width - 40, 0))
    pen.closePath()
    return pen.glyph()


def variation(axis, value, change):
    # Four outline points, then the four phantom points. The second of those is the advance.
    return TupleVariation({axis: (min(value, 0), value, max(value, 0))},
                          [(0, 0), (0, 0), (change, 0), (change, 0), (0, 0), (change, 0), (0, 0), (0, 0)])


font = FontBuilder(1000, isTTF=True)
font.setupGlyphOrder(list(WIDTHS))
font.setupCharacterMap({ord("a"): "a", ord("b"): "b"})
font.setupGlyf({name: box(width) for name, width in WIDTHS.items()})
font.setupHorizontalMetrics({name: (width, 40) for name, width in WIDTHS.items()})
font.setupHorizontalHeader(ascent=800, descent=-200)
font.setupNameTable({"familyName": "Shared Font Faces", "styleName": "Regular"})
font.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
font.setupPost()
font.setupFvar([("wght", 100, 400, 900, "Weight"), ("slnt", -20, 0, 0, "Slant")], [])
font.setupGvar({name: [variation("wght", 1.0, 300), variation("slnt", -1.0, 200)] for name in WIDTHS})
addOpenTypeFeaturesFromString(font.font, """
feature liga { sub a b by a_b; } liga;
feature ss01 { sub a by a.one; } ss01;
feature ss02 { sub a by a.two; } ss02;
""")
data = io.BytesIO()
font.save(data)
print(base64.b64encode(data.getvalue()).decode())
