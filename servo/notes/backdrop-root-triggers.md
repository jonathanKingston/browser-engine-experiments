# Backdrop root triggers

`backdroproot` lost two pages in the [run of the pending patches together](https://github.com/jonathanKingston/browser-engine-experiments/pull/287). Both references use `will-change: opacity`, which the patch treats as a backdrop root. The tests expect the same from a `view-transition-name` and from an opacity animation held by a forwards fill. Before the patch neither side was limited, so both pages passed for the wrong reason.

Three stages on top of `backdroproot` add the missing triggers. They are separate because they follow other specifications and reach further than backdrop filters, and because `backdroproot` adapts an upstream pull request by Shubham Gupta. Kept apart, it can still be dropped when that change reaches the pin.

| Trigger | Specification | Covered by |
|---|---|---|
| Root element | Filter Effects 2 | Already the limit. `backdroproot` adds no surface for it |
| `filter`, `opacity`, `mask-image`, `clip-path`, `backdrop-filter`, `mix-blend-mode` | Filter Effects 2 | `backdroproot` |
| `mask-border` | Filter Effects 2 | Not supported by Servo |
| `will-change` naming one of these | Filter Effects 2 | `backdroproot`, except `mask-image`, which `willchangemask` adds |
| `view-transition-name` other than `none` | View Transitions 1 and 2 | `viewtransitionname` |
| Captured in a view transition | View Transitions 1 and 2 | Not applicable, since Servo cannot start one |
| Animation or transition in effect | Web Animations 1 | `animationwillchange` |
| Animation current but not in effect | Web Animations 1 | Missing, see below |

`view-transition-name` did not parse before, even with experimental features on. `viewtransitionname` turns on the preference Stylo already has for it. The specification gives the property three effects in the same list, so the stage adds the stacking context and flattening of 3D transforms as well as the backdrop root.

`animationwillchange` sets the internal `will-change` bits from the declarations at the animation and transition cascade levels. It works for CSS and script animations, and goes away when the effect does. `getComputedStyle` still returns the author's `will-change`. The rule covers every property, so an animated `transform` forms a stacking context and a containing block even while its value is `none`.

An animation in its delay without a backwards fill should also count. It has no declarations in the cascade, so it does not, and `side-effects-of-animations-current.html` still fails. An effect that starts or stops now causes a relayout when it changes these bits, as a change to `will-change` does. For an opacity animation this used to be a repaint. The cost has not been measured.

## Measurements

The [focused pair](../results/focused/animationwillchange.json.gz) compares the series with `audiocompressor` and `backdroproot` against the same tree with all three stages. It covers 5,476 URLs chosen before measuring: every page that mentions `backdrop-filter`, `view-transition-name` or `will-change`, the directories for view transitions, filters, masking, compositing, transforms, animations, transitions and positioning, and 200 other CSS pages. Both builds ran twice on Linux x86_64, in the order before, after, after, before.

Thirteen pages gained a pass, five of them passed by both Chrome and Safari. No page or assertion was lost, and every gain repeated. The two pages above are among them. `navigation/chromium-paint-holding-timeout.html` passed in one of the two runs without the stages and timed out in the other three. The stages were only measured together.

Separate pages changed the container from script and compared the screenshot with a static one. They start, pause, finish and cancel CSS and script animations, end a transition, and add, rename and remove a name. On 35 such cases for the backdrop root, 21 were wrong without the stages and one with them, the delay described above. On eight for the containing block of an animated transform, four were wrong before and none after. The fuzzer found no difference between incremental and fresh layout on 108 pages with either build. It does not generate `view-transition-name`, and leaves animations out of that comparison.
