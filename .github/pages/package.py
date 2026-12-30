"""Validate this reviewed Skim edition before creating a clean Pages artifact."""
from base64 import b64encode
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

FILES = {
    "assets/favicon.svg": "2bd70dd67ad53367f2ed5f6c3baa9deca492bca8eb2f90730e902e060077ed27",
    "assets/inter-bold.woff2": "0eeb4cc7e82c29f8d0f59ff1a523acbab6ef9156e10b0b58924f10e5523edf99",
    "assets/inter.woff2": "8522966e1cbe765a6e9574b0ea4f2b9d04b33baba843fdfe455e245c26d47c37",
    "assets/mono.woff2": "67e1e8acc933323784cae48200ec4cef56cfe2236db52ced7c868ba87a0128b9",
    "assets/print.css": "e66cf764bce5f9f8551af90a5a068cb709717ab07c4ccea6fcc5356fc8b898ed",
    "assets/skim.webp": "a7141469270443f49b26ae8f50567a8ab9ea7919446cbf1488fdcc912dfcd333",
    "dashboard/dashboard.css": "cf3afeada32a55aacb4f7c955329147f23148e630a4711797f38978a73c32705",
    "dashboard/data.json": "d039d018c0b7cefa88d466cd56f650f0312c5b26d679b904782a490132dec20a",
    "dashboard/index.html": "660bdf016a4f47e6e03a2ebd43f1081a44310947a0af2ab05d19644abee05bc1",
    "dashboard/latest.json": "c8d0e5c4a695445446a9857cdb5481b076e2a33e4b0dd5e3eae2f7038c261b5b",
    "dashboard/notices.txt": "32b71b33f127d36ebd7dd80dfc5b9d423b1a73a1132c62b0266c5089e9b1f6ae",
    "index.html": "5af90a85344e68061da49ebc869e6e6a0a15ad3b14ead4198a7775b3b4fccb37"
}


def check(test, reason):
    if not test:
        raise SystemExit(reason)


def integrity(data):
    return "sha256-" + b64encode(sha256(data).digest()).decode()


def package(source, target):
    check(source.is_dir() and not source.is_symlink(), "Expected the site directory")
    files = {}
    for path in source.rglob("*"):
        name = path.relative_to(source).as_posix()
        check(not path.is_symlink(), f"Symbolic link: {name}")
        if path.is_dir():
            check(name in {"assets", "dashboard"}, f"Unknown directory: {name}")
            continue
        check(name in FILES and path.is_file() and path.stat().st_nlink == 1, f"Unexpected file: {name}")
        data = path.read_bytes()
        check(sha256(data).hexdigest() == FILES[name], f"Review the content of {name}")
        files[name] = data
    check(files.keys() == FILES.keys(), "Incomplete release")

    html = files["dashboard/index.html"].decode()
    notices = files["dashboard/notices.txt"].decode()
    check("connect-src 'self';" in html and ".github.io/" not in html, "Expected a local dashboard")
    scripts = re.findall(r"<script>(.*?)</script>", html, re.S)
    check(len(scripts) == 2 and all(integrity(s.encode()) in html for s in scripts), "Check inline script hashes")
    for name in ("data.json", "latest.json"):
        data = files["dashboard/" + name]
        check(integrity(data) in html, f"Check the integrity attribute for {name}")
        check(f"{sha256(data).hexdigest()}  {name}" in notices, f"Check source notice for {name}")
    results = json.loads(files["dashboard/data.json"])
    comparisons = json.loads(files["dashboard/latest.json"])
    check(results["updated"] in html and comparisons["checked"] in html, "Review result dates")
    check(html.count("<h1>") == 1 and "<h1>Engine progress</h1>" in html, "Review the main heading")
    check(html.count("Results as of ") == 1 and "Results updated " not in html, "Review the results timestamp")
    check("name: 'Skim'" in html and "name: 'Skim (estimate)'" in html and "Servo nightly" in html,
          "Review the comparison labels")
    check("Source run " in html and "MIT License" in notices and notices.count("SIL OPEN FONT LICENSE") >= 2,
          "Check provenance and licenses")

    target.mkdir(exist_ok=False)
    for name, data in files.items():
        path = target / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    print(f"Verified {len(files)} files, {sum(map(len, files.values()))} bytes")


if __name__ == "__main__":
    package(Path("site"), Path(sys.argv[1]))
