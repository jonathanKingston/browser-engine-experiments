browser.test.runTests([
  function getManifestIdentifiesTheInstalledPackage() {
    const manifest = browser.runtime.getManifest();
    browser.test.assertEq("Manifest snapshot test", manifest.name);
    browser.test.assertEq(3, manifest.manifest_version);
    browser.test.assertEq("1.0", manifest.version);
  },
  function getManifestReturnsIndependentSnapshots() {
    const first = browser.runtime.getManifest();
    first.name = "Changed by the caller";
    first.background.type = "Changed by the caller";
    const next = browser.runtime.getManifest();
    browser.test.assertEq("Manifest snapshot test", next.name);
    browser.test.assertEq("module", next.background.type);
  }
]);
