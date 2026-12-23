"""Run the trial's failures as small pages that load no library.

  python3 servo/libraries/reduced.py --browser patched=PATH --browser base=PATH --browser chromium=PATH

Each page has the value Chromium returns. servo/notes/library-trial.md explains the causes.
"""
import argparse
from http.server import BaseHTTPRequestHandler
from pathlib import Path
import json
import shutil
import sys
import threading
import time

from driver import Browser, Failure, Gone, Quiet

SELECT = ("<select id=x><option value=apple>apple<option value=pear selected>pear<option value=plum>plum</select>"
          "<script>log=[];document.addEventListener('change',()=>log.push('change'))</script>")
HIDE = "const a=x.offsetWidth>0;x.style.display='none';return [a,x.offsetWidth,x.getClientRects().length]"
SHADOW = "const r=h.attachShadow({mode:'open'});r.innerHTML='<b>x</b>';const color=()=>getComputedStyle(r.firstChild).color;"
FRAME = "<!doctype html><title>frame</title><p>frame"
CSP = {"Content-Security-Policy": "script-src 'nonce-N'"}
BOX = "width:100px;height:100px;border:10px solid;padding:2px;box-sizing:border-box"


def keys(*pressed):
    def run(b):
        b.js("document.querySelector('#x').focus()")
        b.keys(*pressed)
        time.sleep(0.3)
        return b.js("return document.querySelector('input:checked')?.value ?? x.value")
    return run


def choose_with_keys(b):
    b.js("document.querySelector('#x').focus()")
    b.keys("Down")
    time.sleep(0.3)
    return b.js("return [x.value, x.matches(':valid')]")


def click_option(b):
    b.click("option[value=plum]")
    time.sleep(0.2)
    return b.js("return [x.value, log]")


def state_after_reload(b):
    b.js("history.pushState({n: 2}, '', '?2')")
    b.call("POST", "/refresh")
    return b.js("return [location.search, history.state]")


def back_after_reload(b):
    b.js("history.pushState(null, '', '?2')")
    b.call("POST", "/refresh")
    b.js("window.log = []; addEventListener('popstate', () => log.push('popstate')); history.back()")
    time.sleep(0.8)
    return b.js("return [location.search, log]")


# name: (page, script or function, Chromium's value[, response headers])
PAGES = {
    "number-arrow-key": ("<input id=x type=number value=3>", keys("Up"), "4"),
    "range-arrow-key": ("<input id=x type=range min=0 max=10 value=3>", keys("Right"), "4"),
    "radio-arrow-key": ("<input type=radio name=n value=a><input id=x type=radio name=n value=b checked>", keys("Left"), "a"),
    "select-type-letters": (SELECT, keys("p", "l"), "plum"),
    "select-arrow-key": (SELECT, keys("Down"), "plum"),
    "select-choice-is-valid": ("<select id=x required><option value=''>none<option>a</select>",
                               choose_with_keys, ["a", True]),
    "webdriver-option-click-bubbles": (SELECT, click_option, ["plum", ["change"]]),
    "adopted-stylesheets": ("", "return ['adoptedStyleSheets' in document, 'adoptedStyleSheets' in ShadowRoot.prototype]", [True, True]),
    "svg-shape-rect": ("<body style=margin:0><svg width=40 height=40><circle id=x cx=20 cy=20 r=10 /></svg>",
                       "const r=x.getBoundingClientRect();return [r.x,r.y,r.width,r.height]", [10, 10, 20, 20]),
    "svg-shape-hit": ("<body style=margin:0><svg width=40 height=40><circle id=x cx=20 cy=20 r=10 /></svg>",
                      "return document.elementFromPoint(20,20).id", "x"),
    "svg-point-has-ctm": ("<svg id=x></svg>", "return !x.createSVGPoint || typeof x.getScreenCTM === 'function'", True),
    "range-text-rect": ("<div id=x>text</div>", "const r=document.createRange();r.selectNodeContents(x.firstChild);"
                        "return [r.getClientRects().length, r.getBoundingClientRect().width>0]", [1, True]),
    "range-caret-rect": ("<div id=x>text</div>", "const r=document.createRange();r.setStart(x.firstChild,2);"
                         "const b=r.getBoundingClientRect();return [r.getClientRects().length, b.x>8, b.width, b.height>0]", [1, True, 0, True]),
    "history-state-after-reload": ("", state_after_reload, ["?2", {"n": 2}]),
    "popstate-after-reload": ("", back_after_reload, ["", ["popstate"]]),
    "media-changed-while-loading": ("<link id=l rel=stylesheet href=/slow.css media=print><div id=x>x</div><script>l.media='all'</script>",
                                    lambda b: (time.sleep(1), b.js("return x.offsetWidth"))[1], 100),
    "style-added-to-styled-shadow": ("<div id=h></div>", SHADOW + "color();const s=document.createElement('style');"
                                     "s.textContent='b{color:rgb(1,2,3)}';r.append(s);return color()", "rgb(1, 2, 3)"),
    "hide-block-beside-counter": ("<ol><li>a</ol><div><div id=x>x</div></div>", HIDE, [True, 0, 0]),
    "hide-block-without-counter": ("<p>a</p><div><div id=x>x</div></div>", HIDE, [True, 0, 0]),
    "border-box-computed-width": (f'<div id=x style="{BOX}"></div>', "return [getComputedStyle(x).width, getComputedStyle(x).height]", ["100px", "100px"]),
    "col-span-width": ("<table style='border-spacing:0;width:600px'><col id=x span=2><col><tr><td style='padding:0;width:200px'><td style='padding:0;width:200px'><td></table>",
                       "return x.offsetWidth", 400),
    "repeated-response-header": ("", "const r=new XMLHttpRequest;r.open('GET','/repeated',false);r.send();"
                                 "return r.getAllResponseHeaders().split('\\r\\n').filter((l)=>l.startsWith('x-list'))", ["x-list: 1, 2"]),
    "xml-parse-error": ("", "return new DOMParser().parseFromString('<p>a <<b>b</b></p>','text/xml').querySelectorAll('parsererror').length", 1),
    "noscript-in-inner-html": ("<div id=x></div>", "x.innerHTML='<noscript><i></i></noscript>';return x.querySelectorAll('i').length", 0),
    "frame-document": ("<iframe src=/frameset></iframe>", lambda b: (time.sleep(0.6), b.js(
        "return !!frames[0].document.querySelector('frame')?.contentDocument"))[1], True),
    "nonce-property": ("<script nonce=N>const s=document.createElement('script');s.nonce='N';s.text='window.ran=1';document.head.append(s)</script>",
                       "return window.ran ?? 0", 1, CSP),
    "nonce-attribute": ("<script nonce=N>const s=document.createElement('script');s.setAttribute('nonce','N');s.text='window.ran=1';document.head.append(s)</script>",
                        "return window.ran ?? 0", 1, CSP),
}


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        name = self.path.split("?")[0].strip("/")
        body, kind, headers = "", "text/html; charset=utf-8", []
        if name in PAGES:
            body = "<!doctype html>" + PAGES[name][0]
            headers = list(PAGES[name][3].items()) if len(PAGES[name]) > 3 else []
        elif name == "slow.css":
            time.sleep(0.4)
            body, kind = "#x{width:100px}", "text/css"
        elif name == "repeated":
            headers = [("X-List", "1"), ("X-List", "2")]
        elif name == "frameset":
            body = "<!doctype html><frameset cols='20,80'><frame src=/frame><frame src=/frame></frameset>"
        elif name == "frame":
            body = FRAME
        self.send_response(200)
        for key, value in [("Content-Type", kind), ("Content-Length", str(len(body.encode()))), *headers]:
            self.send_header(key, value)
        self.end_headers()
        self.wfile.write(body.encode())


def run(kind, path, chromedriver, base, names, repeat):
    browser = Browser(kind, path, chromedriver)
    browser.start()
    results = {}
    try:
        for name in names:
            check, seen = PAGES[name][1], []
            for _ in range(repeat):
                try:
                    browser.open(f"{base}/{name}")
                    seen.append(browser.js(check) if isinstance(check, str) else check(browser))
                except Failure as error:
                    seen.append(str(error)[:200])
                except Gone as error:
                    seen.append(f"gone: {error}")
                    browser.stop()
                    browser.start()
            results[name] = seen
    finally:
        browser.stop()
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser", action="append", required=True, metavar="NAME=PATH")
    parser.add_argument("--chromedriver", default=shutil.which("chromedriver"))
    parser.add_argument("--only", help="run the pages whose name contains this")
    parser.add_argument("--repeat", type=int, default=3)
    args = parser.parse_args()
    server = Quiet(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    names = [name for name in PAGES if not args.only or args.only in name]
    failed = False
    for spec in args.browser:
        browser, _, path = spec.partition("=")
        kind = "chromium" if browser == "chromium" else "servo"
        results = run(kind, Path(path).resolve(), args.chromedriver, f"http://127.0.0.1:{server.server_port}", names, args.repeat)
        for name, seen in results.items():
            passes = seen.count(PAGES[name][2])
            failed |= passes < len(seen)
            print(f"{browser:10} {name:32} {passes}/{len(seen)}" +
                  ("" if passes == len(seen) else f"  wanted {json.dumps(PAGES[name][2])}, got {json.dumps(seen[0])}"))
    return failed


if __name__ == "__main__":
    sys.exit(main())
