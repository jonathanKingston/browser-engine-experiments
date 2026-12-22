# Corrections in stages 849–867

These stages correct earlier ones, or the base engine, where they differ from a specification. The [13,596-page comparison](../results/focused/querytransition.json.gz) covers the affected CSS areas, HTML parsing, embedded content, the navigation API, custom elements, MathML and SVG. It gained 49 pages and 72 assertions, and lost three pages with one assertion each. Both builds ran on Linux x86-64. Intermediate stages were not built, so use the replay to isolate one.

* `shape-outside-016.html` measures its text before the web font arrives. It failed 9 of 50 repeats before the patches and 8 of 50 after. `execution-timing/077.html` failed 4 of 50 before and 5 of 50 after.
* `content-visibility-web-animation-in-auto-subtree.html` failed once and then passed all 53 repeats on each build, including three reruns of its original group. It expects an animation 1 ms from its end to finish within two frames.
* `back-forward-multiple-frames.html` times out now and then on both builds.
* WPT shows no change for stages 853, 858, 859, 861–863, 866 and 867. Local pages reproduced each of these problems before the patches and passed after them. Chromium 158 agrees with all of them except the dispose order in stage 861.
* Stage 867 has a cost. Restyling 20,000 elements in 100 size containers took 80 ms instead of 74 ms, using medians of 12 alternating launches just before main's stages 826–848 were added.
