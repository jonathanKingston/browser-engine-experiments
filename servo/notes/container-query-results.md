# Restyles after a query container changes size

`containerresults` makes a size container remember which `@container` conditions were evaluated against it and what they gave. A change of its size then restyles its subtree only if one of them gives something else. It is for [issue 132](https://github.com/jonathankingston/browser-engine-experiments/issues/132).

## What was slow

Layout styles, lays out and then measures each size container in `update_query_containers`. A container whose size differs from the stored one had its whole subtree restyled, and style and layout ran again. Nothing asked whether any condition would give another result, so a resize within one breakpoint paid for both.

The unpatched pin has no container queries, so its times are the cost of the page without them.

## The change

Stylo:

* `ContainerCondition::matches` also returns the container and what the evaluation gave, when the condition uses a size feature. `CascadeData::container_condition_matches` passes that to a new `TElement::note_container_size_dependency`, with the rule's list of conditions and the index in it.
* A container-relative length such as `cqw` notes the same on the container it resolves against, without a condition.
* `ContainerCondition::matches_for_size_container` evaluates a condition against a container again.
* When an element's `container-type` changes and it is still a size container, it notes a dependency without a condition, because the styles below it were computed against other containers.

Servo:

* The document keeps, for each container, up to 64 conditions with their results, or a mark that any change of size matters. The mark is set by a container-relative length, by two different results for one condition, by a change of container type and by a 65th condition.
* After a container's size changes, `update_query_containers` evaluates the remembered conditions again. The subtree is restyled, and the record dropped, only if the mark is set or a result differs. Restyling the subtree records it again.
* A removed node drops its record.

### What a result is

Whether the condition matched is not enough. Two cases lost a restyle in the first builds, and WPT and the check page below found them.

* **Flags.** Stylo marks a style that came through a condition with font-relative or viewport lengths, and restyles it when the container's font or the viewport changes. It learns that from the flags of the evaluation. An evaluation stops early while the size is unknown, as on first layout, or when the first half of an `and` fails, and then the flags are missing. Before this change the restyle after the first measurement set them. A result is therefore the match together with the flags, and a difference in either restyles. `css/css-conditional/container-queries/font-relative-units-dynamic.html`, `font-relative-calc-dynamic.html` and `container-size-rem-change.html` failed without this.
* **Percentage padding that depends on the container.** For a container whose size goes into an ancestor's padding, the first pass stores the size from the intrinsic contribution, and later passes move to the final one. Those passes have to run, so such a container is restyled as before. `percentage-padding-orthogonal.html` failed without this.

A container that becomes a size container, or changes from `inline-size` to `size`, was the third: its descendants were styled against other containers, so it had no record that could be trusted.

## What is left

* A result that flips still restyles the whole subtree, and not only the elements whose rules use that condition.
* A size change that flips nothing still costs the evaluation of the remembered conditions for each container that changed size.
* First layout still runs twice when a condition matches, because the size is unknown the first time.

## Timings

`servo/bench/compare/pages/inv-container.html` has 400 containers in a grid and changes the grid's width between 1,180 and 1,200 px. `mb-container.html` has rows with breakpoints at 200 and 280 px. Twelve rounds, one fresh browser per sample, the three builds in turn in each round, on Linux x86_64 with 4 cores. Times are medians in milliseconds, and the ratio is the median of the per-round ratios with a 95% bootstrap interval. `base` is the unpatched pin and `hyphensproperty` the end of the series.

| Page | Measure | `base` | `hyphensproperty` | `containerresults` | `containerresults` / `hyphensproperty` |
|---|---|---:|---:|---:|---:|
| `inv-container`, a rule that never matches | resize | 3.03 | 5.02 | 3.73 | 0.745 (0.729–0.750) |
| | first layout | 14.7 | 17.3 | 16.6 | 0.967 (0.911–1.04) |
| `inv-container`, a rule that always matches | resize | 3.05 | 5.11 | 3.74 | 0.740 (0.720–0.752) |
| | first layout | 15.2 | 31.8 | 31.9 | 1.02 (0.908–1.05) |
| `inv-container`, containers without rules | resize | 3.04 | 3.50 | 3.62 | 1.02 (1.01–1.06) |
| `inv-container`, no containers | resize | 3.10 | 3.66 | 3.63 | 1.00 (0.973–1.04) |
| `mb-container` | `resize_same_breakpoints` | 5.06 | 12.3 | 8.41 | 0.691 (0.627–0.774) |
| | `resize_cross_breakpoints` | 5.19 | 20.2 | 20.9 | 1.04 (0.951–1.13) |
| | `cols_change` | 8.61 | 21.3 | 21.9 | 1.05 (0.987–1.07) |
| `mb-container`, nested | `resize_same_breakpoints` | 3.83 | 10.5 | 8.68 | 0.827 (0.793–0.872) |
| | `resize_cross_breakpoints` | 3.91 | 17.3 | 18.2 | 1.07 (1.04–1.08) |
| | `cols_change` | 7.29 | 21.6 | 21.9 | 1.02 (0.970–1.03) |

A resize that flips nothing is 26% faster on `inv-container`, 31% on `mb-container` and 17% on its nested form. It is still above the pin: the containers are laid out again because their size did change, and the nested page has containers whose styles use the size.

### What got slower

* **A resize that crosses a breakpoint, nested: 7% (4% to 8%).** The conditions are evaluated again before the restyle that was going to happen anyway. The flat page shows 4% with an interval that includes none.
* **`unrelated_text_change`: 4% to 10%, about 0.1 ms, on all four `inv-container` pages**, one of which has no containers and runs none of the new code. A control build with the Stylo patch alone, where the new hook does nothing, shows the same on that page: 1.07 (1.04–1.09), against 1.08 (1.06–1.38) for the whole entry. A build with an unrelated Servo patch shows 1.00 (0.978–1.10). So this comes with how the style crate compiles once the patch is in it, and no work that the patch adds. Which function it is was not found. The other measures of `mb-style` have intervals that include 1.

[The rounds](../bench/compare/containerresults) are saved, the control in `control.jsonl.gz`.

## Checks for a missed restyle

[`container-changes.html`](../bench/container-changes.html) builds a random tree of nested containers of four kinds with random `@container` rules: thresholds on, beside and far from the sizes used, names, `style()`, `cqw` and `cqh`, `em`, `rem`, `lh`, `ch` and `vw`, nested and listed conditions. Each step changes a width or height, with `0`, `1e7px`, percentages and empty among the values, a font size on an element or the root, a class, a rule, or moves an element. After each step it compares every element's computed styles and size with those after a restyle and layout of the whole document. Run it with `--enable-experimental-web-platform-features`.

| Build | Rounds that differ, of 2,000 each for seeds 5, 9 and 13 |
|---|---:|
| `hyphensproperty` | 2, 1, 4 |
| `containerresults` | 2, 1, 4, the same rounds |
| `containerresults` without the flags | 4 for seed 5: the same 2, and 2 with a stale font-dependent result |

The rounds that differ on both are sizes after a whole layout, with percentage widths or a huge font. The page does not build the percentage padding case. WPT covers it.

`scripts/servo_fuzz.py --relayout`, kinds `layout`, `dom` and `mixed`, 150 seeds each: 449 pass on both builds and the same one fails on both (`dom-54`, a stale `div` layout).

## WPT

`css/css-conditional`, `css-contain`, `css-sizing`, `css-values`, `css-animations`, `css-transitions`, `cssom`, `css-nesting`, `css-cascade`, `css-anchor-position`, `css-display` and `css-pseudo`, 4,662 pages, on Linux x86_64 with optimized builds: 3,854 pass on `hyphensproperty` and on `containerresults`, and no page or assertion changed. The first build lost four pages, which are the two cases above.
