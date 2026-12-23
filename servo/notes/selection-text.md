# The text of a selection

`Selection.toString()` joined the text of the selected nodes, so copying `<p>line 1</p><p>line 2</p>` gave `line 1line 2`. It now gives `line 1`, a blank line, then `line 2`. Copying, cutting and dragging a selection use the same text.

Three pending entries share one comparison, saved with `selectionspaces`:

| Entry | Change |
|---|---|
| `innertextblocks` | `innerText` breaks lines around every block-level element. It missed list items and `flow-root`. The rule and the joining of breaks move to `layout_api`, so that a selection can use them. |
| `selectionbreaks` | A selection separates blocks, table rows and table cells. Nothing inside an element that script has just hidden is copied. |
| `selectionspaces` | A selection leaves out `visibility: hidden` text and the collapsible spaces at the start and end of a line. |

`Range.toString()` is unchanged.

## Which rules apply

The [Selection API](https://w3c.github.io/selection-api/#dom-selection-stringifier) only asks for the rendered text, so none of this departs from it and there is no preference. HTML does specify `innerText`, and the entries use its rules: two line breaks around a `<p>`, one around any other block, one between table rows and a tab between cells. Neighboring breaks merge, and there are none at the start or end.

Chromium has other rules for a selection than for `innerText`. These were compared on 193 small selections with Chromium 159. The text is the same for 145. Firefox and Safari were not available to compare.

| Case | Here | Chromium |
|---|---|---|
| The selection ends at the start of the next paragraph, as after a triple click | No break at the end | Ends with one or two breaks |
| It starts at the end of a paragraph | No break at the start | Starts with one break |
| Before a `<p>` that follows other content | Two breaks, as in `innerText` | One |
| Paragraphs around an image, a field, or something hidden or unselectable | One blank line | Two blank lines |
| Floats and absolutely positioned elements | On their own line, as in `innerText`. This splits a drop cap from its word | Joined to the text around them |
| `<br>` at the end of the selection | Kept. `toString-br.tentative.html` expects it | Dropped |
| An empty first cell in a later table row | Keeps its tab, so columns line up | Dropped |
| Slots and shadow trees | The order on the screen, and with the text of the shadow tree | The order in the document, without it |

These follow Chromium and not `innerText`:

- A `<br>` or preserved line break at the end of a block already ends its line. `<div>a</div><div><br></div><div>b</div>` has one blank line. That is also what a paste into editable content makes, so the text survives a round trip.
- A table cell that contains a paragraph is separated by a blank line and not by a tab.
- An unselectable cell, such as a line number, does not add a tab.
- An inline block without any selected text, such as one around an icon button, does not break the line.

## Checks

- Changing `display`, `visibility` or `float` from script gives the same text as a fresh layout, for every element of a page with nested blocks, a table and a list, and 13 values of `display`. Eight more cases select inside an element that was just hidden. Before these entries, 46 of the 736 returned text that was no longer shown.
- Copy, cut, drag and paste keep the lines of paragraphs, blank lines, lists and tables, with the text pasted into a `<textarea>`, a `contenteditable` element and a `plaintext-only` one. A tab pasted into the last two is shown as a space, because their white space collapses.
- Select All and `toString()` on 60,000 paragraphs: `toString()` takes about 190 ms, up from about 165 ms, and returns 10% more text. On a table with 30,000 cells it takes 35 to 55 ms, up from 28 ms. These are release builds on a shared 4-core Linux machine.

## Results

On 1,922 pages, 28 more assertions pass and none is lost. Nine more pages pass completely. They are the pages of `selection`, `editing`, `clipboard-apis` and `input-events`, the drag and `inert` pages, and every page that uses `innerText` or the text of a selection. Both builds are Linux x86_64 release builds, run with four processes.

| Page | Before | After | What still fails |
|---|---:|---:|---|
| `plain-text-copy-paste-of-paragraph-ending-with-non-layed-out-content` | 0 of 9 | 6 of 9 | The last three copy from a `<div>` that is not editable while the `<textarea>` has focus. Servo then copies from the `<textarea>`. The text of those selections is right |
| `plaintext-only/paste`, four variants | 18 of 21 | 21 of 21 | – |
| `toString-user-select-none` | 1 of 3 | 3 of 3 | – |
| `selection/modify-line-flex-*` and `modify-line-grid-basic`, three pages | 0 of 2 | 2 of 2 | – |
| `paste-when-nested-with-contenteditable-true` | 12 of 14 | 12 of 14 | Whether a nested editing host takes formatted text. Not about line breaks |
| `stringifier_editable_element` | 1 of 12 | 1 of 12 | It needs the selection of a text field, also after the field loses focus |
| `toString-br` | 9 of 10 | 9 of 10 | It expects slotted nodes in document order. Servo uses the order on the screen |
| `clipboard-copy-selection-line-break`, four variants | 19 of 32 | 19 of 32 | A carriage return in preformatted text becomes a space during layout, before a copy sees it |

## What remains

- The first letter of a block with a `::first-letter` style is missing from the text. It was before these entries too.
- The text of an open `<details>` and of SVG is missing, as before.
- `toString()` ignores the selection in a focused `<input>` or `<textarea>`.
