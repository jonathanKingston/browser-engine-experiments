"""Count trusted edits and changes across focus cycles in a local Servo build.

Run with python3 servo/bench/text-change-on-blur.py PATH_TO_SERVO.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "libraries"))
from driver import Browser  # noqa: E402


def check(browser, kind, restore):
    browser.open(f'data:text/html,<input type="{kind}" id="field" value="a">')
    browser.js("""
        window.edits = [];
        window.changes = [];
        const restoreInListener = arguments[0];
        window.original = field.value;
        field.addEventListener("input", e => {
            edits.push([field.value, e.isTrusted]);
            if (restoreInListener && edits.length === 1) field.value = original;
        });
        field.addEventListener("change", e => changes.push([field.value, e.isTrusted, e.bubbles]));
    """, restore)
    browser.js("field.focus(); field.select()")
    browser.keys("b")
    assert browser.js("return edits") == [["b", True]]
    if not restore:
        browser.js("field.value = original")
    assert browser.js("return field.value") == "a"
    browser.js("field.blur()")
    counts = [browser.js("return changes.length")]

    browser.js("field.focus(); field.select()")
    browser.keys("b")
    assert browser.js("return edits") == [["b", True], ["b", True]]
    assert browser.js("return changes.length") == counts[0]
    browser.js("field.blur()")
    counts.append(browser.js("return changes.length"))
    browser.js("field.focus(); field.blur()")
    counts.append(browser.js("return changes.length"))
    print(kind, "restored in listener" if restore else "restored after typing", counts)
    return counts == [0, 1, 1] and browser.js("return changes") == [["b", True, True]]


def main():
    browser = Browser("servo", Path(sys.argv[1]).resolve())
    try:
        browser.start()
        results = [check(browser, kind, restore)
                   for kind in ("text", "search") for restore in (False, True)]
        assert all(results), "Expected one change for the genuine edit only"
    finally:
        browser.stop()


if __name__ == "__main__":
    main()
