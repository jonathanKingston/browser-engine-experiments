# Subgrids that change, and the flow-relative alignment keywords

`subgridrelease`, `subgridmeasure` and `flowkeywords` fix the three items of [issue 205](https://github.com/jonathanKingston/browser-engine-experiments/issues/205). The issue was traced through the source without a build. This note has what the builds show.

## What was wrong

| Entry | Fault | Effect | From |
|---|---|---|---|
| `subgridrelease` | The parent grid stores the tracks it shares on the child's box, and replaced them only while the child was a subgrid | A grid that stops being a subgrid keeps its parent's gap, alignment and line limits | Stage 57, `subtracks` |
| `subgridmeasure` | A change of shared tracks emptied the subgrid's list of fragments | After its parent is measured and then laid out from the cache, the subgrid has no box | Stage 57, `subtracks` |
| `flowkeywords` | The conversion of `flex-start` to `flow-start` sat on a type that the alignment properties wrap, and the wrappers copied the value | `getComputedStyle()` still reports `flex-start` and `flex-end` | Stage 53, `flowedges` |

The pin has no subgrid and no `flow-start`, so none of these exists there.

## A grid that stops being a subgrid

A style change that keeps `display: grid` doesn't replace the box, so what the parent wrote on it stays. With `grid-template-columns: subgrid` changed to `50px 50px` inside a parent with a 40 px gap, the second item stayed at 90 px. A new box tree puts it at 50 px.

The parent now clears the stored tracks of each child that no longer shares an axis. It does this before it measures or lays out its children, and it asks the same question that decides whether tracks are shared, so `contain: layout` and a change of `display` are covered as well as the track list.

## A subgrid whose parent is only measured

A grid inside a `max-content` grid is measured, with provisional tracks, before it is laid out. Those tracks differ from the last layout's, and the old code answered a change of tracks by emptying the subgrid's fragments. When the grid's own layout then came from the cache, nothing put the fragment back. `getBoundingClientRect()` on the subgrid returned an empty box at the origin, and its background wasn't painted.

A change of tracks now marks the subgrid's cached sizes and layout as stale and leaves the fragments alone. The layout that follows replaces them.

## The page for both

[`subgrid-changes.html`](../bench/subgrid-changes.html) checks itself. It changes a subgrid to a grid and back in several ways, and changes text beside a subgrid inside grids that are measured first. After each step every box must be where a tree built from scratch puts it, to a sixtieth of a pixel.

| Build | Layouts that differ, of 31 |
|---|---:|
| `base`, the pin without patches | 0 |
| `mediarecorder` | 6 |
| `subgridrelease` | 2 |
| `subgridmeasure` | 0 |

The pin passes because a subgrid is an ordinary grid there, both before and after each change. The four that `subgridrelease` fixes are former subgrids. The two it leaves are the measured ones.

### The items inside it: not fixed

`subgridmeasure` keeps the box of the subgrid, but not the boxes of its items. `justify-items` on the block around the outer grid can change what that grid is measured for. Measuring lays out the items of the subgrid with provisional tracks, and that layout replaces the fragments that scripts read. If the layout of the outer grid then comes from the cache, the items stay with fragments that aren't on the page. `getBoundingClientRect()` returns an empty box at the origin for them, until something else lays them out again. They are still painted in the right place, also after a change of color, and `elementFromPoint()` finds them.

[`subgrid-measured-items.html`](../bench/subgrid-measured-items.html) fails 1 of 12 checks on the series through `popupopener`. It needs text on more than one line, and doesn't happen with an ordinary nested grid. The pin passes, but has no subgrid. This was the rest of the failures on the page for [formatting contexts](in-flow-formatting-contexts.md). The explanation comes from reading the code and hasn't been tested with a fix.

## Computed alignment keywords

Stage 53 made `flex-start` and `flex-end` compute to `flow-start` and `flow-end` when `layout_css_display_grid_lanes_enabled` is on, as css-align now asks. It wrote that as the conversion for `AlignFlags`. The six alignment properties hold their flags inside `ContentDistribution`, `SelfAlignment` and `ItemPlacement`. A derived conversion for a type with no parameters copies it, so the code never ran. The three types now forward to it.

Once the conversion runs, layout sees `flow-end` where it used to see `flex-end`. Every place in layout that reads these keywords was checked. Flex, block and grid alignment and absolutely positioned boxes already accepted both spellings. The static position of an absolutely positioned box in fragmented content accepted only `flex-end`, and now accepts both. The two tables that turn a keyword into Taffy's own are reached only after the flow keywords have been resolved to a side.

[`flow-keywords.html`](../bench/flow-keywords.html) checks itself. It reads the position of a box aligned with these keywords in grid, flex and block containers and as an absolutely positioned box, then the computed and declared values of the six properties.

| Build | Checks that differ, of 50 |
|---|---:|
| `base`, the pin without patches | 30 |
| `mediarecorder` | 24 |
| `flowkeywords` | 0 |
| `flowkeywords` with `layout_css_display_grid_lanes_enabled=false` | 30 |

The 8 positions are right on every build. The pin and the preference fail 6 more than `mediarecorder` because `flow-start` doesn't parse there.

## WPT

The run covers 4,425 pages: `css/css-grid`, `css/css-align` and `css/css-flexbox`.

| Build | Pages passing | Assertions gained | Assertions lost |
|---|---:|---:|---:|
| `mediarecorder` | 3,923 | | |
| `flowkeywords`, with all three entries | 3,950 | 232 | 0, and the one reftest below |

The 28 gained pages, 19 in `css/css-align` and 9 in `css/css-flexbox`, read a computed value. No WPT page changes a subgrid back to a grid or reads a subgrid's box after its parent was only measured.

One reftest went from pass to fail in that run, `css/css-flexbox/flexbox-align-self-horiz-001-table.xhtml`, and the saved comparison records it. It isn't a loss. Screenshots of it from the two builds are identical. Four runs of it alone passed on each build. Three more runs of the 90 flexbox alignment pages together passed it every time on both builds. In those runs its neighbour `flexbox-align-self-horiz-001-block.xhtml` failed once on each build, so this group of reftests fails now and then on this machine when four pages run at once.

## Changes from script

`scripts/servo_fuzz.py --relayout --kinds layout mixed --count 150` compares each page after its script changes with a layout from scratch. All 300 pages agree on both builds.
