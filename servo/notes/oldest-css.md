# Oldest shared CSS tests

These are the pages under `css/` that Chrome and Safari both pass and Servo is still expected to fail, ordered by when WPT first had each test. On 23 December 2026 the dashboard's list held 2,891 of them. [The full ranking](oldest-css.tsv) has one row per page. [Pages outside CSS](oldest-platform.md) have their own ranking.

## Method

- The date is the earliest one found by following the file back through WPT's history at the pin, across renames.
- Within an age group, pages that Firefox also passes come first.
- The last column names the open pull request that already covers a page, either because one of its entries gained the page or because it works on that whole area. That is 1,026 pages, which leaves 1,865.
- The dates in `results/first-added.tsv.xz` come from a separate script. They differ on 32 pages, 12 of them by a year or more, and on none of the oldest 300 unclaimed pages.

Some dates need care, and the fourth column of the ranking marks them:

- **Bulk imports.** Large commits brought in whole suites. The tests are at least that old.
- **Files that were deleted and added again.** The earlier date is used.
- **Renames that also edited the file.** These are matched by name, so a few could be wrong.

The age of the feature is only a second signal. It rarely changes the order: the oldest groups are borders, backgrounds, transforms, writing modes and the `style` attribute. Fonts come later than expected. Most of the remaining `css-fonts` pages are from 2019–21.

## Age and area

| First added | Pages | Not covered by an open PR | Of which Firefox passes | Largest uncovered areas |
| --- | ---: | ---: | ---: | --- |
| up to 2012 | 277 | 116 | 112 | css-transforms 70, css-borders 18, css-syntax 10, css-style-attr 6, css-masking 4 |
| 2013–14 | 89 | 87 | 85 | css-shapes 26, css-masking 20, css-backgrounds 9, css-writing-modes 9, css-flexbox 5 |
| 2015–16 | 104 | 101 | 94 | css-images 29, css-ui 19, css-writing-modes 14, css-masking 12, css-borders 8 |
| 2017–18 | 257 | 232 | 205 | css-typed-om 33, css-writing-modes 22, css-position 19, css-scroll-anchoring 17, css-contain 16 |
| 2019–21 | 746 | 575 | 495 | css-sizing 48, filter-effects 43, css-fonts 43, css-grid 40, css-pseudo 31 |
| 2022–24 | 953 | 472 | 361 | css-text 43, css-sizing 36, css-flexbox 31, css-grid 27, css-writing-modes 27 |
| 2025–26 | 465 | 282 | 200 | filter-effects 24, css-writing-modes 20, css-backgrounds 19, css-grid 17, css-text 16 |

The list is an estimate. It starts from a full run on macOS and applies the later focused results. On Linux at stage 1143, 29 of the oldest 300 uncovered pages already pass, mostly `border-radius` and the `style` attribute. Run the pages before looking for a cause.
