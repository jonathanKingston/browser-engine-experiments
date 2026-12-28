# Browser-owned registration prerequisite

Apply `owner.patch` after the patches in ASYNC.md in an isolated checkout.
Use `git apply --index --whitespace=error-all` and verify `git write-tree`.

* Before 37cee2f7fa219239b486de5900d1b0858e6e78ea
* After 56c524b149242ffdcca95d3ad2d60bd38846f28e
* Patch SHA-256 6d9be1461f3a52bdf3fbdfd9877a9744100bab9262030e1aa48ae297f08da11c
* Manifest SHA-256 d29d0fe189b0a723cbc077b06dc2045f8eb798786534188026b3b000a7a8d09e
* Script SHA-256 f4c04b5f7b516913e3de9f580e20ca9c8e5d7253a53bb968a4b0159594f3201c

Use only the patched headless binary built from this exact tree. Verify the
package hashes under components/servo/worker-owner before building. From
the directory containing this driver, supply the digest of that reviewed build.

    for mode in off temporary owned; do
        python3.11 check_owner.py "$binary" --reviewed-binary-sha256 "$digest" --mode "$mode"
    done

The opt-in run allocates fresh data and cache directories for one browser
instance. Its owner holds a registration outside the web service worker
manager. A process-local profile identity, install generation, grant epoch
and one-use startup handle have separate lifetimes. The compiled package
is the exact global-only variant from the preceding experiment. Installation
compares both digest labels and complete bytes, then retains the static copy.
The test uses synthetic approval and no persistent state.

The owner checks mismatched package fields, duplicate install and startup,
cross-profile review and startup, revoke and regrant, disable, reinstall,
stale generation and distinct opaque origins. The final registration has
generation three. Servo's StorageKey::new refuses its opaque origin. The
browser checks the retained entry on each event loop iteration. No URL,
web request or IPC message can look up this slot.

On optimized arm64 macOS with dummy media, libwebrtc and site-per-process,
three owned runs and two runs each with the switch off and temporary storage
passed. Each page failed to install identical package bytes, activated and
removed an ordinary worker at the same path, and saw zero remaining web
registrations. No runtime binding was visible on the page, dedicated worker
or ordinary service worker. The explicit WebDriver shutdown returned zero
and released the owner. Closing windows alone leaves WebDriver alive.

## Remaining boundary

There is no listener execution in this experiment. The web path constructs
ScopeThings from a client global, browsing context, WebView and request
client. Its manager and storage connectors are indexed by web storage key.
The next step needs a host-only startup channel and a worker environment
with its own principal and no borrowed web client or storage connectors.
Recheck grant and execution identity before dispatch. Do not derive an
extension identity from an origin string or publish this registration to
the web manager. No full WPT or Crown run was performed.
