# Text after a nested list

Outdent or indent a list item in an editable page, and the text after a nested list in it can disappear. The pending entry `sublistitems` fixes this. `servo_fuzz.py` found it as a crash while working on [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

```html
<div contenteditable><ul><li>a<ul><li>b</li></ul>c</li></ul></div>
```

With the caret in `a`, `document.execCommand("outdent")` removed `c`. With the caret in `c`, the script thread crashed: "Must always have an active range".

Both commands first take the nested lists out of the item. The [specification](https://w3c.github.io/editing/docs/execCommand/#normalize-sublists) puts what comes after such a list into a new `<li>`. Servo made that item, but inserted the content after the old item instead of the new one. The content then moved into the new item, which was in no document.

The new item is now inserted. Nothing else changes. `delete` at the start of a list item uses the same code.

## Checks

"Before" is a build with all entries up to `fittinglines`.

| Check | Before | After |
|---|---|---|
| [`text-after-sublists.html`](../bench/text-after-sublists.html): 12 lists with six commands, with a caret or a selection in each text. The lists have text, elements, comments, images or a second list after the nested one. | Loses contents in 28 cases of the first two lists, and then crashes | Loses nothing in 960 cases. `undo` brings back all 721 changed lists |
| WPT, `editing/run/outdent.html?1001-2000` | 988 of 1,000 subtests pass | 995 |
| WPT, `editing/run/indent.html` | 1,301 of 1,329 | 1,304 |
| The other 1,451 pages of `editing`, `selection`, `input-events` and `html/editing` | | None changes |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout --kinds edit`, 1,500 pages from seed 44000 | `edit-44354` and `edit-44401` crash | The same two. Neither has to do with nested lists |
| The same with 300 pages of each kind from seed 42000 | `edit-42128` crashes | None fails |

These are the WPT pages that differ in the last run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `flexbox-align-self-baseline-horiz-001b.xhtml` | passes | fails | 0 | 0 |
| `counter-reset-reversed-siblings-003.html` | fails | passes | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | passes | fails | 3 | 4 |
| `insertBefore-iframe-crash.html` | passes | fails | 0 | 0 |
| `moveBefore-iframe-crash.html` | fails | passes | 0 | 0 |
| `moveBefore-range-iframe-crash.html` | fails | passes | 12 | 12 |

Speedometer and the timings were not run for this entry, because the changed code only runs for these commands.

With several items selected, `outdent` can still put them in the wrong order. That has another cause and is not part of this entry.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 31 December 2026, have the same line. This was not run on the unpatched pin. Drop this entry when it's fixed there.
