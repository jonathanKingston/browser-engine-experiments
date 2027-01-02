# Service worker script loading

Apply `scriptload.patch` after TASKROUTE.md in a clean Servo replay with
`git apply --index --whitespace=error-all`. Check `git write-tree` before
and after applying it.

- Input tree `ea29a8d65a26896d906e3286512b47995858c411`
- Output tree `dc0fd509a2e13b3faa4b99cabc0149ccb60d6158`
- Patch SHA-256 `79451e742486d65db2d0264a5253542e98a1a605ef3e6a01c70cf080e6cdfa15`

Only the web load variant carries the registering client's request and
referrer. A classic worker with the existing pin takes the retained path.
The marker records that choice. It grants no authority. The response,
policy, script and execution checks still run. Failure to use the retained
response cannot fall back to a client fetch. Module loading stays on the
web path.

This prepares for extension workers. Both paths still construct a web
service worker with the existing web global and registration. There is no
extension-owned execution, new binding, preference or active stage.

## Focused checks

Two uninstrumented macOS arm64 builds used the same 27 dependency trees,
dummy media, libwebrtc and release profile with opt-level 0 and 64 codegen
units for servo-script, servo-layout, servo and servoshell.

- Input binary SHA-256 `1c88b9920419c9d82ed4bf6bddec54259340f9795ae87ad22ad21430af1226c0`
- Output binary SHA-256 `6bb1527e635067743ef6423b8a005fc75a2d583ce4d6ba02dc56cb57f92e2af9`

All eight cases per mode passed on each build with temporary headless
profiles. Use the behavior checks in TASKROUTE.md without requiring a
trace. Each run delivered three ordered replies across creator tab closure
and reached redundant after unregister. Additional local checks confirmed
registration removal, dedicated worker synchronous XHR and process exit 0.

Repeat the seven controls in RETAINED.md. For the single-process repeat,
select single in the Browser call and require no content child in place
of the multiprocess child assertion. These two adjustments were local.
Both packages restarted on the same registration with a fresh execution
and no repeat install or script fetch. Each allowed run delivered one cold
reply. Revoked and stale cases delivered none. The ordinary script never
scheduled a fixture startup task. No Crown or full WPT run.
