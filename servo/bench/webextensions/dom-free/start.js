(() => {
    "use strict";
    if (typeof document !== "undefined" || typeof window !== "undefined" ||
        typeof fetch !== "undefined" || typeof browser !== "undefined" ||
        typeof chrome !== "undefined" || typeof SharedArrayBuffer !== "undefined" ||
        typeof pageMarker !== "undefined" || "pageExpando" in Object.prototype ||
        "realmMarker" in globalThis) {
        throw new Error("unexpected binding or stale state");
    }
    globalThis.realmMarker = 37;
    Object.prototype.fixtureExpando = 5;
    let count = 0;
    globalThis.onProbe = () => ++count;
    return globalThis.realmMarker + ({}).fixtureExpando;
})();
