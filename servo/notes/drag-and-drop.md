# Drag and drop within a page

Servo had a `DataTransfer` and its data store, used by the clipboard, but nothing created a drag. There was no `DragEvent`, and pages that wait for `dragstart` timed out. These patches add mouse drags inside one page.

| Stage | Change | Planned lines | Added lines |
|---|---|---:|---:|
| `effectallowed` | `DataTransfer.effectAllowed` keeps the value it is given. The setter wrote to `dropEffect`. | 5 | 1 |
| `getdataurl` | `getData("url")` returns only the first URL. | – | 11 |
| `dragevent` | The `DragEvent` interface, its constructor and `createEvent("DragEvent")`. | 250 | 113 |
| `dragsession` | A mouse drag from `dragstart` to `dragend`, with `pointercancel` when it starts. | 700 | 989 |
| `dragselection` | Drags that start on selected text, and dropping text in a text field. | 300 | 380 |
| `selectafterdrag` | A `select` event after the mouse selects text in a text field. | – | 36 |

The script thread owns the drag, because the source and the target can be in different frames and the source document can reload during the drag. While a drag is active, `handle_pending_input_events` sends mouse and keyboard input to it instead of the page.

## Comparison

Each stage has its own release build and saved comparison with the one before. All seven builds ran the same 906 pages on Linux x86_64 with six processes: 215 drag pages, and 691 controls for text selection, clicks, mouse and pointer events, the clipboard and `DataTransfer`. The first build is `windowstopped`.

| Build | Drag pages passing | Control pages passing | Assertions passing | Timeouts |
|---|---:|---:|---:|---:|
| `windowstopped` | 55 | 275 | 11,886 | 59 |
| `effectallowed` | 55 | 276 | 11,887 | 58 |
| `getdataurl` | 55 | 275 | 11,894 | 59 |
| `dragevent` | 56 | 277 | 12,080 | 59 |
| `dragsession` | 197 | 281 | 12,248 | 44 |
| `dragselection` | 202 | 281 | 12,256 | 42 |
| `selectafterdrag` | 203 | 280 | 12,257 | 43 |

No page passes on the first build and fails on the last. Three pages changed between stages without a related patch:

* **`moveBefore-range-iframe-crash.html`** passes or times out at random in the long runs. This explains the control page that comes and goes in the table. It passes five times out of five on the first and last builds when it runs alone.
* **`pointerevent_pointercapture_in_frame.html?touch`** loses one assertion at random. It passed two of six assertions in five of six repeats on the first build and in all six on the last.
* **`pointerevent_touch-action_two-finger_interaction.html`** timed out once, on `selectafterdrag`. It finished in six of six repeats on both builds, with one of two assertions passing.

The rooting lint reports no errors, and no warnings in the files changed here.

38 short drags through WebDriver also ran on the last build, with no panics. They cover read-only, disabled and password fields, `maxlength`, a 2 MB string, empty data, sources of 1 px and 1e9 px, Escape, and scripts that remove the source, the target or the whole page during the drag.

## With later stages underneath

A build of all six patches on `webtransportstats`, after the CSS zoom stages landed, passes the same 483 pages. The touch capture page above loses its unstable assertion. The 38 drags give the same results.

## Still failing

These pages still time out:

* `draggable_disabled_input_text.html` and `disabled_input_text_inside_draggable_element.html` wait for a `mouseup` that starts at a disabled input. Servo does not send it. [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311) changes that code; the two were not tried together.

These finish with failures:

* `dom/draggable.html` and two pages in `the-draggable-attribute` need the `draggable` property, which is parked in [#329](https://github.com/jonathanKingston/browser-engine-experiments/pull/329). `dragsession` reads the attribute itself until that lands.
* `pointerevent-drag-interaction.html` no longer times out and passes three of four assertions. The last expects `gotpointercapture` after `mousedown`; Servo sends it straight after `pointerdown`.
* `dragenter-dragleave-related-target.html` expects one WebDriver move to go straight to the target. Servo splits it into several, so the drag enters the source first.
* `datatransfer-getdata-url.html` still needs spaces and MIME parameters removed from the format.
* `datatransferitemlist-indexed-getter.html` needs the same item object each time.
* `js-file-fallback-text-only.html` expects the opposite of `js-file-image-drag.html`, which passes.
* `target-origin/202.html` uses `initDragEvent`, and `dropzone_attribute.html` uses `dropzone`. Neither is in the specification.

## Differences from the specification

* An element that does not cancel `dragenter` is still the target. The specification moves the target to the body. The WPT pages rely on canceling `dragover` alone.
* When a page does not cancel `drop`, `dragend` still reports the operation from the last `dragover`.
* `drag` and `dragover` follow mouse input. They do not repeat every 350 ms while the pointer is still.
* The `input` events for a text drop are queued, as they are for a paste, so they arrive after `dragend`. `dropevents` below changes that.

## Left out

* Dragging to or from another application, and drag images. Both need the embedder.
* Dropping into `contenteditable`, which has [its own entries](#dropping-into-editable-content) now.
* Drags that start from touch.
* Drags between frames in different script threads.
* Dragging `object` images by default.

## Overlap

The patches in [#311](https://github.com/jonathanKingston/browser-engine-experiments/pull/311), [#316](https://github.com/jonathanKingston/browser-engine-experiments/pull/316), [#329](https://github.com/jonathanKingston/browser-engine-experiments/pull/329) and [#334](https://github.com/jonathanKingston/browser-engine-experiments/pull/334) that apply to stage 1087 on their own also apply after these. That checks the text of the patches only.

# Dropping into editable content

People can drag text or HTML into `contenteditable` content. These entries build on the clipboard patches (`focusselection`) and insert through the same code as a paste. Like the rest of Servo's editing, they need `dom_exec_command_enabled`.

| Entry | Change | Planned lines | Added lines |
|---|---|---:|---:|
| `dropevents` | A drop fires its `input` events before `dragend`, and canceling `deleteByDrag` only keeps the dragged text | 30 | 13 |
| `dropeditabletext` | Drop plain text in editable content: at the pointer, moving or copying, with `beforeinput` and `input` | 300 | 373 |
| `drophtml` | Selections carry `text/html`, and a drop inserts it through the sanitizer for pasted HTML | 100 | 97 |

## Behavior

- Dragging selected text from editable content moves it. Ctrl copies it. Dragging from content that is not editable, or into another document, also copies.
- Both parts of a move fire `beforeinput` and then `input`: first `deleteByDrag`, then `insertFromDrop`. For editable targets, HTML describes only the insertion and no move, so this follows Chromium. For text fields, HTML deletes the original after `dragend` instead. These patches [differ there](specification-differences.md#without-a-preference-yet), as Chromium does. Each `beforeinput` cancels only its own step. Canceling `deleteByDrag` therefore leaves the original and still inserts a copy, and canceling `insertFromDrop` afterwards leaves the text deleted. Cancel `drop` to leave everything alone.
- Dropping the selection on itself changes nothing. Servo still fires `drop` then, but Chromium does not.
- The inserted content is selected and its editing host gets focus.
- A drag with both HTML and plain text inserts its HTML. `compat_drop_html_enabled=false` inserts only plain text, as HTML says. Pasting does not change with it.
- `contenteditable="plaintext-only"` gets only the text.

## Security

- Dropped HTML goes through `Sanitizer::parse_pasted_html`. A test drag with scripts, event handlers, `javascript:` links, frames, `<object>`, `<base>` and a `<meta>` refresh ran nothing.
- Only the drag of the script thread inserts content, and only real input drives it. Dispatching `drop` from script does nothing.
- The data stays protected until `drop`, so `getData()` returns nothing in `dragenter` and `dragover`.

## Results

`servo/bench/webdriver-drop.py` runs 65 drags in Servo and in Chromium, and compares them. They cover nested editable and fixed content, lists, tables, `display: none`, right-to-left and vertical text, transforms, scrolled hosts, shadow trees, frames, empty and 250 KB data, and scripts that remove or change the source, the target or the host. None of them crashes Servo. With `compat_drop_html_enabled=false`, all 65 leave the same content as `dropeditabletext` alone, so no HTML gets in.

With `--wpt` it drives 45 manual WPT pages. 35 give the same events and content as in Chromium. Of the others:

- `selection/041` and `042` use `<frameset>`, which Servo does not display. `svg/024` and `025` need a box for SVG text.
- `selection/168` and `169` expect the text to move. Servo does that and Chromium does not.
- Four put the text one or more characters away, because the browsers find different characters under the pointer or select another part of the page.

The six pages in `drop/` fail in both browsers. Servo fires the events in the order they expect but leaves out the older `textInput` event. Chromium fires that one too early.

On 1,814 automated pages from `html/editing/dnd`, `editing`, `input-events`, `clipboard-apis`, `selection`, `uievents` and related directories, no result changes with any of the three entries: 141,453 assertions pass before and after. None of these pages drops into editable content. All builds are Linux x86_64 release builds, run with four processes. The machine has no IPv6, so WPT's HTTP/3 server was off for all of them.

The rooting lint reports no errors, and no warnings in the files changed here.

## What remains

- **Undo.** Servo's editing has no undo at all, so there is nothing to connect a drop to.
- **`designMode`.** The pending `designmode` entry adds `document.designMode`. The patches ask for the editing host of a node, so a drop should work there. It has not been tried.
- **A caret at the drop position during the drag.** Layout paints the caret of the document's selection. A second caret would need its own state in layout, and moving the selection instead would lose what is being dragged.
- **Frames from another origin.** A drag does not reach them, so they get neither events nor data.
- **An empty editing host without a height.** Servo gives it no line, so the pointer cannot be over it.
- **Paragraphs dropped in a paragraph** end up nested, as they do with `insertHTML`, which shares the code.
- **Below the last line**, a drop goes to the start of the text. A click puts the caret there too.
- **`textInput`** is not fired for a drop.
- **Spaces and styles.** Chromium adds a space around a dropped word, and inline styles that keep its look.
