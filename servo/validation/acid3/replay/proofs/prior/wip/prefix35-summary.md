# Bounded prefix35 overlap supplement

The corrected kit's formatted profile was compared with52 incoming feature payloads from the already-frozen existing PR inventory. All 37 local payload hashes match the profile, including the explicit `formatted/` overrides for `columnslice` and `nooverflow`. Inherited main stages were excluded when identifying incoming features. See [prefix35-inventory.json](prefix35-inventory.json).

The paired source-file checks in [prefix35-commute.json](prefix35-commute.json) are textual compatibility diagnostics only. They use isolated indexes and the candidate's frozen parent tree. A patch that already cannot apply to that parent is classified as a pre-existing preimage/prerequisite mismatch, not as a new combination conflict. Matching both application orders is not type-checking or runtime validation.

| Existing work | Relationship to corrected kit | Decision |
| --- | --- | --- |
| #213 streamiterator | Adds `ReadRequest::AsyncIterator`; kit `pipechunks` adds `ReadRequest::Pipe` and private chunk transport. Both shared files commute in both orders. | Distinct fixes; do not drop pipechunks as a duplicate. No combined runtime claim. |
| #213 tree-counting preferences | Shares both preference files with `classcss`; direct textual conflict. | Preserve both independent preference gates if integrated later; resolve source together. |
| #213 focusvisiblekeys | Direct context/import conflict with objectchild in document/focus.rs. | Retain child-navigable focus handling; review this separate keyboard feature if composing them. |
| #130 collection attributes | Direct conflicts with iteratorremoval's document registry, objectchild's window handling and weakcursor's collection cache. Other shared hunks require its earlier prerequisites. | Existing hold remains; do not replace the known weakcursor variant wholesale. |
| #164 focusVisible | Existing object-child focus guard/API concern is outside a passing text-hunk check. | Preserve the earlier integration hold and explicit child-container guard review. |
| #167 embedded-image URL | Hunks apply, but new request_url initialization is bypassed by kit objectchild's new from_object_response path. | Initialize the already supplied original URL when composing; retain separate final-response URL uses. No duplicate loader/getter fix. |
| #167 nested SVG use | Adjacent SVG import conflict with objectsize; preserve both QualName and SVGIntrinsicSize. Other behavior is distinct from object sizing and viewport work. | Keep #167 separate from the frozen projection until corrected. |
| #180 backdrop roots | Direct display-list conflict with rootgroup plus the independent preserve-3d/nested-capture concerns. | Reuse selected existing work only after correction and validation; held, not a kit replacement. |
| #165 older masks/clips | Some preimages already differ on this newer prefix; earlier API incompatibilities remain. | No new compatibility claim from isolated shared-file successes. |

The #167 semantic finding was independently reviewed by `/root/css_review`; see [prefix35-167.md](prefix35-167.md). That review uses the full corrected endpoint, checks 63 of 64 exact hunk preimages, and records the single SVG context conflict separately from the cleanly applying URL-path gap. The eight-failure/PR map and original measured selections are separate artifacts; no WPT results from another source endpoint are transferred to this prospective combined source.

No active queue, engine source, proposal, WPT source or expectation was changed. This supplement does not alter the ten 859–868 candidate decisions. #177/875 porting remains owned by the integration agent.
