# Text, columns, canvas and tables on stage 3213

On 1 January 2027, a combined experimental build passed 117 of 121 selected
web-platform tests on macOS arm64. The stage 3213 control passed 92. All 92
still passed. The [page list](static-3213.tsv) gives both outcomes for every
URL and identifies the nine pages that run assertions.

| Group | Pages | Stage 3213 | Combined | New passes |
| --- | ---: | ---: | ---: | ---: |
| CSS Text | 94 | 72 | 90 | 18 |
| Multiple columns | 15 | 10 | 15 | 5 |
| Canvas | 4 | 3 | 4 | 1 |
| Table borders | 8 | 7 | 8 | 1 |
| **All selected pages** | **121** | **92** | **117** | **25** |

The 25 newly passing URLs are distinct from the gains in the
[earlier layout comparisons](layout-3213.md). Eight shared layout controls
were unchanged. This comparison adds no individual patch claims to the
pending estimate and leaves the [full runs](../results/full/runs.json) unchanged.

## What changed

* Visual comparisons rose from 86 to 109 passes out of 112. Both builds
  produced byte-identical reference images for each page. Across the test
  images, 20,238 previously mismatched pixels agreed with the reference
  and no matching pixels became mismatches. Another 11,340 pixels still differed.
* Pages passing every assertion rose from six to eight out of nine.
  Of the same 246 assertions, 228 passed before and 230 after.
  `drawimage_canvas.html` now draws the expected blue pixel at (82, 82)
  in scenario 12. In `table-rules-computed-style.html`, the column rule
  follows the inline edges of cells in vertical writing.
* Both builds failed the visual tests `seg-break-transformation-018.tentative.html`,
  `seg-break-transformation-019.tentative.html` and `word-break-keep-all-001.html`.
  The same 16 assertions failed in `white-space-collapse-002.html`.

## Follow-up with local fonts and images

On the same day, the same two binaries ran [28 additional pages](fixtures-3213.tsv)
with local font and image resources. The combined build passed all 28, up
from 20. All eight gains came from tentative CSS Text tests for segment
breaks. The other 20 pages kept passing. The two sets have no URLs in common.

| Tested pages | Stage 3213 | Combined | Assertions before | Assertions after |
| --- | ---: | ---: | ---: | ---: |
| First comparison | 92/121 | 117/121 | 228/246 | 230/246 |
| CSS Text with CSSFW fonts | 9/17 | 17/17 | 72/126 | 126/126 |
| Canvas with image resources | 6/6 | 6/6 | 132/132 | 132/132 |
| Right-to-left alignment | 5/5 | 5/5 | — | — |
| **Unique pages and assertions** | **112/149** | **145/149** | **432/504** | **488/504** |

Each of the 126 font assertions on each build used the same loaded font face
before and after measurement. The canvas tests checked the loaded images.
The five alignment tests matched their references on both builds. In each
120-pixel box, the second line showed a 40-pixel glyph at offsets of 0, 40,
80, 80 and 0 pixels for left, center, right, RTL start and RTL end. All 66
additional launches exited naturally. Both builds logged texture warnings.

The 33 page gains and 56 assertion gains describe the combined build only.
The four page failures and 16 failing assertions from the first comparison
remain. The other 25 planned pages, with 41 assertions, are outside these
totals. No full-suite score or pending estimate uses these gains.

## Scope and build identities

These are results for the **combined** source trees. The individual patches
and the smaller five-patch set have no separate browser result from this run.
The five pending changes cover [anonymous item spacing](../pending/anonymousitemspace/),
[nearest-neighbor magnification](../pending/nearestmagnification/),
[segment breaks](../pending/segmentbreaks/),
[punctuation](../pending/segmentpunctuation/) and
[table borders](../pending/tableinlineedges/). Apply the segment break change
before the punctuation change. Replaying just those five on stage 3213 gives
Servo tree `62166c5042ffe9cf63dd6507a366a772626519f1`.

The measured build applied ruby emphasis, tab wrapping, Grid Lanes gap
decorations and rule colors, then select label updates, ID lookups, SVG
viewBox cloning and image color handling. The five patches above followed
in the order listed, then an EventSource change. Stylo included the gap
decoration and rule color changes. This sample gives no EventSource verdict.

| Input | Stage 3213 | Combined |
| --- | --- | --- |
| Servo tree | `28a471ba170d6470b2769efa1d81f5dbeb0f7e8e` | `97ab26b9c1e7c6ae42fe4e439bce65e454c0d15c` |
| Stylo tree | `2313c7a402918c9b15266d4639c7437ddcbc84ed` | `668ae765263440a64a159a41bff38aa9cd5ec333` |
| Binary SHA-256 | `b3b1a9ddbd4281d626c42b95703cd7fca033700e31e5ef4f145b1413cfb81f4d` | `c038ad71895bed39d7af472ef34c4a507a1245b33cb4c8b8b04dfda77885700f` |

Both builds used the [pinned WPT revision](https://github.com/web-platform-tests/wpt/tree/c154e12b61df783fb65da501f1b414c4a35db3bb)
with local fixtures, headless multiprocess mode, dummy media, libwebrtc,
an in-memory clipboard and an 800 × 600 viewport at device scale 1.
Each test and reference ran separately. The runner checked completion after
load, required two settled frames and verified all 466 natural exits.
Texture warnings appeared in both builds. This run measured correctness only.

Of 174 planned pages, 53 stayed outside the first comparison. These included 19
generated tests, four canvas tests needing background resources, five tests
needing other support files, 17 needing font MIME handling, six needing PNG
MIME handling and two SVG tests needing visible glyph checks. The follow-up
above accounts for 28 of those 53 pages and 258 of their 299 assertions.
Broader compatibility, performance and activation checks are still separate.
