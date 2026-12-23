# Copy, cut and paste

Servo could copy from a page and could cut and paste in text fields. `execCommand()` had no clipboard commands, editable content could not be cut or pasted, and the clipboard held only plain text.

The patches add these, with the events that pages wait for. They are stages 1249 to 1257 and share one comparison, saved with `focusselection`.

## Causes and entries

The failing pages in `editing`, `input-events` and `clipboard-apis` were grouped by cause, using the saved full results. The async clipboard pages (`navigator.clipboard`) fail for other reasons and are not part of this.

| Cause | Pages it blocks |
|---|---|
| No `cut` or `paste` in editable content | `input-events-cut-paste`, `contenteditable-insertfrompaste-type-inputevent-data`, `copy-paste-before-non-editable`, `plaintext-only/paste*`, `paste-multiline-text-as-plaintext`, `paste-clipboard-change`, `trailing-linebreak-of-inline-editing-host`, `delete-to-make-editing-host-empty` |
| No HTML on the clipboard | The first and fourth pages above, `copy-paste-in-styled-inline-editing-host`, `html-text-copy-paste-of-anchor-with-href`, `paste-in-list-with-inline-style`, `insert-or-paste-image`, `clipboard-copy-selection-style-opacity`, `mathml-html-serializtion-on-copy`, `copy-elements-with-css-vars` |
| `execCommand()` has no `copy` or `cut` | `copy-event`, `exec-command-with-text-editor`, `paste-clipboard-change` |
| No Ctrl+Shift+V | `paste-as-plaintext-data` |
| `execCommand('insertText')` ignores text fields (not fixed here) | `exec-command-with-text-editor`, `uievents/textInput/api` |

`insertHTML` already exists in this Servo revision, so paste reuses its insertion code.

| Entry | Change |
|---|---|
| `execcopycut` | `copy` and `cut` through `execCommand()`, behind user activation. Script cannot paste. |
| `cutclipboardfirst` | A cut fills the clipboard before `beforeinput`, so canceling only keeps the content |
| `inputeventtransfer` | `InputEvent.dataTransfer`, and target ranges given to the constructor |
| `editablecutpaste` | Cut and paste plain text in editable content, with `beforeinput` and `input` |
| `selectallhost` | Ctrl+A inside an editing host stays inside it |
| `clipboardhtml` | Copy, cut and the `paste` event carry `text/html` as well |
| `pastehtml` | Paste sanitized HTML in editable content |
| `pasteplaintext` | Ctrl+Shift+V |
| `focusselection` | Focusing an editing host moves the selection into it |

## What a page can do

- Script cannot paste. `queryCommandSupported('paste')` and `execCommand('paste')` return false, and no `paste` event fires. The clipboard is read only when the user presses a paste shortcut. This fails 12 WPT assertions in the three variants of `exec-command-with-text-editor`, which expect scripted paste to work.
- `copy` and `cut` from script need transient user activation. Without it they return false and fire nothing.
- Pasted HTML is parsed in an inert document and sanitized there. Scripts, frames, objects, event handlers, `javascript:` URLs, styles, templates, comments and document metadata are removed before the nodes reach the page. An image can still load from its own URL.
- A `paste` listener sees the clipboard's HTML unsanitized, as the specification says.
- `execCommand('copy')` returns false when nothing is selected. That differs from the specification, so `compat_empty_copy_enabled` turns it off. See [the list](specification-differences.md).

These commands stay behind `dom_exec_command_enabled`, as `execCommand()` already was. Without it, editable content cannot be cut or pasted either.

## Results

On 2,002 pages from `editing`, `input-events`, `clipboard-apis`, `selection`, `uievents` and related directories, 315 more assertions pass and one is lost. Pages that pass completely rise from 1,282 to 1,293, and timeouts fall from 22 to 15. Both builds are Linux x86_64 release builds with the same settings, run with four processes.

The loss is `dnd/events/dragenter-dragleave-related-target.html`. It passed once on the build without these patches, and then failed there in three runs alone and three runs of its whole folder. The patched build fails it every time too.

The three pages from the [timeout triage](timeout-triage.md) now finish and pass. The four variants of `clipboard-copy-selection-line-break` finish as well, with some failures.

The 15 pages that still time out did so before. Two of them concern this area: `/uievents/textInput/api.html`, described below, and `writeText-readText-on-detached-iframe`, which tests the async clipboard. The rest are drag, focus, mouse, text fragment, user activation and crash tests.

## What remains

- `/uievents/textInput/api.html` still times out. It needs `execCommand('insertText')` in text fields, which shares almost no code with this.
- The text of a selection has no line breaks between paragraphs, so pasting several paragraphs as plain text joins them. It came from `Selection.toString()` before these patches. The `plaintext-only/paste` and `plain-text-copy-paste-of-paragraph` pages fail for this.
- `clipboard-copy-selection-line-break` expects `\r` in preformatted text to survive a copy.
- Copied HTML keeps the `style` attributes but not styles from a style sheet, and does not drop `opacity`. `copy-elements-with-css-vars`, `paste-in-list-with-inline-style` and `clipboard-copy-selection-style-opacity` need that.
- `InputEvent.data` stays null in editable content, where the data is in `dataTransfer`.
- The clipboard of the OpenHarmony port still holds only text.

[Drag and drop](drag-and-drop.md) left out dropping into editable content because Servo could not paste there. `insert_content_at_selection` makes it possible now: `EditingContext::dropping_enabled` still returns false for editable content, and a drop has to move the selection to the pointer first.
