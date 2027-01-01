# Window-close continuation candidate

This candidate preserves opener lookup and `postMessage()` from the script that
just closed its containing window. It depends on the existing
[`remotewindowclose`](../pending/remotewindowclose/servo.patch) candidate. It does
not change sandbox/navigation authorization or remove browsing-context-group
checks.

The pinned `sandbox-top-close.sub.window.html` helper calls `top.close()`, then
reads `parent.opener` and sends its completion message. Closing in another event
loop can remove the top-level WebView before those latter operations finish.
This is a race: the same helper sometimes completes on the dependency baseline.
In the saved bounded run, all 20 popups closed but only one completion arrived.
The original-pin diagnostic and the final-main diagnostic remain distinct from
the dependency baseline; missing remote-opener support also affects those older
controls.

The patch reuses the opener-materialization portion of the existing
[`closingremotewindow`](../pending/closingremotewindow/servo.patch) draft. It also
registers a newly created opener proxy in the normal traced proxy map, preserving
identity and existing discard/group-switch invalidation. It replaces that
draft's missing-WebView group-check bypass with explicit per-document provenance:

- Each pipeline records a weak reference to its document's group at creation.
- A group switch updates only the activating pipeline. Retiring documents keep
  their original group, even when their WebView now hosts another document.
- Every delivery requires the live matching source pipeline and equality with
  the target's **current** group, including while the source WebView still exists.
  A retiring document cannot inherit its replacement document's group. Missing
  pipelines, expired groups and different groups reject the message.
- Source and ancestor contexts must also belong to the original sending
  pipeline's group. A removed or cross-group-reused source identifier yields
  empty ancestry, which the existing receiver maps to a null message source.
  Ordinary same-group navigation retains the browsing-context identity.
- Pipeline exit removes the record. The weak reference keeps neither the group
  nor its event loops alive.

The [independent patch](../bench/close-lifecycle/closingwindowcontinuation.patch)
applies to Servo tree `0e45cb6d0fec33a1d28311c528a64cbd24caacf0` (reviewed main plus
`remotewindowclose`) and produces
`33cea1990565602214a517b4984e4bf03ccc828f`. Other dependency trees are unchanged.
Do not apply it together with the old `closingremotewindow` draft. Promotion must
reconcile the separate remote-close authorization/opener split and regenerate
pending metadata for that actual dependency chain; this candidate does not
rewrite the historical pending batch's trees or measurements.

While this validation was queued, `origin/main` advanced to commit
`60222c40e845bc65e11accb777d00c054ae3c857`, stage 3054 (`quietprocessexit`). It
already includes `closingremotewindow` at stage 3049. The reduced
[follow-up patch](../bench/close-lifecycle/closingwindowgroups.patch) therefore
contains only the group-provenance and source-ancestry correction plus proxy
registration. Its clean
application record uses the composed historical baseline
`ae885e8ce81459439f129443d22d4459510420d0`, not a claim of validation against stage
3054. The integration owner must apply and test it against the active source
trees. Do not apply both variants of this candidate.

The behavior follows the [HTML window-close algorithm](https://html.spec.whatwg.org/multipage/nav-history-apis.html#dom-window-close),
which marks a window closing before queued destruction. No intentional
specification departure or new preference is introduced.

## Validation

Candidate engine compilation and runtime validation are **pending** in the
current-main integration thread. At its coordinator's request, this task
cancelled only its own still-queued historical-base build before compilation
started, avoiding a duplicate engine build. No candidate browser or crown pass
is claimed. Official WPT reports, local lifecycle observations and component
checks are separate evidence. Port-collision attempts are invalid harness runs
and cannot contribute an engine score.

The fresh dependency-baseline WPT selection has 20 pages (19 OK, one TIMEOUT) and
63 named subtests (57 PASS, four FAIL, one TIMEOUT, one NOTRUN). The allowed-close
case times out and leaves the final denied-close case unrun. The four failures
are `crossOriginIsolated` prerequisites in the single-process build; their later
popup assertions were not reached. Those limitations must remain separate from
the close-completion result.

Frozen runtime runners preserve the 16-case lifecycle selection, 20 repetitions
of the exact pinned allowed-close helper, four opener-identity controls and the
20-page WPT selection. The original-pin 14-case attribution uses its separately
saved earlier fixture and CLI flags; it is not silently compared as if it were
the expanded 16-case selection.

The earlier [extracted guard checks](../results/close-lifecycle/group-guard/results.json)
run the exact source expressions on real `Rc`/`Weak` identities with 12 routing
cases and one lifetime check per variant. The stricter historical baseline loses
valid closing-source delivery; the candidate restores it. The
[follow-up comparison](../results/close-lifecycle/group-guard-followup/results.json)
instead starts with the permissive missing-WebView guard. It records seven
invalid acceptances in that baseline and verifies that the replacement rejects
them while retaining valid original-group delivery. Passing baseline assertions
in that comparison confirms those defects; it does not mean the baseline is
safe. These retained records describe the initial candidate tree
`2748cc9ee5b498fb0898548fa54b08a1da77b277`. Integration review then found that its
live-WebView shortcut could still assign a retiring pipeline its replacement
document's group. The intermediate candidate removes that shortcut for all messages;
its additional live-switch controls have separate records. Component checks do
not simulate IPC, actual pipeline creation or browser teardown.

The retained [strict-baseline comparison](../results/close-lifecycle/group-guard-pipeline-identity/strict/results.json)
and [permissive-baseline comparison](../results/close-lifecycle/group-guard-pipeline-identity/missing-webview-bypass/results.json)
each contain 19 routing cases and one lifetime check. A live retiring document
in group A cannot target replacement group B, including through the same WebView
identifier, but can still reach a remaining group-A target. The active
replacement document in B can reach B. Unknown, mismatched and uninitialized
pipeline identities are denied. The strict baseline accepts five invalid live
source cases; the permissive baseline accepts those and seven invalid closing
cases. That candidate, tree `29a2070362bc04d1590b138d16f5854984c387a0`, rejects
all of them. A separate
[source review](../results/close-lifecycle/pipeline-group-initialization.json)
verifies every construction and activation path, without claiming that this
substitutes for current-main engine validation.

Integration review found a further source-identity gap in that intermediate
candidate: routing used the recorded group, but ancestry looked up raw context
identifiers. After a group switch reused an identifier, the receiver could be
sent a replacement context. The final candidate shares
`browsing_context_in_group_of_pipeline` between target selection and every
ancestry step, always using the original sender. The authorization follow-up
can reuse this helper without defining a duplicate.

The final [strict routing checks](../results/close-lifecycle/group-guard-ancestry/strict/results.json)
and [permissive routing checks](../results/close-lifecycle/group-guard-ancestry/missing-webview-bypass/results.json)
repeat all 19 routing cases and the lifetime check against tree
`33cea1990565602214a517b4984e4bf03ccc828f`. The
[paired ancestry checks](../results/close-lifecycle/group-guard-ancestry/ancestry-bounded/results.json)
compare the intermediate and final trees with the same ten fixtures, including
empty, single-context, nested, and 4,096-context inputs. Four fixtures expose
unwanted source or ancestor contexts before the fix and filter them afterward.
Valid same-group delivery, same-group navigation identity and target denial
remain unchanged. The message-construction tail, including origin forwarding,
is byte-identical. These checks compile the exact source prefix and helpers
against minimal identity maps; they do not execute IPC, lifecycle transitions
or `MessageEvent.source` conversion. The
[source review](../results/close-lifecycle/source-ancestry-review.json) records
that receiver behavior and confirms the initialization paths are unchanged.

## Remaining dependency issue and dashboard treatment

The existing dependency has a separate remote disowned-opener failure:
`popup.opener = null` changes the local proxy, but the constellation's
`Pipeline.opener` remains populated. An opaque-origin iframe can still observe
that remote opener. This candidate does not fix or hide that result; the saved
disowned case must remain failing when evaluating opener conformance.

This is an unlanded lifecycle candidate, not a new resolved security finding.
Keep the active dashboard's security findings and historical WPT totals
unchanged. Its fresh focused results can be linked as candidate evidence after
validation, without changing the separately recorded pending replay count.
