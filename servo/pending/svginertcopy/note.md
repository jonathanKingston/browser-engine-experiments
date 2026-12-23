**Serialize an SVG from an inert copy.** Each redraw cloned the `svg` in its own document, so every copied `image`, `img` and handler loaded or ran again. Copies now belong to an inert document.
