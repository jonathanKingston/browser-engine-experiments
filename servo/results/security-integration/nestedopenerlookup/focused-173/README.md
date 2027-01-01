The frozen 173 selection is the previous 172 URLs plus `embedded-opener-remove-frame.html`. Both endpoints use the exact recovered WPT wrapper and identical new 3110 runner, pinned pristine WPT, preferences, full resources and empty expectations. All source, binary, resource and input postchecks passed.

The only changed assertion is `opener of discarded nested browsing context`: FAIL before, PASS after. Its auxiliary-window control passes on both. Counts change from 1682 PASS/82 FAIL/5 TIMEOUT to 1683 PASS/81 FAIL/5 TIMEOUT across 1769 assertions; page statuses remain 170 OK/1 ERROR/1 PASS/1 TIMEOUT. No other assertion changed status.

The full corrected four runs across two modes plus 52 tabs are reported separately. This packet retains all existing failures and does not claim every focused test passes. Raw reports are unchanged; archive paths are portable while the original command paths in records remain faithful to execution.

`evidence.tar.gz` (13 MB) is left out of `main` to keep clones small. It is in [the original branch](https://github.com/jonathanKingston/browser-engine-experiments/blob/49dc940bca6d105f460ce6f920aaa8dd86b6991f/servo/results/security-integration/nestedopenerlookup/focused-173/evidence.tar.gz), and `packet.json` has its hash.
