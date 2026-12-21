# Two Linux runs reached 100/100

Both [clean confirmations](pair/summary.json) passed all 100 unique subtests of `/acid/acid3/numbered-tests.html`. They ran sequentially on Linux x86-64 with experimental features and the same binary, SHA-256 `245484f83275df3d4f4d29e84c2c80ef311f6f58c66582d858e8b78f2462b106`. The [first report](pair/first.json) and [second report](pair/second.json) are separate from the broader sample.

The [manifest](../linux-replay/manifest.json) starts at the formatted historyobjects parent through 566. These results stop at `zerometrics`, before the six layout changes. WPT is pinned to `c154e12b61df783fb65da501f1b414c4a35db3bb`. Tests, references, timeouts and expectations are unchanged.

| Linux checkpoint | Numbered | Remaining | Different pixels |
| --- | ---: | --- | ---: |
| [historyobjects](identities/acid566base.json) | 92 | 2, 46, 69, 70, 74, 77, 79, 80 | 19,728 |
| [objectchild](identities/acid566child.json) | 96 | 74, 77, 79, 80 | 12,615 |
| [objectdocs](identities/acid566docs.json) | 98 | 77, 80 | 12,880 |
| [zerometrics](identities/acid566.json) | 100 | None | 635 |

## The visual test still fails

Both WPT runs of `/acid/acid3/test.html` match the hashes of the [observed image](wpt/acid3.png) and [reference](wpt/acid3-ref.png) here. The [WPT comparison](wpt/comparison.json) counts 635 differing pixels out of 480,000. An independent [default-settings comparison](default/comparison.json) counts 1,021. The only discrepancy is the red link in the upper left. [Selectors 4](https://www.w3.org/TR/selectors-4/#link) allows a browser to treat every link as unvisited to protect browsing history. No history behavior changed. Smoothness was not measured.

## Selected WPT pages

Across the [same 429 URLs](coverage.csv), complete passes rose from 300 to 319. Chrome and Firefox pass all 19 gains, Safari passes 13. No page lost a pass or gained a harness failure at the final endpoint. The [raw comparison](controls/acid566-pair.json.gz) counted 149 assertion gains and six losses. Twelve conditional media-query assertion names disappeared, six of which had passed. All twelve replacements passed. The [review](review.csv) preserves changed and missing checks. The full WPT score stays unchanged.

The [invalid-image and resize repeats](repeats) retain three observations per stage counting the primary [controls](controls). The earlier timeout did not recur after the integrated image loader. Fallback still fails on pagehide, which the [HTML destruction steps](https://html.spec.whatwg.org/multipage/document-sequences.html#destroy-a-child-navigable) do not explicitly require. Initial SVG width remains 100 instead of 200. No full pass is credited for either case.

Run `python3 -B check.py` here to check report integrity and the score. Pillow enables pixel recounting. Repeat both confirmations on macOS before integrating any engine change.
