"""Check archived Orca observations or exercise the entry fixture in headless Servo."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from servo_browser import Browser

ROOT = Path(__file__).resolve().parents[1] / "servo"
PAGE = ROOT / "bench/reader/entry.html"
RESULTS = ROOT / "results/reader-trial"
SERVO_3110 = "222223ba9f1088e7571bc62ab5bbe3c3445d3c1677a0b8f8dfbfac3ed16a1c1e"
STEPS = (("field", "empty-start", "", 0), ("type", "one-end", "x", 1), ("clear", "empty-start", "", 0))


def outcome(steps, native):
    """Stop at the first missing observation. A key echo says nothing about the field."""
    if [s["step"] for s in steps[:2]] != ["load", "enter-page"] or "page-click" not in steps[1]["dom"]:
        return "missing page setup"
    for i, (name, marker, value, caret) in enumerate(STEPS, 2):
        if i >= len(steps) or steps[i]["step"] != name:
            return f"missing {name}"
        step = steps[i]
        if step.get("interrupted"):
            return f"{name} interrupted"
        if step["dom"] != [marker]:
            return f"{name} DOM mismatch"
        if native:
            entry = step.get("entry", {})
            if (name == "field" and "focus city" not in step["events"]) or "page/city" not in step["focused"]:
                return f"{name} missing page focus"
            if (entry.get("role") != "entry" or entry.get("name") != "Destination" or
                    "editable" not in entry.get("states", [])):
                return f"{name} wrong entry"
            if entry.get("value") != value or entry.get("caret") != caret:
                return f"{name} native text or caret mismatch"
    if len(steps) != len(STEPS) + 2:
        return "unexpected extra step"
    return "DOM and AT-SPI" if native else "DOM only"


def check():
    digest = sha256(PAGE.read_bytes()).hexdigest()
    for name, mode, expected in (("default", "servo-default", "DOM only"),
                                 ("series-on", "servo-on", "field interrupted"),
                                 ("firefox", "firefox", "DOM and AT-SPI")):
        data = json.loads((RESULTS / f"entry-{name}.json").read_text())
        if data["fixture"] != {"index.html": digest} or data["browser"] != mode:
            raise ValueError(f"{name}: different fixture or mode")
        if mode.startswith("servo-") and data["sha256"] != SERVO_3110:
            raise ValueError(f"{name}: different archived Servo binary")
        steps = data["steps"]
        result = outcome(steps, mode != "servo-default")
        failures = ["field interrupted"] if mode == "servo-on" else []
        if result != expected or data["failures"] != failures:
            raise ValueError(f"{name}: unexpected result {result}")
        if mode == "servo-default" and steps[0]["page"]:
            raise ValueError("Expected no page tree with the archived defaults")
        if mode == "servo-on":
            field = steps[0]["page"]["city"]
            if (len(steps) != 3 or steps[-1]["dom"] != ["empty-start"] or steps[-1].get("browser_exit") != 101
                    or field["role"] != "entry" or field["name"] != "Destination"
                    or "editable" not in field["states"]):
                raise ValueError("Expected an interrupted field step after DOM focus")
        print(f"Archived {mode}: {result}")


def key(browser, value):
    actions = [{"type": event, "value": value} for event in ("keyDown", "keyUp")]
    browser.call("POST", "/actions", {"actions": [{"type": "key", "id": "keyboard", "actions": actions}]})


def exercise(browser, inert):
    browser.call("POST", "/url", {"url": PAGE.as_uri()})
    # The archived page sent fixed markers to loopback. Keep them in memory here.
    browser.run("""
        const input = document.querySelector('#city');
        window.markers = [];
        window.record = marker => markers.push(marker);
        if (arguments[0]) {
            input.inert = true;
            const after = document.createElement('button');
            after.id = 'after';
            after.textContent = 'Next';
            document.body.append(after);
        }
    """, inert)
    expected = [("after", "", 0, [])] * 2 if inert else [
        ("city", "", 0, ["empty-start"]),
        ("city", "x", 1, ["one-end"]),
        ("city", "", 0, ["empty-start"]),
    ]
    keys = ("\ue004", "x", "\ue003")  # Tab, x, Backspace
    for press, (focused, value, caret, markers) in zip(keys, expected):
        key(browser, press)
        got = browser.run("""
            const el = document.querySelector('#city');
            return [document.activeElement.id, el.value, el.selectionStart, el.selectionEnd, markers.splice(0)];
        """)
        if got != [focused, value, caret, caret, markers]:
            raise ValueError(f"DOM check failed after {press!r} (inert={inert}): {got}")
    print("Headless DOM: inert entry skipped" if inert else "Headless DOM: focus, type and clear passed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--check", action="store_true", help="check the archive offline, including the interruption")
    mode.add_argument("--servo", type=Path, help="run the DOM controls only with this servoshell binary")
    args = parser.parse_args()
    if args.check:
        check()
    else:
        with TemporaryDirectory() as home:
            env = {key: home for key in ("HOME", "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME")}
            with Browser(args.servo, env=env) as browser:
                exercise(browser, False)
                exercise(browser, True)


if __name__ == "__main__":
    main()
