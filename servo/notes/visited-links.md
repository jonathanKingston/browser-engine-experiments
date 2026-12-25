# Visited links

`visitedlinks` styles links with `:visited`. The visits are kept apart by top-level site and frame origin, as in [Chrome](https://github.com/explainers-by-googlers/Partitioning-visited-links-history), so a site cannot learn from its links what the user did on other sites. Before, `:visited` matched nothing and `:link` matched every link ([servo#8718](https://github.com/servo/servo/issues/8718)).

`layout_visited_links_enabled` is on by default. Turn it off to have no link count as visited. Selectors leaves it to the browser which links count, so this is not a difference from the specification.

## What counts as a visit

The constellation keeps the record. An entry is a hash of the address. It is filed under the top-level site and the origin of the document that started the navigation, whether by a link, a script, a form or the `src` of a frame. The full address counts, with its fragment.

- A redirect files the address that the document asked for. It doesn't file the one that the redirect led to, because the document must not learn that.
- The address of a top-level document, or of a frame with the same origin as the top-level document, is also filed for that document itself. Script there knows it already. The explainer calls these self-links.
- So are the addresses that a document gives itself with `pushState()`, `replaceState()` or a fragment.
- Documents with an opaque origin, such as sandboxed frames, and private tabs add nothing and see nothing. Only `http` and `https` addresses count.
- What the user types in the address bar is not filed for the page they left.

Each document gets only the hashes of its own partition: all of them when it starts, and later ones as they are added. With several content processes, no process gets the hashes of a site it doesn't run. A partition keeps up to 10,000 addresses and then forgets the older half.

## What it can change

Stylo works out the style of each link twice, as unvisited and as visited, whether or not it was visited. Selectors from script and `getComputedStyle()` use the unvisited one. Painting takes these colours from the visited one: text and its fill, decorations and emphasis marks, backgrounds, borders, outlines, column rules, the caret, and `currentcolor` in a gradient. The alpha always comes from the unvisited style. First paint is reported from the unvisited colours.

## Checks

WPT can hardly test this, because a page may not find out how its links are painted. [`visited-links.py`](../bench/visited-links.py) drives a build on three sites, reads the links from screenshots, and compares 18 cases: other sites, other origins of one site, frames, sandboxed frames, other tabs, redirects, changes from script, and what script can see. All pass in one process and with `--multiprocess`. Eleven fail on `hyphensproperty`, the stage before. With `--multiprocess` a screenshot sometimes times out and stops the script, because the epoch of an update that draws nothing can reach the painter late. That happened in 1 of 43 runs on `hyphensproperty`, and more often with `visitedlinks`, which causes more such updates. The pending `lateepochs` fixes it. A build with a variant of that fix had no timeouts in 88 runs, against 9 in 29 without it.

The same script ran against Chrome for Testing through ChromeDriver, before the case with other tabs was added. Chrome differs in these ways:

- It has no self-links yet, apart from `href=""`, which always counts as visited there.
- It didn't mark a link when its address loaded in a frame, which [Acid3 needs](acid-reference-pictures.md).
- It marks the address that a redirect led to, for the site that followed the link.

WPT ran 1,732 pages on both builds: `css/selectors`, links, history, navigation, first paint, and each reference test with a link in it. Twelve more pages pass, Acid3 among them. Four history and navigation pages are unsteady on both builds. The saved comparison counts one of them, `iframe-src-204.html`, as a loss. In eight more runs of the four pages there were 12 failures on `hyphensproperty` and 8 on `visitedlinks`, out of 32.

The patch was later refitted onto `firstletterfloat`. The 18 cases pass there, and 1,490 of the same pages pass, up from 1,486 before the refit, with none lost.

On a page with 10,000 links, on 4 cores of Linux x86_64, the median of 7 in two runs of each build:

| | `hyphensproperty` | `visitedlinks` |
|---|---:|---:|
| Insert the links and lay them out | 465 and 472 ms | 468 and 486 ms |
| Restyle all of them | 151 and 173 ms | 188 and 208 ms |
| `pushState()` with a new address | 0.02 and 0.04 ms | 5.4 and 7.5 ms |

The restyle works out two styles for each link. `pushState()` can change what relative links mean, so it looks at all links again.

## What is left

- The record is in memory only, so closing Servo clears it. `Clear-Site-Data` and clearing the data of a site don't.
- A page that fails to load counts as visited.
- If the page that opened a tab closes before the new one starts, its visit is not kept.
- Text and shapes in an inline SVG keep their unvisited colours without the pending `svgvisitedlinks`, because they are painted from a separate copy of the SVG.
- `scope-visited.html` differs in one of nine cases, a visited link inside another one. `color: initial` ignores a dark `color-scheme` in `color-scheme-visited-link-initial.html`. Neither was traced further.
- `row-rule-color` has no visited colour, because Servo has no row rules.
