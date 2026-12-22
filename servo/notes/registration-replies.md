# Registration replies on the service worker candidate

Two registration paths leave callers waiting in [#260](https://github.com/jonathanKingston/browser-engine-experiments/pull/260). The first correction rejects registration when its client window is already closed. The second returns a rejected job result to the waiting script if the constellation refuses the request before the manager receives it.

## Six macOS controls

These are matched arm64 release builds using the dummy media backend. The first two columns are the [baseline and #260](../results/batches/webcodecsaudiodecoder-serviceworkers-registration.json.gz). Each of the next two columns adds one change. The [direct comparison](../results/batches/webcodecsaudiodecoder-swresult-registration.json.gz) preserves the two remaining timeouts.

| WPT page | 889 | #260 | [swclosed](../pending/swclosed/focused.json.gz) | [swresult](../pending/swresult/focused.json.gz) |
| --- | --- | --- | --- | --- |
| register-closed-window | Pass | Timeout | Pass | Pass |
| http-to-https-redirect-and-register | One failed assertion | Timeout | Timeout | One failed assertion |
| registration-basic | Fails | Pass | Pass | Pass |
| activation-after-registration | Fails | Pass | Pass | Pass |
| registration-service-worker-attributes | Fails | Timeout | Timeout | Timeout |
| extendable-event-waituntil | Fails | Timeout | Timeout | Timeout |

Both corrections recovered one assertion each. The redirect page now completes its second assertion. Its first assertion already failed before #260.

I repeated the first four pages twice, reversing the build order between repeats. The page and assertion outcomes were identical in all three comparisons. The saved copies cover the [candidate](../results/batches/webcodecsaudiodecoder-serviceworkers-registration-repeat.json.gz), [closed window](../results/batches/serviceworkers-swclosed-registration-repeat.json.gz), [registration result](../results/batches/swclosed-swresult-registration-repeat.json.gz) and [overall change](../results/batches/webcodecsaudiodecoder-swresult-registration-repeat.json.gz).

These fixes leave the worker lifecycle and event handling unfinished. They do not address the separate crash reported on the 1,587-page Linux comparison. Neither that selection nor a full WPT run was repeated with these corrections.
