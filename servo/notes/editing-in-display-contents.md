# Editing inside of `display: contents`

Press Enter in an editable box inside of an element with `display: contents`, and the page can crash. The pending entry `contentsvisible` fixes this. `servo_fuzz.py` found it while working on [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

```html
<div style="display: contents"><div contenteditable><br></div></div>
```

Editing commands treat what is in an element with `display: none` as [invisible](https://w3c.github.io/editing/docs/execCommand/#visible). Servo looked at the outer display type for that, which is also "none" for `display: contents`. So everything in such an element was invisible. `insertParagraph` then removed the paragraph that it had just made, and crashed because that has no parent. `indent` removed all of the text.

The check is now for `display: none` itself. Whether an element counts as a block is not changed: one with `display: contents` still doesn't, although the specification only names `inline`, `inline-block`, `inline-table` and `none`.

## Checks

"Before" is a build with all entries up to `splitorder`. "After" also has the entry before this one, `undocontrols`.

| Check | Before | After |
|---|---|---|
| [`editing-in-display-contents.html`](../bench/editing-in-display-contents.html): 17 commands with 15 kinds of contents, also between `insertParagraph` and `insertText`. The result has to be the same as in an element with a box | Crashes in the first case | None of 2,040 cases differs |
| The same page, 510 cases each with `display: none`, `display: contents` inside of `display: none` and the other way round, `visibility: hidden`, and `display: none` in the editable box | | The same results as before |
| Enter, `z` and Enter through WebDriver in `<br>`, `ab` and `<p>ab</p>`, in `display: contents` | Two of three crash. The other gets extra line breaks | The same as in an element with a box |
| WPT, `editing/run/delete.html?7001-last` and `forwarddelete.html?7001-last` | 785 of 842 and 451 of 491 subtests pass. Eight that fail remove text next to `display: contents` or leave it in the wrong place | 789 and 455 |
| The other 1,451 pages of `editing`, `selection`, `input-events` and `html/editing` | | None changes |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout --kinds edit`, 1,500 pages from seed 44000 | `edit-44354` and `edit-44401` crash. This entry is for `edit-44401` | None fails |
| The same from seed 46000, and 300 pages of each kind from seed 42000 | None fails | None fails |

These are the WPT pages that differ in the run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | passes | fails | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | fails | 3 | 3 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 0 | 0 |

Speedometer and the timings were not run for this entry, because the changed code only runs for editing commands.

## Upstream

The pin (`158dd1a9`) and Servo's main branch, read on 31 December 2026, have the same check. This was not run on the unpatched pin. Drop this entry when it's fixed there.
