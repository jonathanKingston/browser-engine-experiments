# Scroll-driven animations

The five stages from `scrolltimelines` to `stickytimelines` add [scroll-driven animations](https://drafts.csswg.org/scroll-animations-1/) and the parts of [Web Animations Level 2](https://drafts.csswg.org/web-animations-2/) they need. They are behind `layout_css_scroll_driven_animations_enabled`, which is off by default and on in Servo's experimental configuration.

## Results

These results are from before the stages moved onto the scroll snap entries, and before `scriptsvgtransforms` was added. After the move, `scroll-animations` gave the same result for every directory in one run. The rest of the group has not been measured again.

The pair compares `workerfetchbody` with the other four stages on Linux x86-64 with the dummy media backend. It covers all of `scroll-animations`, `web-animations`, `css-animations`, `css-transitions`, `cssom-view` and `resize-observer`, with the sticky positioning and typed OM property tests. Each build ran twice, and both runs of a build gave the same result for every assertion. The stages were built and measured only together. Each one also passes a type check with the rooting lint. The container has no IPv6, so the runner skipped the WebTransport server, which these pages do not use.

| Directory | `workerfetchbody` | `stickytimelines` | Pages |
|---|---:|---:|---:|
| `scroll-animations/css` | 2 | 106 | 112 |
| `scroll-animations/scroll-timelines` | 6 | 50 | 56 |
| `scroll-animations/view-timelines` | 2 | 36 | 51 |
| `scroll-animations/crashtests` | 10 | 14 | 14 |
| `scroll-animations/animation-trigger` | 9 | 9 | 56 |
| `scroll-animations/responsive` | 0 | 0 | 1 |
| `css/css-animations` | 196 | 199 | 220 |
| `web-animations/interfaces` | 40 | 41 | 47 |

Nothing changed in the other directories. Of 178 pages under `scroll-animations` that Chrome, Firefox and Safari all passed on wpt.fyi, 170 pass.

One page is lost. `view-timelines/view-timeline-sticky-inline-ancestor.html` compares a sticky inline box with a sticky block. Without the feature both animations were missing, so the two values were equal. Servo does not support sticky inline boxes, and the values now differ.

## Design

- A timeline keeps one sample of its scroll container. All timelines are sampled at the start of a frame, before `requestAnimationFrame` callbacks. Timelines that are new or whose range changed are sampled once more after the `ResizeObserver` steps. A scroll during the frame counts from the next one, and `getComputedStyle()` does not take a new sample.
- Script samples every CSS animation whose `animation-timeline` is not `auto`. The clock in Stylo skips them.
- Names are looked up after each reflow, by walking the flat tree if any animation on the page uses a name. Pages without named timelines do not pay for this. A large page with them may need an index.
- Progress ignores transforms, as the specification asks. Sticky boxes move the subject while it scrolls, so an edge can meet the scrollport over a range of offsets. These are found by bisection with the sticky positioning code that painting uses.
- Keyframes such as `entry 25%` get their position when the timeline is sampled. If a rule has any, script also generates its missing first and last keyframes.
- Servo draws an inline SVG from a copy of its markup, which includes the computed transforms. `scriptsvgtransforms` takes a new copy when a script sample moves a shape. Without it, neither a scroll-driven transform nor one from `element.animate()` was drawn.

## Where the specification and the tests differ

Playing, no overflow and infinite iterations are also in the [list of differences](specification-differences.md). Turning off `layout_css_scroll_driven_animations_enabled` turns them off with the whole feature.

- **The end of a timeline.** Web Animations Level 2 [includes both endpoints](https://drafts.csswg.org/web-animations-2/#at-timeline-boundary) of an effect at the boundary of its timeline. These stages follow it, like Firefox and Safari. `css/view-timeline-animation.html` agrees. Five tentative pages expect what Chrome does and fail: `block-view-timeline-current-time`, its `vertical-rl` variant, `block-view-timeline-nested-subject`, `inline-view-timeline-current-time` and `range-boundary`.
- **Playing.** The specification stops the play procedure if the hold time is unresolved. An animation on a scroll timeline would then never get its start time, so that step is skipped for these timelines.
- **No overflow.** The text for `ViewTimeline` says that a timeline is inactive if its container does not overflow. The formula for its progress has no such condition and the tests need the timeline to be active.
- **Infinite iterations.** `updateTiming({iterations: Infinity})` throws for a scroll timeline because WPT expects it. We did not find this in the specification.
- **Finished animations.** One that has finished keeps its time if its timeline becomes inactive, because a hold time does not depend on the timeline.

## Known gaps

- `animation-trigger`, `timeline-trigger` and `trigger-scope` are a separate feature and are not started. Their 60 pages are in the measured group, and nine passed already.
- `view-timeline-inset: auto` should use `scroll-padding`, which `scrollpadding` adds. The two are not connected yet, so it counts as zero.
- Servo drops the scroll offset of a box while it has `overflow: visible`, computes `overflow: clip` next to a scrollable axis to `hidden`, and does not support `position: sticky` on inline boxes.
- SVG elements do not work as subjects of a view timeline. Inside an SVG, only animated transforms are drawn. An animated `fill`, for example, is not. This is the same for animations on the document timeline.
- `animation-delay` as a percentage and the layout of a `fieldset` with a legend account for a few more failures.
- `getCurrentTime()` with a range name is missing. No browser passes its test.
- `timeline-scope` does not compare the tree of a name in a shadow tree.
- A box that shrinks can leave its container with a stale `scrollHeight`. This also happens without these stages and leads to a stale timeline.

## Checks beyond WPT

- The layout fuzzer with `--relayout` gives the same result on both builds for 225 pages. One of them, `svg-24`, is intermittent and showed a stale layout in 6 of 10 repeats on each build.
- A separate random test changed the styles, names, ranges and scroll offsets of nested scrollers, then compared each animation with one on a fresh copy of the final page. The final build ran 337 comparisons without a difference. Earlier runs of this test found two bugs, since fixed, and the finished animation described above. Pages where the scroll geometry itself was stale were left out.
- After the move, the same test ran 497 comparisons with one difference, a finished animation that also differs on the older build.
- SVG shapes moved by a scroll timeline, by `element.animate()` with a scroll timeline and by a paused animation that script seeks are drawn in the same place as shapes with a `transform` attribute. This holds on first load, after a change and after canceling.
- Huge, tiny, empty and invalid lengths, ranges, durations and iteration counts do not crash or hang.
- With the preference off, the interfaces and properties are absent.

Not tested: macOS and Windows, large pages with many named timelines, and accessibility trees.

Drop these stages when upstream Servo ships the feature.
