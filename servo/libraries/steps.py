"""The checks, written once for the DOM that every app shares."""
import json

from driver import Failure

STEPS = []
ALL = ("react", "vue", "svelte", "angular", "jquery")
FRAMEWORKS = ALL[:4]
FORM = {"name": "", "agree": False, "color": "red", "fruit": "pear", "multi": ["b"], "bio": "hi",
        "level": 3, "qty": 1}
ORDER = "return [...document.querySelectorAll('#list > li')].map((li) => li.dataset.id).join(',')"
ACTIVE = "return document.activeElement?.id || document.activeElement?.localName"


def step(feature, libraries=ALL, page=""):
    def add(function):
        STEPS.append({"name": function.__name__.replace("_", "-"), "feature": feature,
                      "libraries": libraries, "page": page, "run": function})
        return function
    return add


def form_state(b, **changed):
    b.until("return JSON.parse(document.querySelector('#form-state').textContent)", {**FORM, **changed})


def same(got, expected, what):
    if got != expected:
        raise Failure(f"{what}: wanted {expected!r}, got {got!r}")


@step("First render")
def first_render(b, lib):
    title = {"jquery": "jQuery"}.get(lib, lib.capitalize())
    same(b.js("return /^\\w+ \\d+\\.\\d+\\.\\d+$/.test(document.querySelector('#title').textContent)"), True, "title")
    same(b.text("#title").split()[0], title, "library")
    same(b.js(ORDER), "1,2,3,4,5", "list")
    b.expect("#view-text", "Home view")
    form_state(b)


@step("Keyed lists")
def list_changes(b, lib):
    """Every change keeps the kept rows' elements and typed text, and the new order lays out in order."""
    b.js("for (const li of document.querySelectorAll('#list > li')) { li.mark = li.dataset.id; li.querySelector('input').value = 'n' + li.dataset.id; }")
    for button, order in [
        ("ins-front", "100,1,2,3,4,5"), ("ins-mid", "100,1,101,2,3,4,5"), ("append", "100,1,101,2,3,4,5,102"),
        ("remove", "100,101,2,3,4,5,102"), ("reverse", "102,5,4,3,2,101,100"), ("swap", "100,5,4,3,2,101,102"),
    ]:
        b.click(f"#{button}")
        b.until(ORDER, order)
        same(b.js("return [...document.querySelectorAll('#list > li')].filter((li) => +li.dataset.id < 100 && "
                  "(li.mark !== li.dataset.id || li.querySelector('input').value !== 'n' + li.dataset.id)).length"),
             0, f"rows rebuilt by {button}")
        same(b.js("const tops = [...document.querySelectorAll('#list > li')].map((li) => li.getBoundingClientRect().top);"
                  "return tops.every((top, i) => !i || Math.abs(top - tops[i - 1] - 22) < 1)"), True, f"layout after {button}")
    b.click("#clear")
    b.until(ORDER, "")
    b.click("#reset")
    b.until(ORDER, "1,2,3,4,5")


@step("Keyed lists")
def list_keeps_focus(b, lib):
    """Inserting before a focused row leaves its focus and caret alone."""
    b.click("li[data-id='3'] input")
    b.keys("abc", "Left")
    b.js("document.querySelector('#ins-front').click()")
    b.until(ORDER, "100,1,2,3,4,5")
    same(b.js("const a = document.activeElement; return [a.closest('li')?.dataset.id, a.value, a.selectionStart]"),
         ["3", "abc", 2], "focused row")


@step("Animated list moves", ("vue", "svelte"))
def list_flip(b, lib):
    b.js("""window.moved = false; const row = document.querySelector('#flip-list [data-id="1"]');
      const watch = () => { if (getComputedStyle(row).transform !== 'none') moved = true; requestAnimationFrame(watch); }; watch();""")
    b.click("#flip-reverse")
    b.until("return [...document.querySelectorAll('#flip-list li')].map((li) => li.dataset.id).join('')", "4321")
    b.until("return moved", True)
    b.until("return getComputedStyle(document.querySelector('#flip-list [data-id=\"1\"]')).transform", "none")
    b.until("return document.querySelector('#flip-list [data-id=\"1\"]').className.includes('flip')", False)


@step("Controlled inputs")
def text_input(b, lib):
    b.click("#name")
    b.keys("hello")
    form_state(b, name="HELLO")
    same(b.js("return document.querySelector('#name').value"), "HELLO", "input value")


@step("Controlled inputs")
def text_caret(b, lib):
    """Typing in the middle of rewritten text keeps the caret there."""
    b.click("#name")
    b.keys("AD", "Left", "B")
    form_state(b, name="ABD")
    same(b.js("return document.querySelector('#name').selectionStart"), 2, "caret")
    b.keys("C")
    form_state(b, name="ABCD")


@step("Controlled inputs")
def text_edit_keys(b, lib):
    b.click("#name")
    b.keys("ABCD", "Backspace", "Home", "Shift+Right", "X")
    form_state(b, name="XBC")
    b.keys("Control+a", "Z")
    form_state(b, name="Z")


@step("Controlled inputs")
def textarea(b, lib):
    b.click("#bio")
    b.keys("Control+a", "one", "Enter", "two")
    form_state(b, bio="one\ntwo")


@step("Controlled inputs")
def number_input(b, lib):
    b.click("#qty")
    b.keys("Control+a", "42")
    form_state(b, qty=42)


@step("Controlled inputs")
def number_arrow_keys(b, lib):
    b.click("#qty")
    b.keys("Control+a", "42", "Up")
    form_state(b, qty=43)


@step("Controlled inputs")
def range_input(b, lib):
    b.js("document.querySelector('#level').focus()")
    b.keys("Right", "Right")
    form_state(b, level=5)


@step("Selects and forms")
def checkbox_radio(b, lib):
    b.click("#agree")
    form_state(b, agree=True)
    b.click("#c-blue")
    form_state(b, agree=True, color="blue")


@step("Selects and forms")
def radio_arrow_keys(b, lib):
    b.click("#c-blue")
    b.keys("Left")
    form_state(b)


@step("Selects and forms")
def checkbox_space(b, lib):
    b.js("document.querySelector('#agree').focus()")
    b.keys("Space")
    form_state(b, agree=True)


@step("Selects and forms")
def select_option(b, lib):
    b.click("#fruit option[value=plum]")
    form_state(b, fruit="plum")
    same(b.js("return document.querySelector('#fruit').selectedIndex"), 2, "selectedIndex")


@step("Selects and forms")
def select_keyboard(b, lib):
    b.js("document.querySelector('#fruit').focus()")
    b.keys("p", "l")
    form_state(b, fruit="plum")


@step("Selects and forms")
def select_multiple(b, lib):
    b.click("#multi option:last-child")
    b.until("return JSON.parse(document.querySelector('#form-state').textContent).multi.includes('c')", True)


@step("Selects and forms")
def submit(b, lib):
    """Validation blocks the first submit. Enter then sends every field."""
    b.click("#submit")
    same(b.text("#submitted"), "", "submitted without the required field")
    same(b.js(ACTIVE), "req", "focus after a failed submit")
    b.click("#req")
    b.keys("there", "Enter")
    # Angular adds an index to the values of a multiple select.
    expected = {"multi": ["1: 'b'"] if lib == "angular" else ["b"], "name": "", "color": "red", "fruit": "pear", "bio": "hi", "level": "3", "qty": "1", "req": "there"}
    b.until("return document.querySelector('#submitted').textContent !== ''", True)
    same(json.loads(b.text("#submitted")), expected, "submitted")


@step("Selects and forms")
def reset(b, lib):
    b.click("#name")
    b.keys("a")
    b.click("#agree")
    form_state(b, name="A", agree=True)
    b.click("#reset-form")
    form_state(b)
    b.until("return [document.querySelector('#name').value, document.querySelector('#agree').checked]", ["", False])


@step("Form actions", ("react",))
def form_action(b, lib):
    b.click("#todo")
    b.keys("milk", "Enter")
    b.expect("#action-result", "saved milk")
    b.until("return document.querySelector('#todo').value", "")


@step("Event delegation")
def click_bubbles(b, lib):
    b.click("#deep")
    b.expect("#counts", "1,1")
    b.click("#stop")
    b.click("#deep")
    b.expect("#counts", "2,2")


@step("Event delegation")
def hover(b, lib):
    b.move("#title")
    b.move("#hover", 50, 0)
    b.move("#hover-child")
    b.move("#title")
    b.expect("#hover-log", "EL")


@step("Event delegation")
def keys_and_focus(b, lib):
    b.click("#keys")
    b.keys("a", "Enter", "Escape", "Down", "Shift+B")
    b.expect("#key-log", "a Enter Escape ArrowDown Shift B ")
    b.click("#name")
    b.expect("#focus-log", "FB")


@step("Routing")
def routing(b, lib):
    path = "return location.pathname.split('/').slice(2).join('/') + location.search"
    b.js("window.kept = true")
    b.click("#nav-about")
    b.expect("#view-text", "About view")
    b.click("#nav-item")
    b.expect("#view-text", "Item 7 q=x")
    b.until(path, "item/7?q=x")
    b.click("#nav-prog")
    b.expect("#view-text", "Item 9 q=prog")
    for method, text, where in [("back", "Item 7 q=x", "item/7?q=x"), ("back", "About view", "about"),
                                ("back", "Home view", ""), ("forward", "About view", "about"),
                                ("forward", "Item 7 q=x", "item/7?q=x")]:
        b.call("POST", f"/{method}")
        b.expect("#view-text", text)
        b.until(path, where)
    same(b.js("return window.kept"), True, "page kept")


@step("Routing", page="item/7?q=deep")
def deep_link_reload(b, lib):
    b.expect("#view-text", "Item 7 q=deep")
    b.click("#nav-about")
    b.expect("#view-text", "About view")
    b.call("POST", "/refresh")
    b.expect("#view-text", "About view")
    b.js("history.back()")
    b.expect("#view-text", "Item 7 q=deep")


def observed(b, button, fallback, content, text):
    b.js("""window.fell = false; new MutationObserver(() => { if (document.querySelector(arguments[0])) fell = true; })
      .observe(document.body, { childList: true, subtree: true });""".replace("arguments[0]", json.dumps(fallback)))
    b.click(button)
    b.expect(content, text)
    same(b.js("return fell"), True, "fallback shown")
    b.until("return document.querySelector(arguments[0]) === null", True, fallback)


@step("Lazy-loaded modules")
def lazy_module(b, lib):
    observed(b, "#load-lazy", "#lazy-fallback", "#lazy-content", "lazy module loaded")


@step("Async loading")
def async_data(b, lib):
    observed(b, "#load-async", "#async-fallback", "#async-content", "from the server")


@step("Portals and dialogs")
def portal(b, lib):
    b.click("#open-modal")
    b.until(ACTIVE, "modal-close")
    same(b.js("return document.querySelector('#portal-root').contains(document.querySelector('#modal'))"), True, "in the portal")
    b.click("#modal-btn")
    b.expect("#modal-count", "1")
    if lib in ("react", "vue"):
        # React events also bubble through the component tree. Vue uses the DOM's.
        b.expect("#portal-bubbles", "2" if lib == "react" else "1")
    b.keys("Escape")
    b.until("return document.querySelector('#modal')", None)
    b.click("#open-modal")
    b.until(ACTIVE, "modal-close")
    b.keys("Enter")
    b.until("return document.querySelector('#modal')", None)


@step("Portals and dialogs")
def dialog(b, lib):
    b.click("#open-dialog")
    b.until("return document.querySelector('#dialog').open", True)
    b.until(ACTIVE, "dialog-input")
    b.click("#dialog-ok")
    b.expect("#dialog-result", "ok")
    same(b.js("return document.querySelector('#dialog').open"), False, "open")
    b.js("document.querySelector('#dialog').returnValue = 'cancelled'")
    b.click("#open-dialog")
    b.until("return document.querySelector('#dialog').open", True)
    b.keys("Escape")
    b.until("return document.querySelector('#dialog').open", False)


@step("Transitions")
def transition(b, lib):
    """The panel fades in, and stays in the page until it has faded out."""
    b.js("""window.seen = []; const watch = () => { const p = document.querySelector('#panel');
      seen.push(p ? Number(getComputedStyle(p).opacity) : -1); requestAnimationFrame(watch); }; watch();""")
    partial = "return seen.some((o) => o > 0.02 && o < 0.98)"
    b.click("#toggle-panel")
    b.until("return seen.at(-1)", 1)
    same(b.js(partial), True, "partly opaque while entering")
    b.js("seen.length = 0")
    b.click("#toggle-panel")
    b.until("return document.querySelector('#panel')", None)
    b.until(partial, True)


@step("View transitions", ("react",))
def view_transition(b, lib):
    b.click("#toggle-vt")
    b.until("return !!document.querySelector('#vt-panel')", True)
    b.click("#toggle-vt")
    b.until("return !!document.querySelector('#vt-panel')", False)
    b.click("#nav-about")
    b.expect("#view-text", "About view")


@step("Deferred updates", ("react",))
def deferred_value(b, lib):
    b.click("#query")
    b.keys("fast typing")
    b.expect("#deferred", "fast typing")


@step("Scoped styles", FRAMEWORKS)
def scoped_styles(b, lib):
    color = "return getComputedStyle(document.querySelector(arguments[0])).color"
    b.until(color, "rgb(255, 0, 0)", "#box-in")
    b.until(color, "rgb(0, 0, 255)", "#box-out")
    if lib == "vue":
        b.until(color, "rgb(1, 2, 3)", "#deep-box")


@step("Custom elements")
def custom_element(b, lib):
    label = "return document.querySelector('#ce').shadowRoot.querySelector('button').textContent"
    b.until(label, "ce:2:0")
    b.click("#ce")
    b.until(label, "ce:2:2")
    b.expect("#ce-total", "2")
    b.click("#ce-step")
    b.until(label, "ce:5:2")
    same(b.js("return document.querySelector('#ce').shadowRoot.querySelector('slot').assignedElements()[0]?.id"),
         "slotted", "slot")


@step("Custom elements")
def adopted_stylesheet(b, lib):
    same(b.js("return getComputedStyle(document.querySelector('#ce').shadowRoot.querySelector('button')).color"),
         "rgb(200, 0, 0)", "color from an adopted stylesheet")
    same(b.js("return getComputedStyle(document.querySelector('#slotted')).fontWeight"), "700", "::slotted")


@step("Custom elements", ("vue", "svelte", "angular"))
def own_custom_element(b, lib):
    """An element made with the library itself."""
    part = "const b = document.querySelector('#own-ce').shadowRoot?.querySelector('button') ?? null; return b && "
    b.until(part + "b.textContent", "own:2:0")
    same(b.js(part + "getComputedStyle(b).color"), "rgb(0, 128, 0)", "style")
    b.js("document.querySelector('#own-ce').shadowRoot.querySelector('button').click()")
    b.until(part + "b.textContent", "own:2:1")
    b.click("#ce-step")
    b.until(part + "b.textContent", "own:5:1")
    b.js("document.querySelector('#own-ce').setAttribute('label', 'new')")
    b.until(part + "b.textContent", "new:5:1")


@step("Layout and observers")
def relayout(b, lib):
    b.expect("#cell-width", "160")
    b.click("#more-cols")
    b.expect("#cell-width", "103")
    same(b.js("return document.querySelector('#circle').getAttribute('r')"), "15", "circle")


@step("Layout and observers")
def intersection(b, lib):
    b.expect("#foot", "unseen")
    b.js("document.querySelector('#foot').scrollIntoView()")
    b.expect("#foot", "seen")


@step("Raw HTML and SVG")
def raw_html_svg(b, lib):
    same(b.js("return document.querySelector('#raw').innerHTML"),
         '<b class="r">raw</b>cell' if lib == "angular" else '<b data-raw="1">raw</b>cell', "raw HTML")
    same(b.js("const c = document.querySelector('#circle'); return [c.namespaceURI, c instanceof SVGCircleElement]"),
         ["http://www.w3.org/2000/svg", True], "circle")


@step("Raw HTML and SVG")
def svg_geometry(b, lib):
    same(b.js("const c = document.querySelector('#circle'); return [c.getBBox().width, c.getBoundingClientRect().width]"),
         [20, 20], "circle")


def hydrated(b, lib):
    b.until("return typeof window.__hydrate", "function")
    b.js("window.walk = () => { const w = document.createTreeWalker(document.querySelector('#ssr-root'), 1); const out = []; while (w.nextNode()) out.push(w.currentNode); return out; };"
         "window.before = walk()")


@step("Hydration", FRAMEWORKS, page="hydrate.html")
def hydrate(b, lib):
    """Hydration keeps every server-rendered element, then the page responds."""
    hydrated(b, lib)
    b.js("__hydrate()")
    b.click("#ssr-inc")
    b.until("document.querySelector('#ssr-inc').click(); return Number(document.querySelector('#ssr-inc').textContent.split(' ')[1]) > 1", True)
    same(b.js("const now = walk(); return [now.length, now.every((n, i) => n === before[i])]"),
         [b.js("return before.length"), True], "elements kept")
    b.click("#ssr-toggle")
    b.expect("#ssr-more", "more")
    b.click(".ssr-input")
    b.keys("End", "!")
    b.expect("#ssr-echo", "server!")
    same(b.js("return document.querySelector('h2').textContent"), f"Hello {lib.capitalize()} & <friends>", "text")
    same(b.js("return window.__errors_recoverable ?? []"), [], "hydration errors")


@step("Hydration", ("react", "angular"), page="hydrate.html")
def input_before_hydration(b, lib):
    """Text typed before hydration survives it. Angular also replays an earlier click."""
    hydrated(b, lib)
    if lib == "angular":
        b.click("#ssr-inc")
        b.js("__hydrate()")
        b.expect("#ssr-inc", "Count 1")
        return
    b.click(".ssr-input")
    b.keys("End", "?")
    b.js("__hydrate()")
    b.until("return document.querySelector('.ssr-input').value", "server?")
    b.keys("!")
    b.expect("#ssr-echo", "server?!")


@step("Streamed HTML", ("react",), page="stream.html")
def streaming(b, lib):
    b.until("return document.querySelector('#stream-root').textContent.replace(/\\s+/g, ' ')", "slower part 0slow part 0", timeout=8)
    b.js("__hydrate()")
    b.until("document.querySelector('#part-1').click(); return document.querySelector('#part-1').textContent > 'slower part 0'", True)
    b.click("#part-2")
    b.expect("#part-2", "slow part 1")
    same(b.js("return __errors_recoverable"), [], "hydration errors")
