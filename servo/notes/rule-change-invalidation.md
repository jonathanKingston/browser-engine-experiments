# Restyles after a style rule changes

`cssomfast` tells layout which style rule script changed, so that the next restyle visits only the elements the rule's selectors could match. It is for [issue 135](https://github.com/jonathankingston/browser-engine-experiments/issues/135).

## What was slow

`insertRule()`, `deleteRule()` and a change to a rule's declarations all ended in `Document::invalidate_stylesheets`. That marks every stylesheet origin dirty and the root element dirty, and layout then restyles every element. The unpatched pin does the same: on the timing page the series end and the pin are within 9% of each other.

Stylo already has what Firefox uses here. `Stylist::rule_changed` reads the selectors of the rule, records an id, class or element name to look for, and the next flush marks only the matching elements, or the subtrees under a matching ancestor. Servo did not call it.

## The change

* `CSSRuleList::insert_rule` and `remove_rule`, and the declaration setters of a style rule, call `CSSStyleSheet::notify_rule_changed` with the rule and the kind of change.
* For a stylesheet of the document, an adopted one included, that reaches `Stylist::rule_changed` in layout. The document remembers that a rule changed, so that a reflow follows.
* Stylo looks for the matching elements from the document element down. Script may have a narrower root for the dirty part of the tree, because another element changed at the same time. The restyle then starts at the document element, and the elements between it and that root are marked, so the traversal still reaches the other change. Without this, a batch such as turning a shadow tree's stylesheet off and inserting a rule in the document left the first change stale.

These still invalidate everything, as before:

* A rule that isn't a style rule. `@font-face`, `@keyframes`, `@property`, `@counter-style` and `@position-try` change more than which elements match, and reflow reads `stylesheets_changed` for them. `@media`, `@layer`, `@scope` and the other grouping rules could be reported the same way as style rules, and are left for later.
* `selectorText`, because the old selector is gone when the change is reported.
* A stylesheet in a shadow tree. The shadow root restyles its host and everything under it, as before.
* A selector with no id, class or element name to look for, such as `*` or `:hover`. Stylo decides this.
* Adding, removing, enabling or disabling a whole stylesheet.
* A document without a browsing context.

## What is left of the time

The author cascade data is still rebuilt after each change, from every author rule. On the timing page that is about 1.1 ms for 3,000 rules that share 20 selectors, and about 1.1 ms more for each 1,000 rules with a class of their own. The page has added some 7,000 of those by the time it measures a single insertion, which is the 10 ms below. Firefox rebuilds the same data. Updating it in place would be a change to Stylo.

## Timings

`servo/bench/compare/pages/inv-insertrule.html` has 3,000 `div`s with a `span` each and 300 or 3,000 rules. `mb-style.html` inserts 200 rules and then flushes once. Twelve rounds, one fresh browser per sample, the three builds in turn in each round, on Linux x86_64 with 4 cores. Times are medians in milliseconds, and the ratio is the median of the per-round ratios with a 95% bootstrap interval. `base` is the unpatched pin and `hyphensproperty` the end of the series.

| Page | Measure | `base` | `hyphensproperty` | `cssomfast` | `cssomfast` / `hyphensproperty` |
|---|---|---:|---:|---:|---:|
| `inv-insertrule`, 300 rules | flush after 200 insertions | 27.1 | 28.8 | 9.2 | 0.324 (0.305–0.335) |
| | one insertion and a flush | 29.4 | 31.3 | 10.8 | 0.359 (0.332–0.439) |
| | insertion at index 0 and a flush | 30.1 | 31.0 | 10.9 | 0.355 (0.337–0.417) |
| `inv-insertrule`, 3,000 rules | flush after 200 insertions | 34.2 | 35.1 | 9.88 | 0.297 (0.274–0.397) |
| | one insertion and a flush | 34.8 | 37.7 | 11.2 | 0.307 (0.294–0.331) |
| | insertion at index 0 and a flush | 35.4 | 38.2 | 11.3 | 0.301 (0.288–0.348) |
| `mb-style` | `cssom_insertRule_200` | 65.0 | 69.0 | 2.91 | 0.044 (0.041–0.054) |
| | `insert_sheet_3k_rules` | 76.1 | 85.5 | 77.7 | 0.96 (0.86–1.04) |

The insertion itself, without a flush, did not change: 0.52 ms for 200 before and after. Nor did the other measures of `mb-style` and `mb-dom`, whose intervals all include 1 except `computed_style_all` at 0.96 (0.89–0.99). [The rounds](../bench/compare/cssomfast) are saved, and `paired.py` prints these tables from them.

## Checks for a missed restyle

[`rule-changes.html`](../bench/rule-changes.html) builds a random tree with a `<style>`, an adopted stylesheet and a stylesheet in a shadow tree. Each step inserts or deletes a rule at any depth, sets or removes a declaration, sets `cssText` or `selectorText`, turns a stylesheet off, inserts 300 rules at once, empties a stylesheet, changes a class, moves an element or asks for a style. Rules come wrapped in `@media`, `@layer`, `@supports` and `@scope`, nested in other rules, and with huge, tiny and empty values. After each step it compares every element's computed styles and size with those after a restyle of the whole document. `?seed=N&rounds=N&steps=N` change the run and `?round=N` shows one round with its steps.

| Build | Rounds that differ, of 600 |
|---|---:|
| `hyphensproperty` | 19 |
| `cssomfast` | 19, the same rounds |

The 19 are heights that differ by a few pixels after a whole restyle, mostly with a huge font size. The pin has them too: 9 of the first 300 rounds, against 10 on `hyphensproperty`.

`scripts/servo_fuzz.py --relayout`, kinds `layout`, `dom` and `mixed`, 150 seeds each: 448 pass on both builds, and the same two fail on both (`mixed-26`, a stale `legend` layout, and `mixed-101`, a hang).

## WPT

`css/cssom`, `css-nesting`, `css-cascade`, `selectors`, `css-conditional`, `css-animations`, `css-transitions`, `css-properties-values-api`, `css-counter-styles`, `css-variables`, `css-scoping`, `css-shadow-parts`, `mediaqueries`, `css-font-loading`, `css-pseudo`, `css-typed-om`, `css-mixins`, `css-syntax`, `css-anchor-position` and `shadow-dom`, 5,103 pages, on Linux x86_64 with optimized builds: 4,184 pass on `hyphensproperty` and on `cssomfast`, and no page or assertion changed.
