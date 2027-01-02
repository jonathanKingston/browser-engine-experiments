# Order of outdented items

Select the last items of an editable list and outdent them, and they come out in reverse order. The pending entry `splitorder` fixes this. The test page of [`sublistitems`](text-after-sublists.md) found it.

```html
<div contenteditable><ul><li>x</li><li>c</li><li>f</li></ul></div>
```

With `c` and `f` selected, `document.execCommand("outdent")` gave `<ul><li>x</li></ul><div>f</div><div>c</div>`.

If only the last children of a parent are taken out, the [specification](https://w3c.github.io/editing/docs/execCommand/#split-the-parent) goes through them in reverse order, and inserts each right after the parent. Servo looked up the parent's next sibling once, before the loop, and inserted all nodes before that. So the first item came last. It now looks up the sibling for each node.

Other commands split parents in the same way, but most with one node at a time. For them nothing changes. Deleting a selection and removing the tag of an element can also take out several nodes.

## Checks

"Before" is a build with all entries up to `sublistitems`.

| Check | Before | After |
|---|---|---|
| [`text-after-sublists.html`](../bench/text-after-sublists.html), which now also checks the order: 960 cases with 12 lists and six commands | 8 have the wrong order | None. `undo` brings back all 721 changed lists |
| WPT, `editing/run/outdent.html?1001-2000` | 995 of 1,000 subtests pass | 997 |
| The other 1,452 pages of `editing`, `selection`, `input-events` and `html/editing` | | None changes |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout --kinds edit`, 1,500 pages from seed 44000 | `edit-44354` and `edit-44401` crash | The same two. Both have another cause |
| The same with 300 pages of each kind from seed 42000 | None fails | None fails |

These are the WPT pages that differ in the last run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | fails | passes | 10 | 12 |
| `flexbox-align-self-baseline-horiz-001b.xhtml` | fails | passes | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | fails | 2 | 4 |
| `insertBefore-iframe-crash.html` | fails | passes | 0 | 0 |

Speedometer and the timings were not run for this entry, because the changed code only runs for editing commands.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 31 December 2026, have the same code. This was not run on the unpatched pin. Drop this entry when it's fixed there.
