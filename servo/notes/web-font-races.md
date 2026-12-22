# Web font races

The stage 846 full run lost three rendering pages. None of the losses comes from stages 826–846. The `svgfontcache` and `fontloadevent` stages fix the first two pages.

* `svg/text/reftests/textpath-shape-001.svg` painted with the fallback font. The SVG font resolver kept its first lookup after the web font arrived.
* `mathml/presentation-markup/spaces/space-like-002.html` measured the fallback font from its `load` handler. Servo fired `load` without waiting for web fonts, so all six assertions failed together.
* `html/canvas/element/manual/wide-gamut-canvas/canvas-display-p3-drawImage-ImageBitmap-Blob.html` starts 208 fetches at once. If the server's listen queue overflows, one refused connection ends the harness early. These stages don't change that. The remaining assertion failures are missing Display P3 support.

Runs with a failure, out of 30 each, on Linux x86_64. The loaded runs shared the four cores with six busy loops.

| Page | `wdcaret` idle | `wdcaret` loaded | `fontloadevent` idle | `fontloadevent` loaded |
|---|---:|---:|---:|---:|
| `space-like-002.html` | 8 | 1 | 0 | 0 |
| `textpath-shape-001.svg` | 13 | 6 | 0 | 0 |

The saved pair covers 1,760 pages, mostly fonts, SVG text, MathML, loading and unloading. It gained three pages and lost no page or assertion. Two of the gains are not credited to these stages: `multiple-content-disposition.tentative.any.html` doesn't involve fonts, and `mo-lspace-rspace-with-positive-scriptlevel.html` measures its font while parsing and still fails intermittently on both builds.
