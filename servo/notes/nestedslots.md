# Animations, slots, parts and small API fixes

The ten entries from `animationdependencies` to `nestedslots` share one matched pair, saved with `nestedslots`, against `areafocus` on 3,874 pages. It gained 48 page passes and 75 assertions, and lost no page pass. Safari passes 44 of the new pages, and Chrome or Firefox fails 30 of those. The pair ran on Ubuntu 24.04 x86_64 with the dummy media backend. No full run includes these entries yet.

The one lost assertion is in `html/semantics/forms/the-select-element/customizable-select/selectedcontent-does-not-clone-omitted-subtrees.html`. It checks that selecting an option does not copy the contents of an `<object>` into `<selectedcontent>`. It passed before only because selecting an option from script did not update `<selectedcontent>` at all. The other two assertions in that file, which update it in other ways, already failed.

Known gaps:

* `::slotted()` still rejects pseudo-elements that Servo does not support, such as `::picker-icon` and `::scroll-marker`.
* Interpolation of `font-size: initial` does not follow a change of the font family.
