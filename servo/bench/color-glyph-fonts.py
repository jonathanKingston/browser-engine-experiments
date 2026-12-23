"""Build small fonts that cover the paints of COLR version 1, and fonts that try to break them.

Usage: color-glyph-fonts.py DIRECTORY

Needs fontTools. The outlines are simple shapes made here, so the fonts need no license. Each font
comes with a JSON file that maps every character to what it shows.
"""
import json
from pathlib import Path
import sys

from fontTools.colorLib.builder import buildCOLR, buildCPAL
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.ttGlyphPen import TTGlyphPen
from fontTools.ttLib.tables import otTables as ot
from fontTools.ttLib.tables.TupleVariation import TupleVariation
from fontTools.ttLib.tables.otTables import CompositeMode, ExtendMode, PaintFormat as P
from fontTools.varLib.models import VariationModel
from fontTools.varLib.varStore import OnlineVarStoreBuilder

UPEM = 1000
PALETTE = [(0.9, 0.1, 0.1, 1), (0.1, 0.6, 0.2, 1), (0.1, 0.2, 0.9, 1), (1, 0.8, 0, 1), (0, 0, 0, 0.5)]
DARK = [(1, 0.6, 0.6, 1), (0.6, 1, 0.6, 1), (0.6, 0.6, 1, 1), (1, 1, 0.6, 1), (1, 1, 1, 0.5)]
RED, GREEN, BLUE, YELLOW, SHADE, TEXT = 0, 1, 2, 3, 4, 0xFFFF


def polygon(*points):
    pen = TTGlyphPen(None)
    pen.moveTo(points[0])
    for point in points[1:]:
        pen.lineTo(point)
    pen.closePath()
    return pen.glyph()


def circle(x, y, r):
    pen = TTGlyphPen(None)
    k = r * 0.4142
    pen.moveTo((x + r, y))
    for a, b, c in [((r, -k), (k, -r), (0, -r)), ((-k, -r), (-r, -k), (-r, 0)),
                    ((-r, k), (-k, r), (0, r)), ((k, r), (r, k), (r, 0))]:
        pen.qCurveTo(*((x + dx, y + dy) for dx, dy in (a, b, c)))
    pen.closePath()
    return pen.glyph()


def outlines():
    return {
        "square": polygon((100, 0), (100, 800), (900, 800), (900, 0)),
        "circle": circle(500, 400, 400),
        "triangle": polygon((100, 0), (500, 800), (900, 0)),
        "small": polygon((300, 200), (300, 600), (700, 600), (700, 200)),
        "dot": circle(500, 400, 150),
        "empty": TTGlyphPen(None).glyph(),
    }


def solid(color, alpha=1.0):
    return {"Format": P.PaintSolid, "PaletteIndex": color, "Alpha": alpha}


def glyph(name, paint):
    return {"Format": P.PaintGlyph, "Glyph": name, "Paint": paint}


def layers(*paints):
    return {"Format": P.PaintColrLayers, "Layers": list(paints)}


def line(*stops, extend="pad"):
    return {"Extend": extend, "ColorStop": [
        {"StopOffset": offset, "PaletteIndex": color, "Alpha": alpha[0] if alpha else 1.0}
        for offset, color, *alpha in stops]}


THREE = [(0, RED), (0.5, YELLOW), (1, BLUE)]


def linear(stops=THREE, extend="pad", p0=(100, 0), p1=(900, 0), p2=(100, 800)):
    return {"Format": P.PaintLinearGradient, "ColorLine": line(*stops, extend=extend),
            "x0": p0[0], "y0": p0[1], "x1": p1[0], "y1": p1[1], "x2": p2[0], "y2": p2[1]}


def radial(stops=THREE, extend="pad", c0=(500, 400, 0), c1=(500, 400, 400)):
    return {"Format": P.PaintRadialGradient, "ColorLine": line(*stops, extend=extend),
            "x0": c0[0], "y0": c0[1], "r0": c0[2], "x1": c1[0], "y1": c1[1], "r1": c1[2]}


def sweep(stops=THREE, extend="pad", start=0, end=360):
    return {"Format": P.PaintSweepGradient, "ColorLine": line(*stops, extend=extend),
            "centerX": 500, "centerY": 400, "startAngle": start, "endAngle": end}


def composite(mode, source, backdrop):
    return {"Format": P.PaintComposite, "SourcePaint": source, "CompositeMode": mode,
            "BackdropPaint": backdrop}


def reused(name):
    return {"Format": P.PaintColrGlyph, "Glyph": name}


def moved(kind, paint, **values):
    return {"Format": kind, "Paint": paint, **values}


def paints():
    """Every kind of paint, as a description and a paint for each character."""
    square = glyph("square", linear())
    result = {
        "solid": glyph("circle", solid(RED)),
        "solid with alpha": glyph("circle", solid(RED, 0.5)),
        "palette entry with alpha": glyph("circle", solid(SHADE)),
        "text color": glyph("circle", solid(TEXT)),
        "text color with alpha": glyph("circle", solid(TEXT, 0.5)),
        "layers": layers(glyph("square", solid(BLUE)), glyph("circle", solid(YELLOW)),
                         glyph("small", solid(TEXT))),
        "overlapping translucent layers": layers(glyph("square", solid(BLUE, 0.5)),
                                                 glyph("circle", solid(RED, 0.5))),
        "linear": square,
        "linear, short, pad": glyph("square", linear(p0=(400, 0), p1=(600, 0), p2=(400, 800))),
        "linear, repeat": glyph("square", linear(extend="repeat", p0=(400, 0), p1=(600, 0), p2=(400, 800))),
        "linear, reflect": glyph("square", linear(extend="reflect", p0=(400, 0), p1=(600, 0), p2=(400, 800))),
        "linear, rotated by third point": glyph("square", linear(p2=(500, 800))),
        "linear, stops outside 0 to 1": glyph("square", linear([(-0.5, RED), (0.5, GREEN), (1.5, BLUE)])),
        "linear, stops inside 0 to 1": glyph("square", linear([(0.3, RED), (0.7, BLUE)])),
        "linear, hard stops": glyph("square", linear([(0, RED), (0.5, RED), (0.5, BLUE), (1, GREEN)])),
        "linear, two last stops": glyph("square", linear([(0, RED), (1, BLUE), (1, GREEN)], p0=(100, 0), p1=(600, 0))),
        "linear, unsorted stops": glyph("square", linear([(1, BLUE), (0, RED), (0.5, YELLOW)])),
        "linear, to transparent": glyph("square", linear([(0, RED, 1.0), (1, BLUE, 0.0)])),
        "linear, text color": glyph("square", linear([(0, TEXT), (1, YELLOW)])),
        "linear, one stop": glyph("square", linear([(0.5, GREEN)])),
        "radial": glyph("square", radial()),
        "radial, ring": glyph("square", radial(c0=(500, 400, 200))),
        "radial, focal": glyph("square", radial(c0=(350, 500, 50))),
        "radial, cone": glyph("square", radial(c0=(250, 400, 50), c1=(700, 400, 150))),
        "radial, equal radii": glyph("square", radial(c0=(300, 400, 150), c1=(700, 400, 150))),
        "radial, repeat": glyph("square", radial(extend="repeat", c1=(500, 400, 150))),
        "radial, reflect": glyph("square", radial(extend="reflect", c1=(500, 400, 150))),
        "radial, inward": glyph("square", radial(c0=(500, 400, 400), c1=(500, 400, 100))),
        "radial, negative start radius": glyph("square", radial([(-0.5, RED), (0.2, GREEN), (1, BLUE)], c0=(500, 400, 100))),
        "radial, negative radius, repeat": glyph("square", radial([(-0.5, RED), (0.5, BLUE)], "repeat", c0=(500, 400, 50), c1=(500, 400, 250))),
        "radial, negative radius, reflect": glyph("square", radial([(-0.5, RED), (0.5, BLUE)], "reflect", c0=(500, 400, 50), c1=(500, 400, 250))),
        "sweep": glyph("circle", sweep()),
        "sweep, part, pad": glyph("circle", sweep(start=45, end=135)),
        "sweep, part, repeat": glyph("circle", sweep(start=45, end=135, extend="repeat")),
        "sweep, part, reflect": glyph("circle", sweep(start=45, end=135, extend="reflect")),
        "sweep, reversed": glyph("circle", sweep(start=270, end=90)),
        "sweep, equal angles": glyph("circle", sweep(start=90, end=90)),
        "translate": moved(P.PaintTranslate, glyph("dot", solid(RED)), dx=200, dy=-100),
        "scale": moved(P.PaintScale, square, scaleX=0.5, scaleY=1.0),
        "scale around center": moved(P.PaintScaleAroundCenter, square, scaleX=0.5, scaleY=0.25, centerX=500, centerY=400),
        "scale uniform": moved(P.PaintScaleUniform, square, scale=0.5),
        "scale uniform around center": moved(P.PaintScaleUniformAroundCenter, square, scale=0.5, centerX=500, centerY=400),
        "rotate": moved(P.PaintRotate, square, angle=20),
        "rotate around center": moved(P.PaintRotateAroundCenter, square, angle=45, centerX=500, centerY=400),
        "skew": moved(P.PaintSkew, square, xSkewAngle=20, ySkewAngle=0),
        "skew around center": moved(P.PaintSkewAroundCenter, square, xSkewAngle=20, ySkewAngle=10, centerX=500, centerY=400),
        "transform": moved(P.PaintTransform, square, Transform=(0.5, 0.2, -0.2, 0.6, 300, 100)),
        "mirror": moved(P.PaintScaleAroundCenter, glyph("triangle", linear()), scaleX=-1, scaleY=-1, centerX=500, centerY=400),
        "transformed gradient": glyph("square", moved(P.PaintRotateAroundCenter, linear(), angle=45, centerX=500, centerY=400)),
        "nested clips": glyph("circle", glyph("triangle", linear())),
        "clipped layers": glyph("circle", layers(glyph("square", solid(BLUE)), glyph("triangle", radial()))),
        "clipped transform": glyph("circle", moved(P.PaintRotateAroundCenter, glyph("small", solid(GREEN)), angle=30, centerX=500, centerY=400)),
        "reused glyph": moved(P.PaintScaleUniformAroundCenter, reused("layers"), scale=0.6, centerX=500, centerY=400),
    }
    for mode in CompositeMode:
        result[f"composite {mode.name}"] = composite(mode, glyph("circle", solid(YELLOW, 0.8)), glyph("triangle", solid(BLUE, 0.8)))
    result["composite in layers"] = layers(glyph("square", solid(GREEN)), composite(
        CompositeMode.SRC_IN, linear(), glyph("circle", solid(RED))))
    result["clip box"] = glyph("square", linear())
    result["no color glyph"] = None
    result["only version 0"] = None
    result["both versions"] = glyph("circle", solid(GREEN))
    return result


def nested(depth, paint, step=lambda paint: moved(P.PaintTranslate, paint, dx=1, dy=0)):
    for _ in range(depth):
        paint = step(paint)
    return paint


def hostile():
    square = glyph("square", solid(RED))
    return {
        "reference": square,
        "cycle to itself": reused("cycle to itself"),
        "cycle of two, first": layers(square, reused("cycle of two, second")),
        "cycle of two, second": layers(square, reused("cycle of two, first")),
        "60 deep": nested(60, square),
        "200 deep": nested(200, square),
        "40 nested clips": nested(40, solid(RED), lambda paint: glyph("square", paint)),
        "30 nested blends": nested(30, square, lambda paint: composite(CompositeMode.MULTIPLY, square, paint)),
        # Reused glyphs multiply the work in a small font.
        "250 layers": layers(*[glyph("circle" if i % 2 else "square", solid(i % 4, 0.5)) for i in range(250)]),
        "10,000 layers": layers(*[reused("250 layers")] * 40),
        "1,000,000 layers": layers(*[reused("10,000 layers")] * 100),
        "250 gradients": layers(*[glyph("square", radial(c0=(300 + i, 400, 10))) for i in range(250)]),
        "7,500 gradients": layers(*[reused("250 gradients")] * 30),
        "100 blends": layers(*[composite(CompositeMode.XOR, glyph("circle", solid(i % 4)), square) for i in range(100)]),
        "3,000 blends": layers(*[reused("100 blends")] * 30),
        "8,000 stops": glyph("square", linear([(i / 8000, i % 4) for i in range(8000)])),
        "2,000,000 stops": layers(*[reused("8,000 stops")] * 250),
        "huge scale": nested(20, square, lambda paint: moved(P.PaintScaleUniform, paint, scale=1.99)),
        "larger scale": nested(60, square, lambda paint: moved(P.PaintTransform, paint, Transform=(32000, 0, 0, 32000, 0, 0))),
        "tiny scale": nested(20, square, lambda paint: moved(P.PaintScaleUniform, paint, scale=0.01)),
        "zero scale": moved(P.PaintScaleUniform, square, scale=0),
        "zero transform": moved(P.PaintTransform, square, Transform=(0, 0, 0, 0, 0, 0)),
        "singular transform": moved(P.PaintTransform, square, Transform=(1, 1, 1, 1, 0, 0)),
        "right angle skew": moved(P.PaintSkew, square, xSkewAngle=90, ySkewAngle=0),
        "singular brush transform": glyph("square", moved(P.PaintScaleUniform, linear(), scale=0)),
        "bad palette index": layers(glyph("square", solid(BLUE)), glyph("circle", solid(500))),
        "bad palette index in gradient": layers(glyph("square", solid(BLUE)), glyph("circle", linear([(0, RED), (1, 500)]))),
        "gradient between equal points": glyph("square", linear(p1=(100, 0))),
        "gradient with parallel third point": glyph("square", linear(p2=(500, 0))),
        "radial with equal circles": glyph("square", radial(c0=(500, 400, 100), c1=(500, 400, 100))),
        "radial with zero radii": glyph("square", radial(c0=(300, 400, 0), c1=(700, 400, 0))),
        "stops at one offset": glyph("square", linear([(0.5, RED), (0.5, BLUE)])),
        "stops at one offset, repeat": glyph("square", linear([(0.5, RED), (0.5, BLUE)], "repeat")),
        "unbounded": solid(RED),
        "unbounded with glyph": layers(solid(BLUE), square),
        "unbounded with clip box": solid(RED),
        "huge clip box": solid(RED),
        "empty outline": glyph("empty", solid(RED)),
        "reused glyph without paint": reused("square"),
        "good glyph after all": layers(glyph("square", solid(YELLOW)), glyph("circle", solid(TEXT))),
    }


class Variations:
    """Collects how much values change at the end of the `wght` axis."""

    def __init__(self):
        self.builder = OnlineVarStoreBuilder(["wght"])
        self.builder.setModel(VariationModel([{}, {"wght": 1}]))
        self.indices = []

    def add(self, *deltas):
        """Returns the index of the first value. The paint uses the following ones as well."""
        base = len(self.indices)
        self.indices.extend(self.builder.storeMasters([0, delta])[1] for delta in deltas)
        return base

    def paint(self, paint, *deltas):
        """The variable form of a paint. Its format always is the next number."""
        return {**paint, "Format": paint["Format"] + 1, "VarIndexBase": self.add(*deltas)}


def variable(variations):
    fixed = 1 << 16
    f2dot14 = 1 << 14
    gradient = linear()
    # The delta of an alpha and that of an offset are both in 2.14 format.
    for stop, delta in zip(gradient["ColorLine"]["ColorStop"], (0, 0.4, 0)):
        stop["VarIndexBase"] = variations.add(round(delta * f2dot14), 0)
    square = glyph("square", solid(RED))
    small = glyph("small", solid(BLUE))
    return {
        "variable outline": glyph("variable", solid(RED)),
        "variable alpha": glyph("square", variations.paint(solid(RED), round(-0.7 * f2dot14))),
        "variable linear": glyph("square", variations.paint(gradient, 0, 0, 0, 400, 0, 0)),
        "variable translate": layers(square, variations.paint(
            moved(P.PaintTranslate, small, dx=0, dy=0), 200, 200)),
        "variable scale": layers(square, variations.paint(
            moved(P.PaintScaleAroundCenter, small, scaleX=1, scaleY=1, centerX=500, centerY=400),
            round(0.5 * f2dot14), round(-0.5 * f2dot14), 0, 0)),
        "variable rotate": layers(square, variations.paint(
            moved(P.PaintRotateAroundCenter, small, angle=0, centerX=500, centerY=400),
            round(45 / 180 * f2dot14), 0, 0)),
        "variable transform": layers(square, {
            "Format": P.PaintVarTransform, "Paint": small, "Transform": {
                "xx": 1, "yx": 0, "xy": 0, "yy": 1, "dx": 0, "dy": 0,
                "VarIndexBase": variations.add(0, 0, round(0.5 * fixed), 0, 0, -100 * fixed)}}),
    }


def build(path, paints, clip_boxes, version_0=(), variations=None):
    shapes = outlines()
    if variations:
        shapes["variable"] = shapes["small"]
    shapes = {".notdef": shapes["empty"], "space": shapes["empty"], **shapes}
    names = list(paints)
    # The outline that a browser without COLR version 1 paints.
    glyphs = {**shapes, **{name: shapes["small"] for name in names}}
    characters = {name: chr(0x4E00 + index) for index, name in enumerate(names)}
    font = FontBuilder(UPEM, isTTF=True)
    font.setupGlyphOrder(list(glyphs))
    font.setupCharacterMap({0x20: "space", ord("X"): "triangle",
                            **{ord(character): name for name, character in characters.items()}})
    font.setupGlyf(glyphs)
    # The left side bearing has to match the outline. Otherwise the outline moves.
    font.setupHorizontalMetrics({
        name: (UPEM, getattr(font.font["glyf"][name], "xMin", 0)) for name in glyphs})
    font.setupHorizontalHeader(ascent=900, descent=-100)
    font.setupNameTable({"familyName": path.stem, "styleName": "Regular"})
    font.setupOS2(sTypoAscender=900, sTypoDescender=-100, usWinAscent=900, usWinDescent=100)
    font.setupPost(keepGlyphNames=False)
    order = {name: index for index, name in enumerate(glyphs)}
    color = {name: paint for name, paint in paints.items() if paint}
    color.update({name: [("square", RED), ("dot", TEXT)] for name in version_0 if name not in color})
    font.font["COLR"] = buildCOLR(color, glyphMap=order, clipBoxes=clip_boxes,
                                  allowLayerReuse=False, **variation_store(variations))
    table = font.font["COLR"].table
    for name in version_0:
        if name in paints and paints[name]:
            # The builder puts each glyph in one version, so describe this one twice.
            base = ot.BaseGlyphRecord()
            base.BaseGlyph, base.FirstLayerIndex, base.NumLayers = name, 0, 2
            table.BaseGlyphRecordArray.BaseGlyphRecord.append(base)
            table.BaseGlyphRecordArray.BaseGlyphRecord.sort(key=lambda record: order[record.BaseGlyph])
            table.BaseGlyphRecordCount = len(table.BaseGlyphRecordArray.BaseGlyphRecord)
    font.font["CPAL"] = buildCPAL([PALETTE, DARK], paletteTypes=[1, 2])
    if variations:
        font.setupFvar([("wght", 0, 0, 1000, "Weight")], [])
        # Move the right side of the glyph, but not its phantom points.
        moves = [(0, 0), (0, 0), (200, 0), (200, 0)] + [(0, 0)] * 4
        font.setupGvar({"variable": [TupleVariation({"wght": (0, 1, 1)}, moves)]})
    font.save(path)
    path.with_suffix(".json").write_text(json.dumps({characters[name]: name for name in names}, indent=1) + "\n")


def variation_store(variations):
    if not variations:
        return {}
    store = variations.builder.finish()
    mapping = store.optimize()
    index_map = ot.DeltaSetIndexMap()
    index_map.mapping = [mapping[index] for index in variations.indices]
    return {"varStore": store, "varIndexMap": index_map}


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.setrecursionlimit(10_000)
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=True)
    build(out / "color-glyphs.ttf", paints(), {"clip box": (200, 100, 700, 700)}, ["only version 0", "both versions"])
    build(out / "color-glyphs-hostile.ttf", hostile(), {
        "unbounded with clip box": (100, 0, 900, 800), "huge clip box": (-32768, -32768, 32767, 32767)})
    variations = Variations()
    build(out / "color-glyphs-variable.ttf", variable(variations), {}, variations=variations)


if __name__ == "__main__":
    main()
