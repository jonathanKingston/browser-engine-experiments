# Current3177 policy and isolation pair

The matched 173-page pristine-WPT comparison has exactly two improvements:
markup CSP handler reports now use the expected source position. All other
named statuses are unchanged, with no missing result or lost pass. Passing
subtests increase from 1,686 to 1,688; 76 existing FAIL and five TIMEOUT subtests
remain. The shared-buffer page error and page timeout are unchanged. An
asynchronous assertion-order difference preserves the same names/statuses/messages.
[The review](review-notes.json) and [comparison](comparison.json) retain details.

The separate one-page multiprocess noopener-isolation supplement passes all four
assertions on both endpoints. The same page's four single-process failures remain
explicit in the 173-page selection. This is not a 405-page union or a general
cross-origin-isolation claim.

The first attempt mislabeled a pristine checkout as `h2flow` and stopped before
any browser launch. Its logs, old plans and wrapper are preserved unchanged.
[preparation.json](preparation.json) records the correction to the exact pristine
WPT tree `7aa2c28b`; no test or expectation changed. All four final runs pass
source, resource and harness pre/postchecks, including explicit process-mode
observations. `evidence.tar.gz` retains 44 verified records/drivers/raw logs and
reports; [packet.json](packet.json) maps original paths and hashes. Shared frozen
runner inputs remain in the core and mode archives.
