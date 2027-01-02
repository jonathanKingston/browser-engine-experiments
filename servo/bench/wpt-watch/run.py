"""Stage three upstream WPT pages separately and optionally run them with Servo."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys
from urllib.request import urlopen

HERE = Path(__file__).resolve().parent
SUPPORT = ("tools", "resources", "common", "images", "fonts", "wpt", "LICENSE.md")


def blob(data):
    return hashlib.sha1(f"blob {len(data)}\0".encode() + data).hexdigest()


def page_bytes(page, wpt, source):
    name = page["path"]
    original = wpt / name
    before = blob(original.read_bytes()) if original.exists() else None
    if before != page["previous_blob"]:
        raise ValueError(f"Unexpected pinned page: {name}")
    if source:
        data = (source / name).read_bytes()
    else:
        url = f"https://raw.githubusercontent.com/web-platform-tests/wpt/{page['commit']}/{name}"
        with urlopen(url, timeout=30) as response:
            data = response.read()
    if blob(data) != page["blob"] or hashlib.sha256(data).hexdigest() != page["sha256"]:
        raise ValueError(f"Unexpected upstream page: {name}")
    return data


def copy_support(wpt, tests):
    digest = hashlib.sha256()
    for name in SUPPORT:
        src, dest = wpt / name, tests / name
        if src.is_dir():
            shutil.copytree(src, dest)
        else:
            shutil.copyfile(src, dest)
        for path in sorted(dest.rglob("*")) if dest.is_dir() else [dest]:
            if path.is_file():
                digest.update(path.relative_to(tests).as_posix().encode() + b"\0")
                digest.update(hashlib.sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def prepare(wpt, source, out):
    pins = json.loads((HERE / "cases.json").read_text())
    harness = json.loads((HERE / "../../harness/h2flow.json").read_text())
    if pins["wpt"] != harness["wpt"] or pins["h2flow"] != harness["trees"]["h2flow"]:
        raise ValueError("WPT or h2flow pin changed")
    if out.is_relative_to(wpt) or (source and out.is_relative_to(source)):
        raise ValueError("Use an output directory outside both inputs")
    out.mkdir(mode=0o700)
    pages = {p["path"]: page_bytes(p, wpt, source) for p in pins["pages"]}
    tests, meta = out / "tests", out / "meta"
    meta.mkdir()
    if copy_support(wpt, tests) != pins["support_sha256"]:
        raise ValueError("Expected a clean h2flow export")
    for name, data in pages.items():
        path = tests / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    sys.path.insert(0, str(tests / "tools"))
    import localpaths  # Register the pinned WPT packages.
    from manifest.manifest import Manifest, write

    manifest = Manifest(str(tests))
    manifest.update([(name, None, True) for name in pages], parallel=False)
    path = meta / "MANIFEST.json"
    write(manifest, str(path))
    if hashlib.sha256(path.read_bytes()).hexdigest() != pins["manifest_sha256"]:
        raise ValueError("Unexpected WPT manifest")
    urls = sorted(test.id for kind, _, items in manifest for test in items)
    if urls != sorted("/" + name for name in pages):
        raise ValueError("Unexpected WPT selection")
    (out / "urls.txt").write_text("".join(url + "\n" for url in urls))
    print(*urls, sep="\n", flush=True)


def run(out, binary):
    tests = out / "tests"
    certs = tests / "tools/certs"
    sys.path.insert(0, str(tests))
    from wptrunner import wptrunner

    sys.argv = [
        "wptrunner", "--product=servo", "--headless", "--processes=1",
        "--tests", str(tests), "--metadata", str(out / "meta"), "--run-info", str(tests),
        "--no-install-fonts", "--no-manifest-download", "--no-manifest-update",
        "--no-restart-on-unexpected", "--no-pause-after-test", "--enable-webtransport-h3",
        "--ca-cert-path", str(certs / "cacert.pem"),
        "--host-key-path", str(certs / "web-platform.test.key"),
        "--host-cert-path", str(certs / "web-platform.test.pem"),
        "--binary", str(binary), "--webdriver-binary", str(binary),
        "--browser-version", binary.name, "--binary-arg=--multiprocess",
        "--binary-arg=--pref=network_http_proxy_uri=", "--binary-arg=--pref=network_https_proxy_uri=",
        "--binary-arg=--download-dir=" + str(out / "downloads"),
        "--log-wptreport", str(out / "wptreport.json"), "--log-raw", str(out / "raw.log"),
        "--log-mach=-", "--log-mach-level=warning", "--include-file", str(out / "urls.txt"),
        "--test-types", "testharness", "--",
    ]
    (out / "downloads").mkdir()
    return wptrunner.main()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wpt", type=Path, required=True, help="clean h2flow export")
    parser.add_argument("--out", type=Path, required=True, help="new scratch directory")
    inputs = parser.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--source", type=Path, help="offline root with the three upstream pages")
    inputs.add_argument("--fetch", action="store_true", help="download the three pinned pages")
    parser.add_argument("--binary", type=Path, help="run from the corresponding Servo root")
    args = parser.parse_args()
    if args.binary and not Path("resources/wpt-prefs.json").is_file():
        parser.error("Run from the Servo directory containing resources/wpt-prefs.json")
    out = args.out.resolve()
    prepare(args.wpt.resolve(), args.source.resolve() if args.source else None, out)
    if args.binary:
        return run(out, args.binary.resolve())


if __name__ == "__main__":
    sys.exit(main())
