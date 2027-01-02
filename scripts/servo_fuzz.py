"""Fuzz servoshell with seeded pages aimed at the features in the Servo series."""
import argparse
import codecs
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import random
import re
import signal
import subprocess
import tempfile
import threading
import time

from replay_servo import process_flags
import servo_sanitizer

DONE = "FUZZ-DONE"
DIFF = "FUZZ-DIFF"
AGAIN = "FUZZ-AGAIN"
STALE = "stale layout"
# A log is read up to this size. The first failure names the page.
LOG_LIMIT = 64 << 20
PAGE = """<!DOCTYPE html><meta charset=utf-8>
<script>const $=i=>document.getElementById('e'+i),V=[];
const T=f=>{try{let r=f();if(r&&r.catch)r.catch(()=>0)}catch(e){}};
const L=()=>{document.documentElement.offsetHeight;document.elementFromPoint(50,50)};
const F=()=>new Promise(r=>{let d=0,g=()=>d++||r();requestAnimationFrame(()=>setTimeout(g,0));setTimeout(g,300)});
</script>
"""

LENGTHS = ("0 1px 7px 33.3px 100px 250px -5px 1e7px 1e38px 50% 100% -20% 200% 1em 3lh 10vw 5cqw 1ex "
           "calc(50%_-_20px) calc(1px/0) calc(100%*-1) min(10px,5%) max(1em,30%) clamp(1px,10%,2px) "
           "auto min-content max-content fit-content fit-content(20px) stretch anchor-size(width) "
           "anchor-size(--a_height,5px) none 0.01px 33554431px").split()
TRACKS = ("none auto 1fr 0fr 50px 20% min-content max-content minmax(0,1fr) minmax(10px,auto) "
          "minmax(50%,min-content) fit-content(30px) repeat(3,10px) repeat(auto-fill,40px) "
          "repeat(auto-fit,minmax(20px,1fr)) repeat(auto-fill,0px) subgrid subgrid_[a]_[b] "
          "subgrid_repeat(auto-fill,[x]) subgrid_repeat(3,[a]_[b_c]) [a]_20px_[b]_1fr_[c] "
          "repeat(2,[a]_1fr_[b]) repeat(1000,1px) 1e30px 1e7fr").split()
LINES = ("auto 1 2 -1 -3 span_2 span_1000 1/3 2/-1 a b/c span_a/3 5/2 -10000 10000 1/span_3 "
         "a_2/b_-1").split()
SHAPES = ("circle() circle(0) circle(50%_at_10px_10px) circle(farthest-side) ellipse(10px_0) "
          "ellipse(closest-side_farthest-side) inset(10%) inset(60%) inset(5px_round_50%) "
          "polygon(0_0,100%_0,50%_100%) polygon(0_0) polygon(evenodd,0_0,10px_1e9px,-5px_3px,0_0) "
          "path('M0_0_L10_10_Z') path('M0_0') path('M0_0_C1_1_1e30_2_3_3A0_5_0_0_1_9_9Z') "
          "xywh(0_0_10px_0) rect(auto_10px_0_auto) shape(from_0_0,line_to_10px_10px,close) "
          "shape(from_50%_0,curve_by_10px_10px_with_1px_1px,arc_to_0_0_of_5px,hline_to_9%,close) "
          "ray(45deg) ray(-1e5deg_farthest-corner_contain) margin-box padding-box "
          "linear-gradient(red,transparent) radial-gradient(circle,red_10%,transparent)").split()
DISPLAYS = ("block inline inline-block flex inline-flex grid inline-grid grid-lanes inline-grid-lanes "
            "table inline-table table-row table-cell table-row-group table-header-group table-column "
            "table-caption flow-root list-item contents none math ruby").split()
AREAS = "none top left center bottom_right span-all start_end block-start_span-inline-end self-start".split()
PROPS = {
    "width height min-width min-height max-width max-height inline-size block-size flex-basis": LENGTHS,
    "margin margin-top margin-left margin-inline-end padding padding-bottom padding-inline": LENGTHS,
    "top left right bottom inset inset-inline-start inset-block": LENGTHS + [
        "anchor(bottom)", "anchor(--a_left)", "anchor(--b_50%,9px)", "calc(anchor(--a_top)+5px)", "anchor(inside)"],
    "gap column-gap row-gap text-indent letter-spacing word-spacing shape-margin column-width column-height "
    "contain-intrinsic-width contain-intrinsic-height offset-distance": LENGTHS + ["auto_50px"],
    "grid-template-columns grid-template-rows grid-auto-rows grid-auto-columns": TRACKS,
    "grid-row grid-column grid-row-start grid-column-end": LINES,
    "display": DISPLAYS,
    "position": "static relative absolute fixed sticky".split(),
    "float": "left right none inline-start inline-end".split(),
    "clear": "left both none inline-start".split(),
    "writing-mode": "horizontal-tb vertical-rl vertical-lr sideways-rl sideways-lr".split(),
    "direction": "ltr rtl".split(),
    "unicode-bidi": "embed isolate bidi-override plaintext".split(),
    "contain": "none layout paint size inline-size style strict content size_layout".split(),
    "container-type": "normal size inline-size".split(),
    "container-name": "none q r q_r".split(),
    "content-visibility": "visible hidden auto".split(),
    "column-count": "auto 1 2 3 7 1000 0".split(),
    "column-span": "none all".split(),
    "column-fill": "auto balance".split(),
    "column-wrap": "auto wrap nowrap".split(),
    "column-rule": "1px_solid_red 1e6px_double none 3px_groove".split(),
    "break-before break-after": "auto column avoid avoid-column page always".split(),
    "break-inside": "auto avoid avoid-column".split(),
    "orphans widows": "1 2 5 1000000".split(),
    "box-decoration-break": "slice clone".split(),
    "overflow overflow-x overflow-y": "visible hidden clip scroll auto".split(),
    "aspect-ratio": "auto 1 0/1 1/0 auto_2/3 1e9/1 0.0001".split(),
    "grid-auto-flow": "row column dense column_dense".split(),
    "grid-template-areas": ["none", "'a a' 'b c'", "'. a'", "'a'"],
    "align-items justify-items align-self justify-self align-content justify-content": (
        "normal stretch start end center baseline last_baseline safe_center unsafe_end self-end left "
        "space-between space-around space-evenly anchor-center").split(),
    "flex-direction": "row column row-reverse column-reverse".split(),
    "flex-wrap": "nowrap wrap wrap-reverse balance".split(),
    "flex": "none auto 1 0_0_0 1e30 0.5_1_10%".split(),
    "order": "0 -1 5 2147483647 -2147483648".split(),
    "shape-outside clip-path offset-path": SHAPES + ["none"],
    "offset-rotate": "auto reverse 45deg auto_1e9deg".split(),
    "offset-anchor offset-position": "auto normal center 10%_1e9px".split(),
    "shape-image-threshold": "0 0.5 1 -1".split(),
    "anchor-name": "none --a --b --a,--b".split(),
    "position-anchor": "auto --a --b --missing".split(),
    "anchor-scope": "none all --a".split(),
    "position-area": AREAS,
    "position-try-fallbacks": "none flip-block flip-inline,flip-start --t --t_flip-block,top left,--t".split(),
    "position-try-order": "normal most-width most-block-size".split(),
    "position-visibility": "always anchors-visible no-overflow".split(),
    "white-space": "normal nowrap pre pre-wrap break-spaces pre-line".split(),
    "word-break": "normal break-all keep-all break-word".split(),
    "overflow-wrap": "normal anywhere break-word".split(),
    "line-break": "auto anywhere strict loose".split(),
    "hyphens": "none manual auto".split(),
    "hyphenate-character": "auto 'xy' '' '\\5d0'".split(),
    "text-decoration-line": "none underline overline underline_overline line-through".split(),
    "text-decoration-style": "solid double dotted dashed wavy".split(),
    "text-decoration-skip-ink": "auto none all".split(),
    "text-decoration-thickness": "auto from-font 0 0.01px 1px 30% 1e5px".split(),
    "text-underline-offset": "auto 0 2px -3px 50% 1e5px -1e5px".split(),
    "wrap-inside": "auto avoid".split(),
    "text-align": "start end center justify left match-parent".split(),
    "text-transform": "uppercase lowercase capitalize full-width math-auto none".split(),
    "line-height": "0 1 normal 1e6 1e30px 50%".split(),
    "font-size": "0 1px 16px 200px 1e6px math 50%".split(),
    "vertical-align": "baseline top bottom middle 1e7px -50% text-top".split(),
    "list-style-type": "disc decimal none hebrew ethiopic-numeric '\\1F44D' symbols(cyclic_'*'_'+') lao k".split(),
    "list-style-position": "inside outside".split(),
    "counter-reset counter-set counter-increment": (
        "none c c_5 c_2147483647 c_-2147483648 reversed(c) reversed(list-item) list-item_3 c_d_9").split(),
    "content": ["none", "normal", "'x'", "counter(c)", "counters(c,'.',k)", "counter(list-item,hebrew)",
                "open-quote", "attr(id)", "url(data:,)", "'\\5d0\\5d1 a\\0301'"],
    "transform": "none scale(0) rotate(45deg) translate(1e38px) matrix(1,0,0,0,0,0) perspective(0)_rotateY(90deg)".split(),
    "opacity": "0 1 0.5".split(),
    "filter backdrop-filter": "none blur(5px) blur(1e6px) drop-shadow(1px_1px_red)".split(),
    "border": "0 1px_solid 1e7px_solid_red 3px_dashed medium_double".split(),
    "border-radius": "0 50% 1e9px 10px/0".split(),
    "background": ["none", "red", "linear-gradient(red,blue) 0 0/0 0", "linear-gradient(red,blue) 0 0/0.01px 1px",
                   "url(data:image/svg+xml,<svg/>) round", "repeating-linear-gradient(red 0,blue 0)"],
    "box-shadow": "none 1px_1px_1e5px_red inset_0_0_9px 0_0_0_1e8px_blue".split(),
    "math-depth": "auto-add 0 add(1) add(-2147483648) 2147483647".split(),
    "math-style": "normal compact".split(),
    "will-change": "transform contents contain position".split(),
    "zoom": "0 1 5 0.001".split(),
    "all": "initial unset revert revert-layer".split(),
    "box-sizing": "content-box border-box".split(),
    "visibility": "visible hidden collapse".split(),
    "-webkit-line-clamp": "none 1 3".split(),
}
LAYOUT_PROPS = {name: [v.replace("_", " ") for v in values]
                for names, values in PROPS.items() for name in names.split()}
SELECTORS = ("* #e%d .c%d div span :has(>.c%d) :has(+#e%d) .c%d:has(~.c1) :not(:has(.c%d)) :nth-child(2n+1_of_.c%d) "
             ":nth-last-child(-n+2_of_:is(.c%d,span)) .c%d::before .c%d::after #e%d::marker .c%d::first-letter "
             ".c%d::first-line li:nth-of-type(%d) :host ::slotted(.c%d) .c%d>* .c%d+.c2 :empty :is(:has(.c%d),p) "
             "body html :root:has(.c%d)").split()
TEXT = ["", " ", "x", "hello world foo", "\u05d0\u05d1\u05d2 abc \u0627\u0644", "a\u0301\u0327", "\u00ad\u00ad", "\U0001f468\u200d\U0001f469\u200d\U0001f467",
        "\u6f22\u5b57\u4eee\u540d\u3002", "ij\u00cd\u004a\u0301 IJ", "\u03ac\u0390 \u03a3\u03c2", "\t\n  \n x", "W" * 80, "\u202e\u2066ab\u2069", "\ufdfd\u200b\ufeff", "q " * 60]
TAGS = ("div div div div span span p b ul ol li table tr td select input textarea button details summary fieldset "
        "legend img canvas br hr iframe slot svg math ruby rt label dialog option video a template object").split()
SVG_TAGS = "svg g rect circle ellipse path text tspan textPath image use defs style a foreignObject symbol script clipPath mask".split()
MATH_TAGS = ("math mrow mi mo mn mtext mspace mfrac msqrt mroot msub msup msubsup munder mover munderover "
             "mmultiscripts mprescripts none mtable mtr mtd mpadded mphantom mstyle merror semantics annotation-xml").split()
SVG_ATTRS = {"viewBox": ["0 0 10 10", "0 0 0 0", "-1 -1 1e38 1e-38", "0 0 -5 5", "x"], "d": ["M0 0L9 9", "M0,0A0,0 0 0 0 1e38 1", "", "M", "M1 1z"],
             "preserveAspectRatio": ["none", "xMidYMid slice", "bad"], "transform": ["scale(0)", "rotate(9 1e30 1)", "matrix(0 0 0 0 0 0)"],
             **dict.fromkeys(["width", "height", "x", "y", "r", "rx", "cx", "font-size", "stroke-width"], ["0", "10", "-5", "50%", "1e38", "1e-38", "auto", "NaN", "3em"]),
             **dict.fromkeys(["href"], ["#e1", "#e3", "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>", "", "#"]),
             "clip-path": ["url(#e2)", "url(#e5)"], "mask": ["url(#e2)", "url(#e4)"], "tabindex": ["0", "-1"]}
MATH_ATTRS = {**dict.fromkeys(["width", "height", "depth", "lspace", "rspace", "voffset", "minsize", "maxsize", "linethickness", "mathsize"],
                              ["0", "1em", "-3em", "50%", "1e30px", "1e-30em", "infinity", "2147483647px"]),
              **dict.fromkeys(["stretchy", "symmetric", "largeop", "movablelimits", "displaystyle", "accent", "accentunder"], ["true", "false"]),
              **dict.fromkeys(["columnspan", "rowspan"], ["0", "1", "2", "1000", "65535", "-1"]),
              "scriptlevel": ["0", "+1", "-1", "2147483647", "+2147483647"], "form": ["prefix", "infix", "postfix"],
              "mathvariant": ["normal"], "href": ["#"], "dir": ["rtl"], "intent": ["x"]}
MATH_TEXT = ["(", ")", "{", "\u2211", "\u222b", "\u2192", "\u203e", "\u23de", "|", "\u2062", "x", "12", "", "\u221a", "\U0001d49c"]
HTML_ATTRS = {"class": ["c1", "c2", "c1 c3", ""], "dir": ["rtl", "auto"], "lang": ["nl", "el", "ja", "tr"], "start": ["-2147483648", "2147483647", "5", "x"],
              "value": ["-2147483648", "2147483647", "3", "\u00e9"], "reversed": [""], "open": [""], "colspan": ["0", "2", "1000"], "rowspan": ["0", "3", "65534"],
              "span": ["0", "1000"], "width": ["0", "100", "4294967295", "50%"], "height": ["0", "4294967295"], "contenteditable": ["true", "false", "plaintext-only"],
              "type": ["checkbox", "range", "date", "color", "file", "number", "text"], "size": ["0", "5", "4294967295"], "multiple": [""], "hidden": ["", "until-found"],
              "src": ["data:,", "about:blank", "data:image/gif;base64,R0lGODlhAQABAAAAACw="], "srcset": ["a 1w, b 2x", ",", "x 0w"], "sizes": ["auto", "calc(1px/0)", "(min-width:1px) 0"],
              "popover": ["", "hint"], "slot": ["s"], "pattern": ["(a+)+$", "["], "maxlength": ["0", "-1"], "anchor": ["e1"], "tabindex": ["0"], "is": ["x-a"]}
COMMANDS = ("bold italic insertText insertParagraph insertLineBreak delete forwardDelete indent outdent formatBlock insertOrderedList "
            "insertUnorderedList removeFormat createLink unlink insertHTML justifyCenter fontSize foreColor selectAll undo redo superscript").split()
TYPED = ["CSS.px(1)", "CSS.percent(50)", "CSS.em(1e38)", "CSS.number(0)", "CSS.deg(-0)", "CSS.px(Infinity)", "CSS.number(NaN)", "new CSSKeywordValue('auto')",
         "CSSNumericValue.parse('calc(1px + 2em * 3)')", "CSSNumericValue.parse('min(1px, 5%)')", "CSSStyleValue.parse('width','calc(1px + 5%)')",
         "CSSStyleValue.parse('transform','rotate(1deg) scale(0)')", "CSSStyleValue.parseAll('margin','1px 2%')", "new CSSMathSum(CSS.px(1),CSS.percent(5))",
         "new CSSMathInvert(CSS.number(0))", "new CSSMathProduct(CSS.px(1),CSS.px(2))", "new CSSMathMax(CSS.px(1))", "new CSSMathClamp(CSS.px(9),CSS.px(1),CSS.px(0))",
         "new CSSTranslate(CSS.px(1),CSS.percent(5),CSS.px(1))", "new CSSRotate(0,0,0,CSS.deg(1))", "new CSSSkew(CSS.deg(90),CSS.deg(0))", "new CSSPerspective('none')",
         "new CSSTransformValue([new CSSScale(0,1),new CSSMatrixComponent(new DOMMatrix([1,NaN,0,Infinity,0,1]))])", "new CSSUnparsedValue(['a',new CSSVariableReferenceValue('--x')])",
         "new CSSUnparsedValue([])", "new CSSPerspective(CSS.px(-1))"]


class Gen:
    """Every random choice happens here, so a page replays without its seed."""

    def __init__(self, seed, kind):
        self.r = random.Random(f"{kind}/{seed}")
        self.kind = kind
        self.count = 0
        self.names = [n for n in LAYOUT_PROPS]
        # Swarm testing: concentrate each page on a few properties.
        self.focus = self.r.sample(self.names, 14)

    def pick(self, values):
        return self.r.choice(list(values))

    def decl(self):
        name = self.pick(self.focus if self.r.random() < .75 else self.names)
        return name, self.pick(LAYOUT_PROPS[name])

    def css(self, n):
        return ";".join(":".join(self.decl()) for _ in range(self.r.randint(0, n)))

    def attrs(self, table, n):
        out = {}
        for _ in range(self.r.randint(0, n)):
            key = self.pick(table)
            out[key] = self.pick(table[key])
        return out

    def node(self, depth, space=None, parent="html"):
        """Emit one element per line; the reducer removes lines."""
        r = self.r
        self.count += 1
        ident = self.count
        space = space or {"svg": "svg", "mathml": "math"}.get(self.kind, "html")
        if space == "html" and self.kind in ("mixed", "dom") and r.random() < .15:
            space = self.pick(["svg", "math"])
        tags = {"html": TAGS, "svg": SVG_TAGS, "math": MATH_TAGS}[space]
        if space == "html" and self.kind in ("layout", "idb", "typed"):
            tags = [t for t in TAGS if t not in ("template", "object", "video", "iframe")]
        tag = self.pick(tags)
        if space != "html" and parent == "html":
            tag = space  # The parser only enters the namespace under this root.
        attrs = self.attrs({"html": HTML_ATTRS, "svg": SVG_ATTRS, "math": MATH_ATTRS}[space], 2 if space == "html" else 4)
        attrs.setdefault("class", f"c{r.randint(1, 5)}")
        style = self.css(5)
        esc = lambda v: v.replace("&", "&amp;").replace('"', "&quot;")
        head = "".join(f' {k}="{esc(v)}"' for k, v in attrs.items())
        yield f'<{tag} id=e{ident}{head} style="{esc(style)}">'
        if space == "math" and tag in ("mo", "mi", "mn", "mtext"):
            yield self.pick(MATH_TEXT)
        elif tag not in ("img", "br", "hr", "input", "script", "style"):
            if r.random() < .5:
                yield self.pick(TEXT)
            if depth:
                for _ in range(r.randint(0, 4)):
                    if self.count > 60:
                        break
                    child = space if space != "html" and tag not in ("foreignObject", "mtext", "annotation-xml") else "html"
                    yield from self.node(depth - 1, child, space)
                    if r.random() < .2:
                        yield self.pick(TEXT)
        if tag not in ("img", "br", "hr", "input"):
            yield f"</{tag}>"

    def el(self):
        return f"$({self.r.randint(1, max(1, self.count))})"

    def rule(self):
        r = self.r
        selector = self.pick(SELECTORS).replace("_", " ")
        selector = re.sub("%d", lambda _: str(r.randint(1, 5)), selector)
        body = f"{selector}{{{self.css(5)}}}"
        roll = r.random()
        if roll < .12:
            query = self.pick(["(width>50px)", "q (inline-size<1e9px)", "style(--x:1)", "(aspect-ratio>0/0)", "(height>=10cqh)", "not (width:0)", "scroll-state(stuck:top)"])
            return f"@container {query}{{{body}}}"
        if roll < .16:
            return f"@position-try --t{{{self.css(4)}}}"
        if roll < .20:
            system = self.pick(["cyclic", "fixed 2147483647", "additive", "extends k", "extends decimal", "numeric", "alphabetic"])
            return (f"@counter-style k{{system:{system};symbols:a b '\\1F44D';additive-symbols:5 v,1 i;pad:{self.pick(['3 x', '100000 z', '0 q'])};"
                    f"range:{self.pick(['auto', '-5 infinite', '3 9'])};fallback:{self.pick(['k', 'decimal', 'lao'])}}}")
        if roll < .24:
            return f"@property --x{{syntax:'{self.pick(['<length>', '*', '<number>+', '<transform-list>', '<integer>'])}';inherits:{self.pick(['true', 'false'])};initial-value:{self.pick(['0px', '1', 'none'])}}}"
        if roll < .27:
            return f"@keyframes m{{from{{{self.css(3)}}}to{{{self.css(3)}}}}} .c{r.randint(1, 5)}{{animation:m .05s infinite alternate}}"
        if roll < .29:
            return f"@{self.pick(['media (width>1px)', 'supports (display:grid)', 'layer l', 'scope (.c1) to (.c2)', '-moz-document url()', 'starting-style'])}{{{body}}}"
        return body

    def step(self):
        r = self.r
        js = json.dumps
        name, value = self.decl()
        el, other = self.el(), self.el()
        common = [
            lambda: f"{el}.style.setProperty({js(name)},{js(value)})",
            lambda: f"{el}.style.cssText={js(self.css(5))}",
            lambda: f"{el}.remove()",
            lambda: f"{el}.appendChild({other})",
            lambda: f"{el}.before({other})",
            lambda: f"{el}.replaceWith(...{other}.childNodes)",
            lambda: f"{el}.className='c{r.randint(1, 5)}'",
            lambda: f"{el}.textContent={js(self.pick(TEXT))}",
            lambda: f"{el}.append({js(self.pick(TEXT))},{other}.cloneNode(true))",
            lambda: f"{el}.normalize()",
            lambda: f"document.body.style.width='{self.pick(['0', '1px', '300px', '1e6px'])}'",
            lambda: f"document.styleSheets[0].insertRule({js(self.rule())},0)",
            lambda: "document.styleSheets[0].deleteRule(0)",
            lambda: "L()",
            lambda: f"{el}.scrollTo({self.pick(['0,50', '1e9,1e9', '-5,NaN'])})",
            lambda: f"{el}.scrollIntoView({{block:'center'}})",
            lambda: f"{el}.focus()",
            lambda: f"getComputedStyle({el},{self.pick(['null', chr(39) + '::before' + chr(39)])}).getPropertyValue({js(name)})",
            lambda: f"{el}.getClientRects();{el}.scrollWidth;{el}.offsetParent;{el}.innerText",
            lambda: f"{{let q=document.createRange();q.setStart({el},0);q.setEnd({other},{other}.childNodes.length);q.getClientRects();V.push(q)}}",
        ]
        attr_table = {"svg": SVG_ATTRS, "mathml": MATH_ATTRS}.get(self.kind, HTML_ATTRS)
        key = self.pick(attr_table)
        common += [lambda: f"{el}.setAttribute({js(key)},{js(self.pick(attr_table[key]))})"] * 3
        common.append(lambda: f"{el}.removeAttribute({js(key)})")
        value_a, value_b = self.pick(TYPED), self.pick(TYPED)
        v = f"V[{r.randint(0, 9)}]"
        extra = {
            "typed": [
                lambda: f"V.unshift({value_a})", lambda: f"V.unshift({value_a}.{self.pick(['add', 'mul', 'sub', 'div', 'min', 'max', 'equals'])}({value_b}))",
                lambda: f"{el}.attributeStyleMap.set({js(name)},{value_a})", lambda: f"{el}.attributeStyleMap.append({js(name)},{value_a},{value_b})",
                lambda: f"V.unshift({el}.computedStyleMap().get({js(name)}))", lambda: f"V.unshift(...{el}.computedStyleMap().getAll({js(name)}))",
                lambda: f"String({v});{v}.type()", lambda: f"{v}.to('{self.pick(['px', 'percent', 'em', 'deg', 'number', 'zz'])}')", lambda: f"{v}.toSum('px','percent')",
                lambda: f"{v}.toMatrix()", lambda: f"{v}.value={self.pick(['NaN', '1e308', '-0'])}", lambda: f"{v}[{r.randint(0, 3)}]={value_a}", lambda: f"{v}.x={value_a}",
                lambda: f"for(const [k,s] of {el}.computedStyleMap())s.toString()", lambda: f"{el}.attributeStyleMap.clear()",
                lambda: f"CSSStyleValue.parseAll({js(name)},{js(value)}).map(String)", lambda: f"{el}.attributeStyleMap.set({js(name)},{v})",
                lambda: f"{v}.length=0;{v}.is2D=false;{v}.angle=CSS.px(1)", lambda: f"{el}.attributeStyleMap.set('--x',{value_a})",
            ],
            "edit": [
                lambda: f"document.execCommand('{self.pick(COMMANDS)}',false,{js(self.pick(TEXT + ['<b>x<p>y', 'h1', '7', '<table><td>z', '<li>', 'red', '#']))})",
                lambda: f"document.execCommand('{self.pick(COMMANDS)}')",
                lambda: f"getSelection().modify('{self.pick(['move', 'extend'])}','{self.pick(['forward', 'backward', 'left', 'right'])}','{self.pick(['character', 'word', 'line', 'lineboundary', 'paragraph', 'documentboundary', 'sentence'])}')",
                lambda: f"getSelection().setBaseAndExtent({el},0,{other},{other}.childNodes.length)", lambda: f"getSelection().collapse({el}.firstChild,{r.randint(0, 4)})",
                lambda: f"document.body.contentEditable='{self.pick(['true', 'inherit'])}'", lambda: "document.designMode='on'",
                lambda: "getSelection().deleteFromDocument()", lambda: f"getSelection().getRangeAt(0).surroundContents(document.createElement('b'))",
                lambda: f"{el}.value={js(self.pick(TEXT))};{el}.setSelectionRange({r.randint(0, 5)},{r.randint(0, 90)});{el}.setRangeText('\u00e9',1,3)",
            ],
            "dom": [
                lambda: f"{el}.attachShadow({{mode:'open',{self.pick(['customElementRegistry:new CustomElementRegistry(),', 'customElementRegistry:null,', '', ''])}serializable:true}}).innerHTML={js('<slot name=s></slot><style>:host{' + self.css(3) + '}</style><x-a></x-a><slot>')}",
                lambda: f"V.unshift(new CustomElementRegistry());V[0].define('x-a',class extends HTMLElement{{constructor(){{super();{self.pick(['', 'this.attachInternals()', 'document.body.append(this)', 'throw 1'])}}}connectedCallback(){{{self.pick(['this.remove()', el + '.remove()', 'this.innerHTML=1', el + '.append(this)'])}}}}})",
                lambda: f"customElements.define('x-a',class extends HTMLElement{{connectedCallback(){{{self.pick(['this.remove()', el + '.remove()'])}}}disconnectedCallback(){{{other}.append(this)}}}})",
                lambda: f"{v}.initialize({el});{v}.upgrade({other})", lambda: f"document.importNode({el},{{customElementRegistry:{v}}})",
                lambda: f"{el}.setHTML({js(self.pick(['<x-a><script>1</script>', '<svg><style><b>', '<template shadowrootmode=open><p>', '<math><mtext><table>']))},{{sanitizer:{self.pick(['{}', '{elements:[' + chr(39) + 'b' + chr(39) + ']}', '{removeElements:[' + chr(39) + 'p' + chr(39) + ']}', 'new Sanitizer()'])}}})",
                lambda: f"{el}.setHTMLUnsafe('<template shadowrootmode=open shadowrootcustomelementregistry><slot></slot></template><x-a>',{{runScripts:true}})", lambda: f"{el}.getHTML({{serializableShadowRoots:true}})",
                lambda: f"{el}.innerHTML={js(self.pick(['<x-a><x-a>', '<table><b><tr>x<p>', '<svg><foreignObject><math><mi><p>', '<select><option><b>', '<frameset>']))}",
                lambda: f"{el}.shadowRoot.innerHTML='<x-a></x-a>'", lambda: f"V[0].surroundContents({el})", lambda: f"V[0].insertNode({el})", lambda: "V[0].extractContents()",
                lambda: f"{{let d=new DOMParser().parseFromString('<a xmlns=\"http://www.w3.org/1999/xhtml\"><script/><b>','{self.pick(['text/html', 'text/xml', 'image/svg+xml'])}');{el}.append(d.documentElement)}}",
                lambda: f"document.implementation.createHTMLDocument('').adoptNode({el})", lambda: f"{el}.contentDocument.body.append({other})", lambda: f"{el}.contentWindow.stop();{el}.src='about:blank'",
                lambda: f"new MutationObserver(()=>{{{other}.remove()}}).observe({el},{{childList:true,subtree:true,attributes:true}})", lambda: f"new ResizeObserver(()=>{{if(!V.still){other}.style.width=Math.random()+'px'}}).observe({el})",
                lambda: f"new IntersectionObserver(()=>{{if(!V.still){el}.remove()}}).observe({other})", lambda: f"{el}.showPopover();{el}.showModal()", lambda: f"{el}.length={self.pick(['0', '3', '100001', '4294967295'])}",
                lambda: f"{{let c=new MessageChannel;c.port1.postMessage({{get a(){{c.port2.close();return 1}}}},[c.port2]);}}", lambda: f"{el}.checkValidity()",
                lambda: f"{{let w=document.createTreeWalker({el});{other}.remove();w.nextNode();w.previousNode()}}", lambda: f"document.open();document.write('<p id=e1>x<script>document.body.remove()</scr'+'ipt>')",
            ],
            "canvas": [lambda: self.canvas_op()] * 14 + [lambda: f"{{let c=document.createElement('canvas');c.width={self.dim()};c.height={self.dim()};{el}.append(c);V.unshift(c.getContext('2d'))}}",
                       lambda: f"V.unshift(new OffscreenCanvas({self.dim()},{self.dim()}).getContext('2d'))"],
            "idb": [lambda: self.idb_op()] * 16,
        }.get(self.kind, [])
        if self.kind == "mixed":
            self.kind = self.pick(["typed", "edit", "dom", "canvas", "layout", "svg", "mathml"])
            out = self.step()
            self.kind = "mixed"
            return out
        return self.pick(extra if extra and r.random() < .7 else common)()

    def dim(self):
        return self.pick(["0", "1", "50", "300", "1", "20", "32768", "65536"])

    def num(self):
        return self.pick(["0", "1", "10", "50.5", "-7", "1e9", "-1e9", "1e38", "1e308", "NaN", "Infinity", "1e-40", "300"])

    def canvas_op(self):
        n = self.num
        c = f"V[{self.r.randint(0, 2)}]"
        d = f"V[{self.r.randint(0, 2)}]"
        return self.pick([
            lambda: f"{c}.fillRect({n()},{n()},{n()},{n()})", lambda: f"{c}.strokeRect({n()},{n()},{n()},{n()})", lambda: f"{c}.clearRect({n()},{n()},{n()},{n()})",
            lambda: f"{c}.shadowBlur={n()};{c}.shadowColor='red';{c}.shadowOffsetX={n()}",
            lambda: f"{c}.fillStyle={c}.createPattern({d}.canvas,'{self.pick(['repeat', 'no-repeat', 'repeat-x', 'repeat-y'])}')",
            lambda: f"{{let p={c}.createPattern({d}.canvas,'repeat-x');p.setTransform(new DOMMatrix([{n()},{n()},{n()},{n()},{n()},{n()}]));{c}.strokeStyle=p}}",
            lambda: f"{c}.fillStyle={c}.create{self.pick(['LinearGradient', 'RadialGradient'])}({n()},{n()},{n()},{n()},{n()},{n()})",
            lambda: f"{c}.fillStyle={c}.createConicGradient({n()},{n()},{n()})",
            lambda: f"{c}.setTransform({n()},{n()},{n()},{n()},{n()},{n()})", lambda: f"{c}.scale({n()},{n()})", lambda: f"{c}.rotate({n()})",
            lambda: f"{c}.beginPath();{c}.moveTo({n()},{n()});{c}.lineTo({n()},{n()});{c}.arcTo({n()},{n()},{n()},{n()},{self.pick(['0', '5', '1e38'])});{c}.{self.pick(['fill', 'stroke', 'clip'])}()",
            lambda: f"{c}.ellipse({n()},{n()},{self.pick(['0', '9', '1e38'])},5,{n()},{n()},{n()})", lambda: f"{c}.roundRect({n()},{n()},{n()},{n()},[{self.pick(['0', '5', '1e38'])},1])",
            lambda: f"{c}.drawImage({d}.canvas,{n()},{n()},{n()},{n()})", lambda: f"{c}.drawImage({d}.canvas,{n()},{n()},{n()},{n()},{n()},{n()},{n()},{n()})",
            lambda: f"{c}.getImageData({n()},{n()},{self.dim()},{self.pick(['1', '-3', '50'])})", lambda: f"{c}.putImageData(new ImageData(5,5),{n()},{n()},{n()},{n()},{n()},{n()})",
            lambda: f"{c}.lineWidth={n()};{c}.setLineDash([{n()},{n()}]);{c}.lineDashOffset={n()};{c}.miterLimit={n()}",
            lambda: f"{c}.font='{self.pick(['0px a', '1e6px serif', '20px serif', '10vw x'])}';{c}.fillText({json.dumps(self.pick(TEXT))},{n()},{n()},{n()})", lambda: f"{c}.measureText({json.dumps(self.pick(TEXT))})",
            lambda: f"{c}.globalCompositeOperation='{self.pick(['copy', 'xor', 'source-in', 'lighter', 'destination-atop', 'color'])}';{c}.globalAlpha={n()}",
            lambda: f"{c}.canvas.width={self.dim()}", lambda: f"{c}.save();{c}.restore();{c}.restore();{c}.reset()", lambda: f"{c}.canvas.toDataURL('image/{self.pick(['png', 'jpeg', 'webp'])}',{n()})",
            lambda: f"createImageBitmap({c}.canvas,{self.pick(['0', '-5', '2147483647'])},0,{self.pick(['1', '-9', '2147483647'])},5).then(b=>{{{d}.drawImage(b,0,0);b.close()}})",
            lambda: f"{c}.filter='blur(5px)';{c}.isPointInPath({n()},{n()})", lambda: f"{c}.canvas.transferToImageBitmap()",
        ])()

    def key(self):
        return self.pick(["1", "-0", "'a'", "''", "[]", "[1,[2,'x']]", "new Date(0)", "new Date(NaN)", "Infinity", "-Infinity", "NaN", "new Uint8Array([1,255])", "9007199254740992", "null", "{}",
                          "IDBKeyRange.bound(0,5)", "IDBKeyRange.lowerBound('a',true)", "'\\ud800'", "[" * 50 + "]" * 50])

    def idb_op(self):
        n = self.r.randint(0, 1)
        store = f"D[{n}].transaction('{self.pick(['s', 't'])}','{self.pick(['readwrite', 'readonly', 'readwrite'])}').objectStore('{self.pick(['s', 't'])}')"
        val = self.pick(["{a:1,k:3}", "{a:[1,2,1],k:'z'}", "{a:{b:1}}", "1", "{k:NaN}", "{get a(){D[0].close();return 1}}", "[,1]", "{a:new Date(NaN)}", "{a:new Blob(['x'])}", "{k:9007199254740992}"])
        dirs = self.pick(["next", "prev", "nextunique", "prevunique"])
        then = self.pick(["c.continue()", "c.update({a:2})", "c.delete()", "c.advance(1)", "c.advance(4294967295)", f"c.continue({self.key()})", f"c.continuePrimaryKey({self.key()},{self.key()})", "c.source.clear();c.continue()", "c.source.transaction.abort()"])
        return self.pick([
            lambda: f"{store}.put({val},{self.key()})", lambda: f"{store}.put({val})", lambda: f"{store}.add({val})", lambda: f"{store}.delete({self.key()})", lambda: f"{store}.clear()",
            lambda: f"{store}.{self.pick(['get', 'getKey', 'count', 'getAll', 'getAllKeys'])}({self.key()},{self.pick(['0', '1', '4294967295'])})",
            lambda: f"{store}.index('i').{self.pick(['get', 'getAll', 'count', 'getAllKeys'])}({self.key()})", lambda: f"{store}.getAllRecords({{query:{self.key()},count:2,direction:'{dirs}'}})",
            lambda: f"{store}{self.pick(['', '.index(' + chr(39) + 'i' + chr(39) + ')'])}.openCursor({self.pick(['null', self.key()])},'{dirs}').onsuccess=e=>{{let c=e.target.result;if(c&&!(c.z=(c.z||0)+1>9))T(()=>{{{then}}})}}",
            lambda: f"{{let t=D[{n}].transaction(['s','t'],'readwrite');t.objectStore('s').put({val},1);t.{self.pick(['abort', 'commit'])}()}}",
            lambda: f"D[{n}].close()", lambda: "indexedDB.deleteDatabase('d')", lambda: "indexedDB.databases()", lambda: f"indexedDB.cmp({self.key()},{self.key()})",
            lambda: f"{{let q=indexedDB.open('d',{self.r.randint(2, 6)});q.onupgradeneeded=()=>T(()=>{{let s=q.transaction.objectStore('s');{self.pick(['s.createIndex(' + chr(39) + 'j' + str(self.r.randint(0, 3)) + chr(39) + ',' + chr(39) + 'k' + chr(39) + ',{unique:true})', 's.deleteIndex(' + chr(39) + 'i' + chr(39) + ')', 's.name=' + chr(39) + 't2' + chr(39), 'q.result.deleteObjectStore(' + chr(39) + 's' + chr(39) + ')', 'q.transaction.abort()', 'q.result.close()'])}}});q.onsuccess=()=>D.unshift(q.result)}}",
            lambda: f"new Worker(URL.createObjectURL(new Blob([\"let q=indexedDB.open('d');q.onsuccess=()=>{{q.result.transaction('s','readwrite').objectStore('s').put({{a:1}},1);{self.pick(['close()', 'q.result.close()', ''])}}}\"])))",
        ])()

    def lines(self):
        css = [self.rule() for _ in range(self.r.randint(2, 12))]
        body = []
        for _ in range(self.r.randint(2, 5)):
            body += self.node(4)
        steps = []
        if self.kind in ("canvas", "mixed"):
            steps += [f"{{let c=document.createElement('canvas');c.width={self.dim()};document.body.append(c);V.unshift(c.getContext('2d'))}}" for _ in range(3)]
        for _ in range(self.r.randint(10, 45)):
            step = self.step()
            # Servo leaves the document empty after a second open, so later steps would do nothing.
            if "document.open()" in step and any("document.open()" in s for s in steps):
                continue
            steps.append(step)
            if self.r.random() < .12:
                steps.append("@frame")
        return {"css": css, "body": body, "steps": steps}


# After the last step, lay the page out again from nothing. A box that moves was
# left stale by incremental layout. Scrolling and remembered sizes are excluded
# because they legitimately survive in one case and not the other.
RELAYOUT_MARKER = "/* FUZZ-RELAYOUT */"
RELAYOUT = RELAYOUT_MARKER + """
{
  const all=[...document.querySelectorAll('*')].filter(e=>!e.closest('head'));
  const snap=()=>all.map(e=>{const b=e.getBoundingClientRect();return [b.x,b.y,b.width,b.height]});
  const reset=()=>all.forEach(e=>{if(e.scrollTop)e.scrollTop=0;if(e.scrollLeft)e.scrollLeft=0});
  // A frame decides which content-visibility: auto contents are skipped. One without boxes
  // forgets that, and the layout from scratch would then skip other contents.
  const auto=all.some(e=>getComputedStyle(e).contentVisibility=='auto');
  // Hiding the root can call a page's ResizeObserver for the first time. It would then change the page.
  V.still=true;
  scrollTo(0,0);reset();await F();reset();
  // Showing or skipping contents moves others, which can take some more frames to settle.
  if(auto)for(let n=0;n<5;n++){await F();reset()}
  // An image can also finish or fail between the two layouts. They then show different contents.
  // Wait for those still on their way. A lazy one may never start.
  for(const end=performance.now()+1000;performance.now()<end&&all.some(e=>e instanceof HTMLImageElement&&e.loading!='lazy'&&!e.complete);)await F();
  reset();
  let late=0,before,after;
  for(const k of ['load','error'])document.addEventListener(k,()=>late++,true);
  const root=document.documentElement;
  for(let n=0,seen;n<5&&late!==seen;n++){
    if(n)console.log('FUZZ-AGAIN');
    seen=late;L();before=snap();
    root.style.display='none';L();if(!auto)await F();root.style.display='';L();reset();scrollTo(0,0);L();
    after=snap();
  }
  const near=(a,b)=>Math.abs(a-b)<=1||!(Math.abs(a)<1e5)||!(Math.abs(b)<1e5);
  const i=before.findIndex((b,n)=>!b.every((v,k)=>near(v,after[n][k])));
  if(i>=0)console.log('FUZZ-DIFF '+all[i].localName+' '+(all[i].id||'-')+' '+before[i].map(Math.round)+' -> '+after[i].map(Math.round));
}
"""
KINDS = "layout svg mathml typed edit dom canvas idb mixed".split()


def render(page, relayout=False):
    setup = ""
    if any("D[" in s or "indexedDB" in s for s in page["steps"]):
        setup = ("const D=[];await new Promise(r=>{setTimeout(r,2000);T(()=>{let q=indexedDB.open('d',1);q.onerror=r;q.onupgradeneeded=()=>{let b=q.result;"
                 "for(const [n,o] of [['s',{}],['t',{keyPath:'k',autoIncrement:true}]])b.createObjectStore(n,o).createIndex('i','a',{multiEntry:true})};"
                 "q.onsuccess=()=>{D.push(q.result,q.result);r()}})});\n")
    steps = "\n".join("await F();" if s == "@frame" else f"T(()=>{{{s}}});" for s in page["steps"])
    steps = steps.replace("</script", "<\\/script")
    # Modules wait for parsing. Keeping this one in the head stops unclosed
    # elements from swallowing it when the reducer removes lines.
    return (PAGE + f"<script type=module>\nawait F();\n{setup}{steps}\nL();await F();await F();{RELAYOUT if relayout else str()}\nconsole.log('{DONE}')\n</script>\n"
            "<style>\n" + "\n".join(r for r in page["css"] if not relayout or "animation:" not in r) + "\n</style>\n<body>\n" + "\n".join(page["body"]) + "\n")


def signature(text):
    """Bucket on the first panic location, or the first in-tree frame for a signal or sanitizer report.

    A stale layout is named by the first element that moved.
    """
    found = servo_sanitizer.reports(text)
    if found:
        return servo_sanitizer.name(found[0])
    panic = re.search(r"^(.*?)(?: \(thread (.*?), at (.*?)\)|panicked at (.*?):\n(.*))", text, re.M)
    if panic:
        where = panic[3] or panic[4]
        message = panic[1] if panic[3] else panic[5]
        where = re.sub(r"^.*?/(?=(?:servo|stylo|taffy|csp|xml5ever|usvg|registry)/)", "", where)
        return f"{where} | {re.sub(r'0x[0-9a-f]+|[0-9]+(?:[.][0-9]+)?', 'N', message)[:140]}"
    if "stack overflow" in text or "overflowed its stack" in text:
        return "stack overflow"
    if "Caught signal" in text:
        frames = re.finditer(r"^\s*\d+:.*?((?:script|layout|style|taffy|paint|webrender|js|storage|canvas|servo)\w*::.*)$", text, re.M)
        # The crash handler prints the stack from its own frames.
        frame = next((f[1] for f in frames if not re.match(r"servoshell::(?:backtrace|crash_handler)\b", f[1])), "")
        return f"{re.search(r'Caught signal.*', text)[0]} {frame[:140]}"
    moved = re.search(rf"{DIFF} (\S+)", text)
    if moved:
        return f"{STALE} {moved[1]}"
    return None


def serve(html):
    """Serve one page from its own origin. Storage APIs reject file URLs."""
    body = html.encode("utf-8", "surrogatepass")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            found = self.path == "/"
            self.send_response(200 if found else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body) if found else 0))
            self.end_headers()
            if found:
                self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    server.daemon_threads = True
    server.block_on_close = False
    threading.Thread(target=server.serve_forever, args=(.05,), daemon=True).start()
    return server


class Tail:
    """Read what a growing log has gained since the last poll, and remember which markers it showed."""
    OVERLAP = 4096  # A marker can arrive in two writes.

    def __init__(self, path):
        self.file = path.open("rb")
        self.decoder = codecs.getincrementaldecoder("utf-8")("replace")
        self.kept = ""
        self.asan = self.report = self.failed = self.done = False

    def poll(self):
        new = self.decoder.decode(self.file.read())
        if new:
            text = self.kept + new
            self.kept = text[-self.OVERLAP:]
            self.asan = self.asan or "ERROR: AddressSanitizer" in text
            self.report = self.report or bool(servo_sanitizer.START.search(text))
            self.failed = self.failed or bool(signature(text))
            self.done = self.done or DONE in text
        return new

    def close(self):
        self.file.close()


stopping = threading.Event()


def stop(number, frame):
    """End the run on a signal. Each page then kills its browser and removes its directory."""
    stopping.set()
    raise SystemExit(128 + number)


def run(binary, html, timeout):
    """Return (outcome, signature, log) for one page in a new browser process."""
    if stopping.is_set():
        raise SystemExit("stopped")
    with tempfile.TemporaryDirectory() as temp:
        log = Path(temp) / "log"
        server = serve(html)
        # With content processes, only a panic in a page's script thread would end the browser.
        command = [str(binary), *process_flags(binary), "--headless", "--hard-fail", "--temporary-storage",
                   "--enable-experimental-web-platform-features", "--config-dir", f"{temp}/config",
                   "--window-size", "800x600", "--pref=network_http_proxy_uri=",
                   f"http://127.0.0.1:{server.server_port}/"]
        with log.open("wb") as out:
            process = subprocess.Popen(command, stdout=out, stderr=out, stdin=subprocess.DEVNULL, start_new_session=True,
                                       env={**os.environ, "RUST_BACKTRACE": "1", **servo_sanitizer.environment(os.environ)})
            tail = Tail(log)
            try:
                outcome, end = "HANG", time.monotonic() + timeout
                while time.monotonic() < end and not stopping.is_set():
                    time.sleep(.05)
                    code = process.poll()
                    tail.poll()
                    if code is not None:
                        outcome = f"EXIT {code}"
                        break
                    # AddressSanitizer ends the browser after its report, but other threads run on until then.
                    # ThreadSanitizer lets the page finish.
                    if tail.asan or tail.report and not tail.done:
                        continue
                    if tail.failed:
                        outcome = "PANIC"
                        time.sleep(.5)
                        break
                    if tail.done:
                        outcome = "OK"
                        time.sleep(.2)  # Catch a panic in the last paint or a worker.
                        tail.poll()
                        if tail.asan:
                            continue
                        break
            finally:
                tail.close()
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                process.wait()
                server.shutdown()
                server.server_close()
        with log.open("rb") as saved:
            text = saved.read(LOG_LIMIT).decode(errors="replace")
    if stopping.is_set():
        raise SystemExit("stopped")
    found = signature(text)
    if found:
        return "DIFF" if found.startswith(STALE) else "PANIC", found, text
    return outcome, None if outcome == "OK" else outcome, text


def parse(html):
    """Return the lines of a page that render() wrote, so a saved page reduces as it was saved."""
    script, rest = html[len(PAGE):].split("\n</script>\n<style>\n", 1)
    css, body = rest.split("\n</style>\n<body>\n", 1)
    script, check = script.rsplit("\nL();await F();await F();", 1)
    # Before the marker, only relayout pages logged FUZZ-DIFF here.
    relayout = check.startswith(RELAYOUT_MARKER) or f"console.log('{DIFF} '" in check
    script = script[len("<script type=module>\nawait F();\n"):]
    steps = []
    for line in filter(None, script.replace("<\\/script", "</script").split("\n")):
        if line.startswith("const D=[];"):
            continue  # render() adds the database setup again.
        steps.append("@frame" if line == "await F();" else line[len("T(()=>{"):-len("});")])
    return {"css": css.split("\n") if css else [], "body": body[:-1].split("\n"), "steps": steps}, relayout


def reduce(page, relayout, bad):
    """Delete ever smaller runs of lines while the failure keeps its signature."""
    page = {k: list(v) for k, v in page.items()}
    changed = True
    while changed:
        changed = False
        for part in ("steps", "body", "css"):
            size = max(1, len(page[part]) // 2)
            while size:
                at = 0
                while at < len(page[part]):
                    smaller = {**page, part: page[part][:at] + page[part][at + size:]}
                    if bad(render(smaller, relayout)):
                        page, changed = smaller, True
                    else:
                        at += size
                size //= 2
    # Then drop individual declarations and attributes.
    for part in ("body", "css"):
        for index, line in enumerate(page[part]):
            for piece in re.findall(r"[^;{}\"]+:[^;{}\"]+;?| [a-zA-Z-]+=\"[^\"]*\"", line):
                shorter = page[part][index].replace(piece, "", 1)
                smaller = {**page, part: page[part][:index] + [shorter] + page[part][index + 1:]}
                if bad(render(smaller, relayout)):
                    page = smaller
    return page


def read(path):
    return path.read_text(encoding="utf-8", errors="surrogatepass")


def write(path, text):
    """Save a page or log as the browser was served it, whatever the locale."""
    path.write_text(text, encoding="utf-8", errors="surrogatepass")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--binary", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--kinds", nargs="+", choices=KINDS, default=KINDS)
    parser.add_argument("--start", type=int, default=0, help="first seed")
    parser.add_argument("--count", type=int, default=100, help="seeds per kind")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--reduce", nargs="+", metavar="KIND-SEED", help="minimize these saved failures")
    parser.add_argument("--relayout", action="store_true", help="also compare with a layout from scratch")
    parser.add_argument("--replay", nargs="+", type=Path, help="run saved pages instead of generating")
    args = parser.parse_args()
    if args.jobs < 1 or args.timeout <= 0 or args.count < 0:
        parser.error("--jobs must be at least 1, --timeout above 0 and --count 0 or more")
    # A relative name without a directory would otherwise be looked up on PATH.
    binary = args.binary.resolve()
    if not binary.is_file():
        parser.error(f"{args.binary} is not a file")
    args.out.mkdir(parents=True, exist_ok=True)
    for number in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(number, stop)

    if args.replay:
        for path in args.replay:
            print(path.name, *run(binary, read(path), args.timeout)[:2], sep="\t", flush=True)
        return
    if args.reduce:
        def shrink(name):
            saved = args.out / f"{name}.html"
            if saved.is_file():
                # The generator's tables can change after a page is saved.
                page, relayout = parse(read(saved))
            else:
                kind, seed = name.split("-", 1)
                page, relayout = Gen(int(seed), kind).lines(), args.relayout
            wanted = run(binary, render(page, relayout), args.timeout)[1]
            if not wanted:
                return f"{name}\tdid not reproduce"
            page = reduce(page, relayout, lambda html: run(binary, html, args.timeout)[1] == wanted)
            write(args.out / f"{name}.min.html", render(page, relayout))
            return f"{name}\t{wanted}"
        with ThreadPoolExecutor(args.jobs) as pool:
            for line in pool.map(shrink, args.reduce):
                print(line, flush=True)
        return

    def one(job):
        seed, kind = job
        if stopping.is_set():
            raise SystemExit("stopped")
        html = render(Gen(seed, kind).lines(), args.relayout)
        outcome, found, log = run(binary, html, args.timeout)
        if found:
            write(args.out / f"{kind}-{seed}.html", html)
            write(args.out / f"{kind}-{seed}.log", log)
        result = {"kind": kind, "seed": seed, "outcome": outcome, "signature": found}
        again = log.count(AGAIN)
        return {**result, "again": again} if again else result

    jobs = [(seed, kind) for seed in range(args.start, args.start + args.count) for kind in args.kinds]
    buckets, examples, again = Counter(), {}, []
    with ThreadPoolExecutor(args.jobs) as pool, (args.out / "runs.jsonl").open("a", buffering=1) as record:
        for result in pool.map(one, jobs):
            record.write(json.dumps(result) + "\n")
            key = result["signature"] or "OK"
            buckets[key] += 1
            examples.setdefault(key, []).append(f"{result['kind']}-{result['seed']}")
            if "again" in result:
                again.append(f"{result['kind']}-{result['seed']}")
    for key, total in buckets.most_common():
        print(total, key, *(examples[key][:5] if key != "OK" else ()), sep="\t")
    if again:
        print(len(again), "compared again after something loaded", *again[:5], sep="\t")


if __name__ == "__main__":
    main()
