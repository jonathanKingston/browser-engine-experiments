// META: title=An active IndexedDB connection controls when an upgrade proceeds
"use strict";

// Companion to the cached-window cases in indexeddb-history.html. This runs
// under testharness.js without the navigation or the WebDriver runner.
for (const waitForBlocked of [false, true]) {
  promise_test(async t => {
    const name = t.name + Math.random();
    const events = [];
    const first = indexedDB.open(name, 1);
    first.onupgradeneeded = () => {
      first.result.createObjectStore("notes").put("draft", 1);
    };
    const result = request => new Promise((resolve, reject) => {
      request.onerror = () => reject(request.error);
      request.onsuccess = () => resolve(request.result);
    });
    const owner = await result(first);
    t.add_cleanup(() => {
      owner.close();
      return result(indexedDB.deleteDatabase(name));
    });
    owner.onversionchange = t.step_func(event => {
      assert_equals(event.oldVersion, 1);
      assert_equals(event.newVersion, 2);
      events.push("versionchange");
      if (!waitForBlocked) owner.close();
    });
    const upgrade = indexedDB.open(name, 2);
    upgrade.onblocked = t.step_func(() => {
      events.push("blocked");
      owner.close();
    });
    upgrade.onupgradeneeded = () => events.push("upgradeneeded");
    const db = await result(upgrade);
    try {
      assert_array_equals(events, waitForBlocked ?
        ["versionchange", "blocked", "upgradeneeded"] :
        ["versionchange", "upgradeneeded"]);
      assert_equals(db.version, 2);
      assert_equals(await result(db.transaction("notes").objectStore("notes").get(1)), "draft");
    } finally {
      db.close();
    }
  }, waitForBlocked ? "Upgrade waits for a live connection to close after blocked" :
                       "Closing during versionchange lets the upgrade proceed without blocked");
}
