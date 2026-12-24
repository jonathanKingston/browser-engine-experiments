# Ruby layout

`rubylayout`, `rubyposition`, `rubyalign`, `rubyhidden` and `rubydecoration` implement [CSS Ruby Annotation Layout](https://drafts.csswg.org/css-ruby-1/). They are off by default, like other experimental features. `layout_css_ruby_enabled` turns on all of them, and so does `--enable-experimental-web-platform-features`.

## How it works

Bases stay in the paragraph around them, as ordinary inline boxes. That keeps font fallback, shaping, white space, bidi and line breaking the same as for other text. Each annotation is a small block formatting context of its own.

- `flow/ruby.rs` pairs bases with annotations while the box tree is built. It creates the anonymous boxes, and handles white space, `rtc` and nested ruby.
- `flow/inline/ruby.rs` measures a column, which is one base with its annotations. It lays the annotations out once the width of the column is known, and places them when the line gets its final position.

A column is as wide as its base or its widest annotation. A spanning annotation shares any extra width equally between the columns below it.

## What is missing

- Breaking a line inside an annotated base or an annotation. The default styles don't allow it, but a page can.
- Space between ideographs for `space-around` and `space-between`. Space only goes between words, as in `text-align: justify`.
- `ruby-overhang`, `ruby-merge`, and `inter-character` for `ruby-position`.
- Text in an annotated base does not take part in `text-align: justify`.
- `::first-line` styles in annotations. The bases do get them.
- Underlines from an ancestor leave out the space added beside a base.

Five tests get worse:

- `css-ruby/ruby-justification-001` wants the second base right after the first one below a wide spanning annotation. The specification [divides the space equally](https://drafts.csswg.org/css-ruby-1/#interlinear-inline), and so do we.
- `css-overflow/line-clamp/line-clamp-026` wants annotations to stay inside a tall line. Firefox and Safari fail it too.
- `css-ruby/pseudo-first-line` changes the color and side of annotations with `::first-line`. Firefox and Safari fail it too.
- `css-ruby/break-within-bases/overflow-wrap-break-word` loses two assertions, which Firefox and Safari fail too. They need line breaks inside a base.
- `css-ruby/ruby-intrinsic-isize-002` fails with a font that kerns a space and an "A", such as Times on macOS or Liberation Serif. The reference has plain text, so Servo kerns it. CSS Ruby [forces `isolate`](https://drafts.csswg.org/css-ruby-1/#bidi) on a base, and [shaping stops](https://drafts.csswg.org/css-text-3/#boundary-shaping) at such a boundary. Stage 1756 has the same width for a `span` with `unicode-bidi: isolate`. The page passes with the default font on Linux.

`html/rendering/bidi-rendering/unicode-bidi-ua-rules` loses two assertions, because it wants `unicode-bidi: normal` on `ruby` and `rt`. CSS Ruby [forces `isolate`](https://drafts.csswg.org/css-ruby-1/#bidi) on them, and Firefox fails both too.

## Checks

Pages made random ruby trees and applied random script changes to them, such as new text, moved elements and other styles. They compared the boxes and text with a fresh layout of the same tree. Some of the pages used `::first-line`, `::first-letter` or `text-wrap: balance`. None of about 50,000 trees differed or crashed. Leaving out one style change on purpose made the page report differences.

`servo/bench/ruby-caret.html` moves the caret out of annotations. Outside a `ruby`, the anonymous ruby box also holds the annotations, and it used to become its own parent. Looking for the paragraph around the caret then never ended.
