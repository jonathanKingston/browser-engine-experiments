# Renumbering a list after one change

[#134](https://github.com/jonathanKingston/browser-engine-experiments/issues/134) and item 3 of [#200](https://github.com/jonathanKingston/browser-engine-experiments/issues/200): inserting one `<li>` at the start of a 3,000-item list took about 100 ms. This says where that time went, what `counterinvolved` and `markerrebuild` change, and what is left.

Timings are from release builds with Servo's own settings, headless at 1024×768, on a 4-core Linux x86-64 container. `head` is the series through `hyphensproperty` and `base` is the unpatched pin `158dd1a988`. Each round runs the builds one after the other. The ratio is the median of the per-round ratios, with a 95% bootstrap interval. [`paired.py`](../bench/compare/paired.py) prints these numbers from the saved rounds in [`lists.jsonl.gz`](../bench/compare/markerrebuild/lists.jsonl.gz).

## Where the time went

The series resolves counters, list numbers and quotes in one pass over the document before boxes are built. On `head`, with the insert at the start of [`inv-listops.html`](../bench/compare/pages/inv-listops.html):

| Phase | Insert at the start | Insert at the end |
|---|---:|---:|
| Counter pass over the document | 3.9 ms | 3.4 ms |
| Rebuilding boxes | 58 ms | 1.4 ms |
| Layout | 21 ms | 0.6 ms |
| Stacking context tree | 19 ms | 2.5 ms |

The pass itself is a small part. The cost was what it asked for: each of the 3,000 items with a new number got damage that rebuilds its whole box, and that damage reached the list and the root, so the box tree was built again from the top.

The unpatched pin takes 3.9 ms for the same insert because it does not number list items after the first layout at all. Every marker of a list built from script reads “0.” there, so it has nothing to redo.

## What changed

`counterinvolved` narrows when the pass runs. On a page with any counter text, a change to the boxes of any element started the pass. It now keeps the set of elements that changed or showed a counter or a quote in the last pass, with their ancestors. The pass runs when a changed element is in that set, or when its new styles make it a list item, change a counter or the quote depth, or show one. A block appended beside the list, or one that toggles `display`, no longer starts it.

`markerrebuild` changes what a new number costs. An outside marker has a box of its own, which holds an independent formatting context. When only the text of the marker changed, the contents of that box are built again in place, for all such items in parallel, and the list item is only laid out again. The list item is rebuilt as before when its marker is inside, when its `::before` or `::after` text changed too, or when it or a box above it is being rebuilt anyway, as after a change of `start`.

## Timings

Times in ms over 7 paired rounds. The list has 3,000 items.

| Page | Change | base | head | counterinvolved | / head (95% interval) | markerrebuild | / head (95% interval) |
|---|---|---:|---:|---:|---:|---:|---:|
| `inv-listops` | insert at the start | 3.89 | 103 | 109 | 1.04 (1.01–1.05) | 57.9 | 0.55 (0.514–0.585) |
| `inv-listops` | insert at the end | 3.91 | 8.61 | 8.44 | 1 (0.928–1.04) | 8.61 | 0.985 (0.959–1.04) |
| `inv-listops` | remove the first | 3.9 | 109 | 112 | 1.04 (0.997–1.06) | 65 | 0.607 (0.567–0.631) |
| `inv-listops` | remove the last | 3.68 | 8.47 | 8.46 | 0.992 (0.952–1.45) | 7.7 | 0.929 (0.825–0.949) |
| `inv-listops` | move the last to the start | 3.84 | 107 | 111 | 1.05 (0.982–1.06) | 66.9 | 0.62 (0.577–0.637) |
| `inv-listops` | text of one item | 3.84 | 4.36 | 4.34 | 0.945 (0.89–1.01) | 4.37 | 1.01 (0.912–1.06) |
| `inv-listops` | append a block beside the list | 1.96 | 5.89 | 2.32 | 0.384 (0.37–0.428) | 2.46 | 0.391 (0.381–0.431) |
| `inv-listops` | toggle `display` of a block beside the list | 2.1 | 6.2 | 2.41 | 0.415 (0.353–0.461) | 2.32 | 0.385 (0.366–0.42) |
| `mb-lists` | insert the first `<li>` | 3.65 | 90.8 | 94.1 | 1.02 (0.99–1.04) | 45.4 | 0.524 (0.478–0.574) |
| `mb-lists` | remove the first `<li>` | 3.65 | 87.9 | 91 | 1.02 (0.935–1.07) | 44.6 | 0.516 (0.496–0.54) |
| `mb-lists` | set `start` | 0 | 84.9 | 92 | 1.06 (1.04–1.11) | 88.5 | 1.03 (0.984–1.1) |
| `mb-lists` | build the list | 86.7 | 97.5 | 108 | 1.09 (0.929–1.2) | 103 | 0.972 (0.918–1.09) |
| `mb-lists` | insert the first heading with a CSS counter | 6.64 | 71.8 | 72.1 | 0.999 (0.965–1.03) | 74.6 | 1.05 (0.996–1.07) |

`counterinvolved` alone measures 1.04 (1.01–1.05) on the insert at the start and 1.06 (1.04–1.11) on `start`. An earlier run of the same builds gave 1.01 (0.967–1.02) and 0.986 (0.972–1.01), so the set costs between nothing and a few per cent where the pass still runs. Peak memory with both entries is between 3% lower and 4% higher than `head`.

Both of those are within what the build alone does. `head` was built from a clean tree and the two entries on top of an earlier build. The same `head` sources built that second way used 2 to 3% more memory and measured up to 7% slower than the clean build, in the rounds saved with `blockrebuild`.

With both entries, most of what remains of the insert at the start is layout, about 21 ms, and the stacking context tree, about 19 ms. Neither entry changes those.

## Checks

- [`list-changes.py`](../bench/list-changes.py) loads [`list-changes.html`](../bench/list-changes.html), which makes over 250 changes to lists, a counter on paragraphs and nested quotes, and lays out after each. The lists have outside and inside markers, `::marker` content, `::first-letter`, flex and inline list items, `reversed`, `start`, an empty list and one of 300 items. It then lays out the resulting document in a fresh page. On `head`, `counterinvolved` and `markerrebuild` all 476 rectangles and the two pictures are equal, and the three builds draw the same picture.
- `scripts/servo_fuzz.py --relayout` on 600 layout and mixed pages, seeds 134000 to 134299, changes each page from script and compares it with a layout from scratch. All 600 pass on `head`, `counterinvolved` and `markerrebuild`.
- 7,138 WPT pages in `css/css-lists`, `css-counter-styles`, `css-content`, `css-pseudo`, `css-display`, `css-contain`, `css-multicol`, `css-break`, `css-scoping`, `css-position`, `css-inline`, `cssom-view`, `selectors/invalidation`, `shadow-dom`, the CSS2 `generated-content`, `lists` and `normal-flow` directories and the HTML list tests: 6,163 pass on `head`, 6,164 with `counterinvolved` and 6,164 with `markerrebuild`, with no lost pass or assertion and no change at all between the last two. The one change is `css-inline/text-box-trim/text-box-trim-initial-letter-start-001.html`, which passes six times out of six on both `head` and `counterinvolved` when run again, so the saved gain is not one.

The WPT runs used the builds with Servo's own release settings, the same ones as the timings.

## What is left

- The pass still walks the whole document when it runs. Starting at the nearest element that resets the counter needs the counter state at that point, which the pass does not keep. On these pages the list is nearly the whole document, so that would save little of the 4 ms.
- Removing an element starts the pass when its styles made it a list item or changed a counter or the quote depth. The series already did that before these entries, and they leave it alone.
- Layout and the stacking context tree are now two thirds of the insert. Each renumbered item is laid out again because its marker has new text, although only the marker's own fragment changes. The stacking context tree is built again for any change, see [#139](https://github.com/jonathanKingston/browser-engine-experiments/issues/139).
- A list item with an inside marker, or whose `::before` or `::after` shows the number, is rebuilt whole.
