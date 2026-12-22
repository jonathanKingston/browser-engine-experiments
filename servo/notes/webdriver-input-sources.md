# WebDriver input sources at stage 882

Reusing an active mouse ID for a keyboard command could stop the dispatcher on both stages 846 and 881. The corrected build returned HTTP 400 with `invalid argument` on macOS and Linux arm64. The original mouse still worked, and the same ID accepted key actions after release. A Rust test checks all 36 combinations of source and action types, including the three pointer subtypes.

The [325-page Mac comparison](../results/focused/actionsource.json.gz) lost one page and two assertions. The affected cases involve releasing actions in an iframe and closing a browsing context on pointer down. A select test changed from failure to timeout. The same selection kept every page and assertion status on Linux. The [larger Mac comparison](../results/batches/wdcaret-actionsource.json.gz) gained two pages and lost none, with the pointer assertion still lost. Neither pair introduced a new crash.

Across the [entire series since stage 846](../results/batches/mapcontext-actionsource.json.gz), the Mac build passed 1,806 of 3,185 pages, up from 1,686. Of the 120 gains, Firefox and Safari both pass 84 and at least one passes 107. Linux passed 1,808, up from 1,689. Neither platform lost a page in this comparison. These focused measurements leave the full score unchanged.
