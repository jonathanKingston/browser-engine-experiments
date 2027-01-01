# Undo in form controls

A script adds a form control to an editable page and runs a command. `undo` can then take the insides of the control away. The pending entry `undocontrols` fixes this. `servo_fuzz.py` found it as a crash while working on [#139](https://github.com/jonathanKingston/skim-engine/issues/139).

```html
<body contenteditable><p id=p>x</p>
<script>
const select = document.createElement("select");
select.multiple = true;
getSelection().selectAllChildren(p);
p.after(select);
document.execCommand("indent");
document.execCommand("undo");
select.append(new Option("a"));
document.body.offsetHeight; // The box is in the shadow tree
</script>
```

The parts of a control are in a shadow tree that the page can't see. It is made when it is first needed, for example by a layout. The history of edits, from `edithistory`, records all changes of nodes while a command runs. So it also recorded how that shadow tree was made, and `undo` reverted that. A list box then crashed the page. Other controls lost their text or button, and got another size.

The history now leaves out the shadow trees of controls. It still records everything that the page has in its own shadow trees. Only `undo` and `redo`, from script or the keyboard, could remove these parts: nothing else takes them out of a shadow tree that is still in use.

## Checks

"Before" is a build with all entries up to `splitorder`. "After" also has the next entry, `contentsvisible`.

| Check | Before | After |
|---|---|---|
| [`undo-in-controls.html`](../bench/undo-in-controls.html): 21 controls and six commands, each undone once or twice, compared with a new control. Also edits in open and closed shadow roots of the page, typing in `<input>` and `<textarea>` next to a command, and commands that add or remove a control, with `undo` and `redo` | 154 of 637 differ with controls from the parser. With one made by script, the page crashes | None of 1,141 differs |
| WPT, 1,453 pages of `editing`, `selection`, `input-events` and `html/editing` | | None changes because of this entry. Eight subtests of `delete.html` and `forwarddelete.html` pass because of the next one |
| WPT on the usual 14,356 pages, with separate processes | | None changes for good in 12 more runs |
| `servo_fuzz.py --relayout --kinds edit`, 1,500 pages from seed 44000 | `edit-44354` and `edit-44401` crash. This entry is for `edit-44354` | None fails |
| The same from seed 46000, and 300 pages of each kind from seed 42000 | None fails | None fails |

These are the WPT pages that differ in the run of all pages:

| Page | Full run before | Full run after | Failures in 12 repeats before | After |
|---|---|---|---:|---:|
| `inline-block-baseline-with-block-in-inline-001.html` | passes | fails | 12 | 12 |
| `flexbox-align-self-baseline-horiz-001a.xhtml` | passes | fails | 0 | 0 |
| `event-listener-not-fully-active-navigated.html` | fails | fails | 3 | 3 |
| `moveBefore-range-iframe-crash.html` | passes | fails | 0 | 0 |

Speedometer and the timings were not run. The new check is one flag of a node, and only runs while an edit is recorded.

Two differences are not from edits, and stay. A list box that becomes a drop-down is 1px narrower than a new one. An `<input>` that becomes a file input after it had another type can be 44px high instead of 28px. The test page leaves these out.

## Upstream

Servo's main branch has no history of edits. This belongs to `edithistory`.
