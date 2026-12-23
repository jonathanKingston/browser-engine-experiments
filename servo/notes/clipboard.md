# Copy, cut and paste

Servo could copy from a page and could cut and paste in text fields. `execCommand()` had no clipboard commands, editable content could not be cut or pasted, and the clipboard held only plain text.

## Plan

The entries below are written but not measured or parked yet.

The failing pages in `editing`, `input-events` and `clipboard-apis` were grouped by cause, using the saved full results. The async clipboard pages (`navigator.clipboard`) fail for other reasons and are not part of this.

| Cause | Pages it blocks |
|---|---|
| No `cut` or `paste` in editable content | `input-events-cut-paste`, `contenteditable-insertfrompaste-type-inputevent-data`, `copy-paste-before-non-editable`, `plaintext-only/paste*`, `paste-multiline-text-as-plaintext`, `paste-clipboard-change`, `trailing-linebreak-of-inline-editing-host`, `delete-to-make-editing-host-empty` |
| No HTML on the clipboard | The first and fourth pages above, `copy-paste-in-styled-inline-editing-host`, `html-text-copy-paste-of-anchor-with-href`, `paste-in-list-with-inline-style`, `insert-or-paste-image`, `clipboard-copy-selection-style-opacity`, `mathml-html-serializtion-on-copy`, `copy-elements-with-css-vars` |
| `execCommand()` has no `copy` or `cut` | `copy-event`, `exec-command-with-text-editor`, `paste-clipboard-change` |
| No Ctrl+Shift+V | `paste-as-plaintext-data` |
| `execCommand()` ignores text fields | `exec-command-with-text-editor`, `uievents/textInput/api` |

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
