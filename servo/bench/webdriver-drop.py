"""Drag content into editable content through WebDriver, and print what the page saw.

Run from the repository root with a Servo build or with chromedriver, then compare the two:
webdriver-drop.py .runs/servo-pair/servo/target/release/STAGE --out servo.json
webdriver-drop.py chromedriver --chrome PATH --out chromium.json
webdriver-drop.py --compare servo.json chromium.json

Add --wpt DIR to drive the manual WPT pages that drop into editable content instead.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import functools
import http.client
import http.server
import json
import os
from pathlib import Path
import re
import shutil
import signal
import socket
import subprocess
import tempfile
import threading
import time

LIMIT = 15  # Seconds before a command counts as hung.
CONTROL = "\ue009"

MEASURE = r"""
// The point just inside the start edge of a character, or on the end edge of the last one.
// This measures a wrapper, because Servo ignores the offsets of a range inside a text node.
window.at = (node, offset, dx = 1, dy = 0) => {
  const page = node.ownerDocument;
  const selection = page.getSelection();
  const { anchorNode, anchorOffset, focusNode, focusOffset } = selection;
  const last = offset === node.length;
  const { data, parentNode, nextSibling } = node;
  const wrapper = page.createElement("span");
  const character = last ? offset - 1 : offset;
  wrapper.textContent = data[character];
  node.data = data.slice(0, character);
  parentNode.insertBefore(wrapper, nextSibling);
  wrapper.after(data.slice(character + 1));
  const rect = wrapper.getBoundingClientRect();
  wrapper.nextSibling.remove();
  wrapper.remove();
  node.data = data;
  // Restoring the selection of the document would clear the one in a text field.
  if (anchorNode && !page.activeElement?.matches("input, textarea"))
    selection.setBaseAndExtent(anchorNode, anchorOffset, focusNode, focusOffset);
  return [last ? rect.right + 1 : rect.left + dx, rect.top + rect.height / 2 + dy];
};
"""
HELPERS = MEASURE + r"""
window.log = [];
window.$ = selector => document.querySelector(selector);
window.text = (selector, index = 0) => {
  const root = typeof selector === "string" ? $(selector) : selector;
  const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  let node;
  do node = walker.nextNode(); while (index--);
  return node;
};
window.center = selector => {
  const rect = (typeof selector === "string" ? $(selector) : selector).getBoundingClientRect();
  return [rect.left + rect.width / 2, rect.top + rect.height / 2];
};
window.select = (start, startOffset, end, endOffset) =>
  getSelection().setBaseAndExtent(start, startOffset, end, endOffset);
const name = node => {
  if (!node) return "null";
  if (node.nodeType === 3) return JSON.stringify(node.data);
  return node.id ? "#" + node.id : node.nodeName.toLowerCase();
};
window.watch = (target, prefix = "") => {
  for (const type of ["dragstart", "drop", "dragend", "beforeinput", "input"]) {
    target.addEventListener(type, event => {
      const entry = [prefix + type, name(event.target)];
      if (event.inputType !== undefined) {
        entry.push(event.inputType, event.data, event.cancelable);
        const transfer = event.dataTransfer;
        entry.push(transfer && Object.fromEntries(["text/plain", "text/html"].map(
          type => [type, transfer.getData(type)])));
        entry.push(event.getTargetRanges().map(range => [name(range.startContainer),
          range.startOffset, name(range.endContainer), range.endOffset]));
      }
      log.push(entry);
    }, true);
  }
};
window.finish = () => {
  const selection = getSelection();
  return {
    log,
    html: (window.result || (() => document.querySelector("main").innerHTML))(),
    selection: selection.rangeCount ? selection.toString() : null,
    ran: window.ran || false,
    focused: name(document.activeElement),
  };
};
watch(window);
"""
FRAME = r"""<body contenteditable>one two<script>
for (const type of ["dragenter", "dragover"])
  addEventListener(type, event => parent.postMessage([type, event.dataTransfer.getData(
    "text/plain") + event.dataTransfer.getData("text/html")], "*"), {once: true});
addEventListener("input", event =>
  parent.postMessage([event.inputType, document.body.innerHTML.split("<script>")[0]], "*"));
</script>"""

# Each case has the content of <main>, script that prepares it, and the two points of the drag.
# "during" runs between the first moves and the drop. "keys" holds a modifier for the drop.
CASES = {
    "move-forward": dict(html="<div id=a contenteditable>one two three</div>",
                         setup="select(text('#a'), 0, text('#a'), 4)",
                         start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "move-back": dict(html="<div id=a contenteditable>one two three</div>",
                      setup="select(text('#a'), 8, text('#a'), 13)",
                      start="at(text('#a'), 9)", end="at(text('#a'), 4)"),
    "move-to-end": dict(html="<div id=a contenteditable>one two three</div>",
                        setup="select(text('#a'), 0, text('#a'), 4)",
                        start="at(text('#a'), 1)", end="at(text('#a'), 13)"),
    "copy": dict(html="<div id=a contenteditable>one two three</div>", keys=CONTROL,
                 setup="select(text('#a'), 0, text('#a'), 4)",
                 start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "onto-itself": dict(html="<div id=a contenteditable>one two three</div>",
                        setup="select(text('#a'), 0, text('#a'), 7)",
                        start="at(text('#a'), 1)", end="at(text('#a'), 5)"),
    "at-own-edge": dict(html="<div id=a contenteditable>one two three</div>",
                        setup="select(text('#a'), 0, text('#a'), 4)",
                        start="at(text('#a'), 1)", end="at(text('#a'), 4)"),
    "copy-onto-itself": dict(html="<div id=a contenteditable>one two three</div>", keys=CONTROL,
                             setup="select(text('#a'), 0, text('#a'), 7)",
                             start="at(text('#a'), 1)", end="at(text('#a'), 5)"),
    "from-text": dict(html="<p id=s>source text</p><div id=a contenteditable>one two</div>",
                      setup="select(text('#s'), 0, text('#s'), 6)",
                      start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "between-hosts": dict(
        html="<div id=s contenteditable>source text</div><div id=a contenteditable>one two</div>",
        setup="select(text('#s'), 0, text('#s'), 7)",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "from-input": dict(html="<input id=s value='source'><div id=a contenteditable>one two</div>",
                       setup="$('#s').focus(); $('#s').select()",
                       start="[$('#s').getBoundingClientRect().left + 10, center('#s')[1]]",
                       end="at(text('#a'), 4)"),
    "to-input": dict(html="<div id=s contenteditable>source text</div><input id=a value='one'>"
                          "<script>result = () => $('#s').innerHTML + '|' + $('#a').value"
                          "</script>",
                     setup="select(text('#s'), 0, text('#s'), 7)",
                     start="at(text('#s'), 1)",
                     end="[$('#a').getBoundingClientRect().right - 5, center('#a')[1]]"),
    "input-move": dict(
        html="<input id=a value='one two three'><script>result = () => $('#a').value</script>",
        setup="$('#a').focus(); $('#a').setSelectionRange(0, 4)",
        start="[$('#a').getBoundingClientRect().left + 10, center('#a')[1]]",
        end="[$('#a').getBoundingClientRect().right - 5, center('#a')[1]]"),
    "input-cancel-delete": dict(
        html="<input id=a value='one two three'><script>result = () => $('#a').value</script>",
        setup="$('#a').focus(); $('#a').setSelectionRange(0, 4); $('#a').onbeforeinput = "
              "e => { if (e.inputType === 'deleteByDrag') e.preventDefault() }",
        start="[$('#a').getBoundingClientRect().left + 10, center('#a')[1]]",
        end="[$('#a').getBoundingClientRect().right - 5, center('#a')[1]]"),
    "image-in-host": dict(
        html="<p id=s>source</p><div id=a contenteditable>one<img id=i width=60 height=40 "
             "src='data:image/svg+xml,<svg xmlns=\"http://www.w3.org/2000/svg\"/>'></div>",
        setup="select(text('#s'), 0, text('#s'), 6)",
        start="at(text('#s'), 1)", end="center('#i')"),
    "placeholder": dict(
        html="<p id=s>source</p><div id=a contenteditable><p id=t><br></p></div>",
        setup="select(text('#s'), 0, text('#s'), 6)",
        start="at(text('#s'), 1)", end="center('#t')"),
    "empty-cell": dict(
        html="<p id=s>source</p><div id=a contenteditable><table border><tr>"
             "<td id=t width=90 height=40><td>x</table></div>",
        setup="select(text('#s'), 0, text('#s'), 6)",
        start="at(text('#s'), 1)", end="center('#t')"),
    "empty-host": dict(html="<p id=s>source</p><div id=a contenteditable></div>",
                       setup="select(text('#s'), 0, text('#s'), 6)",
                       start="at(text('#s'), 1)", end="center('#a')"),
    "empty-host-padding": dict(
        html="<p id=s>source</p><div id=a contenteditable style='padding:30px'></div>",
        setup="select(text('#s'), 0, text('#s'), 6)", start="at(text('#s'), 1)",
        end="[$('#a').getBoundingClientRect().left + 8, center('#a')[1] + 20]"),
    "below-text": dict(html="<p id=s>source</p>"
                            "<div id=a contenteditable style='height:90px'>one two</div>",
                       setup="select(text('#s'), 0, text('#s'), 6)",
                       start="at(text('#s'), 1)", end="at(text('#a'), 4, 1, 50)"),
    "collapsed-spaces": dict(
        html="<div id=a contenteditable>one two three</div>",
        setup="select(text('#a'), 4, text('#a'), 7)",
        start="at(text('#a'), 5)", end="at(text('#a'), 13)"),
    "design-mode": dict(html="<div id=a>one two three</div>",
                        setup="document.designMode = 'on'; select(text('#a'), 0, text('#a'), 4)",
                        start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "plaintext-only": dict(
        html="<p id=s><b>bold</b> text</p><div id=a contenteditable=plaintext-only>one two</div>",
        setup="select(text('#s'), 0, text('#s', 1), 5)",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "bold": dict(html="<p id=s>some <b>bold</b> text</p><div id=a contenteditable>one two</div>",
                 setup="select(text('#s'), 0, text('#s', 2), 5)",
                 start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "move-bold": dict(html="<div id=a contenteditable>one <b>two</b> three</div>",
                      setup="select(text('#a', 1), 0, text('#a', 1), 3)",
                      start="at(text('#a', 1), 1)", end="at(text('#a', 2), 6)"),
    "across-blocks": dict(
        html="<div id=a contenteditable><p>one two</p><p>three four</p></div>",
        setup="select(text('#a'), 4, text('#a', 1), 6)",
        start="at(text('#a'), 5)", end="at(text('#a', 1), 8)"),
    "across-blocks-back": dict(
        html="<div id=a contenteditable><p>one two</p><p>three four</p></div>",
        setup="select(text('#a'), 4, text('#a', 1), 6)",
        start="at(text('#a'), 5)", end="at(text('#a'), 1)"),
    "whole-block": dict(
        html="<div id=a contenteditable><p>one</p><p>two</p><p>three</p></div>",
        setup="select(text('#a'), 0, text('#a'), 3)",
        start="at(text('#a'), 1)", end="at(text('#a', 2), 5)"),
    "list": dict(html="<div id=a contenteditable><ul><li>one<li>two<li>three</ul></div>",
                 setup="select(text('#a'), 0, text('#a'), 3)",
                 start="at(text('#a'), 1)", end="at(text('#a', 2), 5)"),
    "table": dict(html="<div id=a contenteditable><table border><tr><td>one<td>two"
                       "<tr><td>three<td>four</table></div>",
                  setup="select(text('#a'), 0, text('#a'), 3)",
                  start="at(text('#a'), 1)", end="at(text('#a', 3), 2)"),
    "table-cells": dict(html="<div id=a contenteditable><table border><tr><td>one<td>two"
                             "</table><p>end</div>",
                        setup="select(text('#a'), 0, text('#a', 1), 3)",
                        start="at(text('#a'), 1)", end="at(text('#a', 2), 3)"),
    "non-editable-island": dict(
        html="<p id=s>source</p><div id=a contenteditable>one "
             "<b contenteditable=false>island</b> two</div>",
        setup="select(text('#s'), 0, text('#s'), 6)",
        start="at(text('#s'), 1)", end="at(text('#a', 1), 3)"),
    "nested-host": dict(
        html="<div id=a contenteditable>one <span contenteditable=false>x"
             "<b id=b contenteditable>inner</b></span> two</div>",
        setup="select(text('#a'), 0, text('#a'), 3)",
        start="at(text('#a'), 1)", end="at(text('#b'), 2)"),
    "select-with-island": dict(
        html="<div id=a contenteditable>one <b contenteditable=false>island</b> two</div>",
        setup="select(text('#a'), 0, text('#a', 2), 2)",
        start="at(text('#a'), 1)", end="at(text('#a', 2), 4)"),
    "display-none": dict(
        html="<p id=s>so<span style='display:none'>hidden</span>urce</p>"
             "<div id=a contenteditable>one<i style='display:none'>gone</i> two</div>",
        setup="select(text('#s'), 0, text('#s', 2), 4)",
        start="at(text('#s'), 1)", end="at(text('#a', 2), 2)"),
    "right-to-left": dict(
        html="<div id=a contenteditable dir=rtl>\u05d0\u05d1\u05d2 \u05d3\u05d4\u05d5</div>",
        setup="select(text('#a'), 0, text('#a'), 3)",
        start="at(text('#a'), 1, 4)", end="at(text('#a'), 5, 2)"),
    "vertical": dict(
        html="<div id=a contenteditable style='writing-mode:vertical-rl;height:200px'>"
             "one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4)",
        start="at(text('#a'), 1)",
        end="(r => [r[0] + 5, r[1]])(at(text('#a'), 9, 1))"),
    "transform": dict(
        html="<div id=a contenteditable style='transform:rotate(90deg) scale(1.5);width:150px;"
             "margin:120px'>one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4)",
        start="(r => [r[0] + 5, r[1]])(at(text('#a'), 1))",
        end="(r => [r[0] + 5, r[1]])(at(text('#a'), 9))"),
    "scrolled-host": dict(
        html="<div id=a contenteditable style='height:60px;width:200px;overflow:auto'>"
             + "".join(f"<p>line {i}</p>" for i in range(20)) + "</div>",
        setup="$('#a').scrollTop = 300; $('#a').children[9].id = 'l'; $('#l').scrollIntoView();"
              "select(text('#l'), 0, text('#l'), 4)",
        start="at(text('#l'), 1)", end="at(text('#l'), 6)"),
    "shadow-host": dict(
        html="<p id=s>source</p><div id=h></div>",
        setup="const r = $('#h').attachShadow({mode: 'open'});"
              "r.innerHTML = '<div contenteditable>one two</div>'; watch(r, 'shadow ');"
              "select(text('#s'), 0, text('#s'), 6); result = () => r.innerHTML",
        start="at(text('#s'), 1)", end="at(text($('#h').shadowRoot), 4)"),
    "slotted": dict(
        html="<p id=s>source</p><div id=h><div id=a contenteditable>one two</div></div>",
        setup="$('#h').attachShadow({mode: 'open'}).innerHTML = '<b><slot></slot></b>';"
              "select(text('#s'), 0, text('#s'), 6)",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "frame": dict(
        html="<p id=s>source</p><iframe id=f srcdoc='<body contenteditable>one two'></iframe>",
        setup="select(text('#s'), 0, text('#s'), 6); watch($('#f').contentWindow, 'frame ');"
              "result = () => $('#f').contentDocument.body.innerHTML",
        start="at(text('#s'), 1)",
        end="(([x, y], f) => [x + f.left + 2, y + f.top + 2])"
            "(at(text($('#f').contentDocument.body), 4), $('#f').getBoundingClientRect())"),
    # The frame is from another origin, so it reports what it saw with messages.
    "cross-origin-frame": dict(
        html="<p id=s draggable=true>source</p><iframe id=f></iframe>",
        setup="$('#f').src = `http://localhost:${location.port}/frame`; $('#s').ondragstart ="
              " event => event.dataTransfer.setData('text/html', '<b>bold</b><script>parent."
              "postMessage(\\'ran\\', \\'*\\')</' + 'script>"
              "<img src=x onerror=\"parent.postMessage("
              "\\'ran\\', \\'*\\')\"><a href=\"javascript:1\">link</a>');"
              "onmessage = event => event.data === 'ran' ? ran = true : log.push(event.data);"
              "result = () => ''",
        start="at(text('#s'), 1)",
        end="(f => [f.left + 60, f.top + 20])($('#f').getBoundingClientRect())"),
    "inert-host": dict(html="<p id=s>source</p><div id=a contenteditable inert>one two</div>",
                       setup="select(text('#s'), 0, text('#s'), 6)",
                       start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "cancel-drop": dict(html="<div id=a contenteditable>one two three</div>",
                        setup="select(text('#a'), 0, text('#a'), 4);"
                              "$('#a').ondrop = event => event.preventDefault()",
                        start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "cancel-insert": dict(html="<div id=a contenteditable>one two three</div>",
                          setup="select(text('#a'), 0, text('#a'), 4); $('#a').onbeforeinput = "
                                "e => { if (e.inputType === 'insertFromDrop') e.preventDefault() }",
                          start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "cancel-delete": dict(html="<div id=a contenteditable>one two three</div>",
                          setup="select(text('#a'), 0, text('#a'), 4); $('#a').onbeforeinput = "
                                "e => { if (e.inputType === 'deleteByDrag') e.preventDefault() }",
                          start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "allow-copy": dict(html="<div id=a contenteditable>one two three</div>",
                       setup="select(text('#a'), 0, text('#a'), 4); ondragstart = "
                             "e => { e.dataTransfer.effectAllowed = 'copy' }",
                       start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "draggable": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable>one two</div>",
        setup="ondragstart = e => e.dataTransfer.setData('text/html', '<b>bold</b>')",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "both-types": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable>one two</div>",
        setup="ondragstart = e => { e.dataTransfer.setData('text/html', '<b>bold</b>');"
              "e.dataTransfer.setData('text/plain', 'plain') }",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "plaintext-only-html": dict(
        html="<p id=s draggable=true>source</p>"
             "<div id=a contenteditable=plaintext-only>one two</div>",
        setup="ondragstart = e => e.dataTransfer.setData('text/html', '<b>bold</b>')",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "draggable-blocks": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable><p>one two</p></div>",
        setup="ondragstart = e => e.dataTransfer.setData('text/html', '<p>first<p>second')",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "empty-data": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable>one two</div>",
        setup="$('#s').ondragstart = event => event.dataTransfer.setData('text/plain', '')",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "large-data": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable>one two</div>",
        setup="$('#s').ondragstart = event => event.dataTransfer.setData('text/plain',"
              "'word '.repeat(50000)); result = () => { log.length = 0; getSelection().empty();"
              "return $('#a').textContent.length }",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "unsafe-html": dict(
        html="<p id=s draggable=true>source</p><div id=a contenteditable>one two</div>",
        setup="""ondragstart = e => e.dataTransfer.setData('text/html',
            '<b onclick="ran=1">x</b><script>ran = 1</' + 'script><img src=x: onerror="ran=1">' +
            '<a href="javascript:ran=1">link</a><iframe srcdoc="<script>parent.ran=1</' +
            'script>"></iframe><svg onload="ran=1"><script>ran=1</' + 'script></svg>' +
            '<style>* { color: red }</style><object data="data:text/html,x"></object>' +
            '<form action="javascript:ran=1"><button formaction="javascript:ran=1">b</button>' +
            '</form><template><script>ran=1</' + 'script></template><base href="//x/">' +
            '<meta http-equiv=refresh content="0;url=javascript:ran=1"><embed src="data:,x">')""",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "protected-data": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two</div>",
        setup="select(text('#s'), 0, text('#s'), 6); for (const type of ['dragenter', 'dragover'])"
              "$('#a').addEventListener(type, e => log.push([type, e.dataTransfer.getData("
              "'text/plain') + e.dataTransfer.getData('text/html')]), {once: true})",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "made-up-events": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two</div>",
        setup="select(text('#a'), 0, text('#a'), 3); const t = new DataTransfer();"
              "t.setData('text/plain', 'fake'); for (const type of ['dragstart', 'dragenter',"
              "'dragover', 'drop', 'dragend']) $('#a').dispatchEvent(new DragEvent(type,"
              "{bubbles: true, cancelable: true, dataTransfer: t}))",
        start="at(text('#s'), 1)", end="at(text('#s'), 2)"),
    "remove-source": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two</div>",
        setup="select(text('#s'), 0, text('#s'), 6)", during="$('#s').remove()",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "remove-host": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two</div>",
        setup="select(text('#s'), 0, text('#s'), 6)", during="$('#a').remove()",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "remove-host-on-drop": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two</div>",
        setup="select(text('#s'), 0, text('#s'), 6); $('#a').ondrop = () => $('#a').remove()",
        start="at(text('#s'), 1)", end="at(text('#a'), 4)"),
    "remove-host-on-beforeinput": dict(
        html="<div id=a contenteditable>one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4);"
              "$('#a').onbeforeinput = () => $('#a').remove()",
        start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "remove-target-on-delete": dict(
        html="<div id=a contenteditable><p>one two</p><p id=t>three</p></div>",
        setup="select(text('#a'), 0, text('#a'), 4); $('#a').onbeforeinput = e => {"
              "if (e.inputType === 'deleteByDrag') $('#t').remove() }",
        start="at(text('#a'), 1)", end="at(text('#t'), 3)"),
    "shorten-target-on-insert": dict(
        html="<p id=s>source</p><div id=a contenteditable>one two three</div>",
        setup="select(text('#s'), 0, text('#s'), 6);"
              "$('#a').onbeforeinput = () => { text('#a').data = 'on' }",
        start="at(text('#s'), 1)", end="at(text('#a'), 8)"),
    "change-selection-during": dict(
        html="<div id=a contenteditable>one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4)",
        during="select(text('#a'), 8, text('#a'), 13)",
        start="at(text('#a'), 1)", end="at(text('#a'), 6)"),
    "clear-selection-during": dict(
        html="<div id=a contenteditable>one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4)", during="getSelection().removeAllRanges()",
        start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
    "stop-editing-on-drop": dict(
        html="<div id=a contenteditable>one two three</div>",
        setup="select(text('#a'), 0, text('#a'), 4);"
              "$('#a').ondrop = () => { $('#a').contentEditable = 'false' }",
        start="at(text('#a'), 1)", end="at(text('#a'), 8)"),
}

WPT_PAGES = [
    *(f"/html/editing/dnd/drop/events-{name}-manual.tentative.html" for name in (
        "contenteditable", "contenteditable-same-element", "input", "input-same-element",
        "textarea", "textarea-same-element")),
    "/editing/manual/contenteditable-insertfromdrop-type-inputevent-data-manual.html",
    "/html/editing/dnd/events/dragdrop-text-elements-input-event-manual.html",
    *(f"/html/editing/dnd/selection/{number:03}.xhtml" for number in (
        *range(21, 31), 35, 36, 41, 42, 49, 50, 55, 56, 63, 64, 70, 96, 97, 102, 103,
        *range(121, 127), 141, 162, 168, 169)),
    *(f"/html/editing/dnd/svg/{name}" for name in ("024.xhtml", "025.xhtml")),
]
# Find the source and target of a manual page, which can be in frames. Return their points.
WPT_POINTS = r"""
const frames = [[document, 0, 0]];
for (const frame of document.querySelectorAll("iframe, frame, object")) {
  const rect = frame.getBoundingClientRect();
  if (frame.contentDocument)
    frames.push([frame.contentDocument, rect.left + frame.clientLeft, rect.top + frame.clientTop]);
}
const controls = "input:not([type=button]), textarea";
let source, target, sourceNode;
const dragged = document.querySelector("[data-select]");
for (const [page, x, y] of frames) {
  const control = [...page.querySelectorAll(controls)].find(
    control => !dragged || control === dragged);
  const selection = page.defaultView.getSelection();
  let rect;
  if (page.querySelector("svg text"))
    selection.selectAllChildren(page.querySelector("svg text"));
  if (page.querySelector("#editable, #div1"))
    selection.setBaseAndExtent(page.querySelector("#editable, #div1").firstChild, 0,
                               page.querySelector("#editable, #div1").firstChild, 6);
  if (!selection.isCollapsed) {
    const range = selection.getRangeAt(0);
    sourceNode = selection.anchorNode;
    const svgText = page.querySelector("svg text");
    const inText = range.startContainer.nodeType === 3;
    const text = inText ? range.startContainer : page.createTreeWalker(
      range.startContainer, NodeFilter.SHOW_TEXT).nextNode();
    if (svgText) {
      rect = svgText.getBoundingClientRect();
    } else if (!source) {
      const { direction } = getComputedStyle(text.parentNode);
      const [left, top] = at(text, inText ? range.startOffset : 0, direction === "rtl" ? -12 : 12);
      source = [x + left, y + top];
    }
  } else if (control) {
    if (control.selectionStart === control.selectionEnd) control.select();
    rect = control.getBoundingClientRect();
    sourceNode = control;
  }
  if (rect?.width && !source)
    source = [x + rect.left + 12, y + rect.top + Math.min(rect.height / 2, 14)];
}
for (const [page, x, y] of frames) {
  const targets = [...page.querySelectorAll("#div-target1, #b, #editable, [contenteditable]")]
    .filter(target => !target.querySelector("#editable"));
  const found = targets.filter(target => !target.contains(sourceNode)).pop() || targets.pop();
  if (!found) continue;
  const rect = found.getBoundingClientRect();
  const from = found.contains(sourceNode) && !found.matches(controls) ? 0.9 : 0.5;
  window.dropTarget = found;
  target = [x + rect.left + rect.width * (found.contains(sourceNode) ? 0.2 : 0.5),
            y + rect.top + rect.height * from];
  if (dragged && dragged === found) target = [x + rect.left + 95, y + rect.top + rect.height / 2];
}
window.sources = sourceNode;
window.wptLog = [];
for (const [page] of frames)
  for (const type of ["beforeinput", "input"])
    page.addEventListener(type, event => wptLog.push(type + ":" + event.inputType), true);
return [source, target];
"""
WPT_RESULT = r"""
return {
  log: wptLog,
  target: "value" in dropTarget ? dropTarget.value : dropTarget.textContent,
  source: sources.value ?? sources.textContent,
  results: [...document.querySelectorAll("#results .result, #log .pass, #log .fail, #out div")]
    .map(element => element.textContent),
  status: document.querySelector("#summary")?.textContent,
};
"""


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".xhtml": "application/xhtml+xml", ".svg": "image/svg+xml"}

    def do_GET(self):
        if self.path not in ("/case", "/frame"):
            return super().do_GET()
        body = (b"<!doctype html><meta charset=utf-8><style>body { font: 20px/30px monospace }"
                b"</style>")
        if self.path == "/case":
            body += b"<script>" + HELPERS.encode() + b"</script><main></main>"
        else:
            body += FRAME.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


def free_port():
    with socket.socket() as server:
        server.bind(("127.0.0.1", 0))
        return server.getsockname()[1]


class Browser:
    """A WebDriver session in its own process."""
    def __init__(self, binary, chrome, prefs=()):
        self.port = free_port()
        self.is_servo = not chrome
        self.profile = tempfile.mkdtemp()
        env = {key: value for key, value in os.environ.items() if "proxy" not in key.lower()}
        if self.is_servo:
            command = [binary, f"--webdriver={self.port}", "--headless", "--temporary-storage",
                       "--pref", "dom_exec_command_enabled",
                       *(f"--pref={pref}" for pref in prefs), "about:blank"]
            cwd = Path(binary).resolve().parents[2]
            options = {}
        else:
            command, cwd = [binary, f"--port={self.port}"], None
            options = {"goog:chromeOptions": {"binary": chrome, "args": [
                "--headless=new", "--no-sandbox", f"--user-data-dir={self.profile}"]}}
        self.log = open(Path(self.profile) / "log", "w+")
        self.process = subprocess.Popen(command, cwd=cwd, env=env, stdout=self.log,
                                        stderr=self.log, start_new_session=True)
        for _ in range(100):
            try:
                self.command("GET", "/status")
                break
            except OSError:
                time.sleep(0.2)
        self.session = "/session/" + self.command(
            "POST", "/session", {"capabilities": {"alwaysMatch": options}})["sessionId"]

    def command(self, method, path, body=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=LIMIT)
        connection.request(method, path, None if body is None else json.dumps(body),
                           {"Content-Type": "application/json"})
        response = connection.getresponse()
        value = json.loads(response.read())["value"]
        if response.status != 200:
            raise RuntimeError(f"{value['error']}: {value['message'][:300]}")
        return value

    def run(self, method, path, body):
        return self.command(method, self.session + path, body)

    def script(self, script):
        return self.run("POST", "/execute/sync", {"script": script, "args": []})

    def pointer(self, *actions):
        self.run("POST", "/actions", {"actions": [{
            "type": "pointer", "id": "mouse", "parameters": {"pointerType": "mouse"},
            "actions": list(actions)}]})

    def key(self, action, value):
        self.run("POST", "/actions", {"actions": [
            {"type": "key", "id": "keys", "actions": [{"type": action, "value": value}]}]})

    def drag(self, start, end, during=None, keys=None):
        def move(x, y):
            return {"type": "pointerMove", "x": round(x), "y": round(y), "duration": 0}
        # The first moves stay near the source, because a page can change before the last one.
        self.pointer(move(*start), {"type": "pointerDown", "button": 0},
                     move(start[0] + 6, start[1] + 4), move(start[0] + 9, start[1] + 6))
        if keys:
            self.key("keyDown", keys)
        self.pointer(move((start[0] + end[0]) / 2, (start[1] + end[1]) / 2), move(*end))
        if during:
            self.script(during)
        self.pointer(move(*end), {"type": "pointerUp", "button": 0})
        if keys:
            self.key("keyUp", keys)
        time.sleep(0.15)

    def close(self):
        try:
            self.command("DELETE", self.session)
        except (OSError, RuntimeError, AttributeError):
            pass
        # The installed chromedriver can be a wrapper, so stop the processes it started too.
        os.killpg(self.process.pid, signal.SIGKILL)
        self.process.wait()
        self.log.seek(0)
        panics = [line for line in self.log.read().splitlines() if "panicked" in line]
        self.log.close()
        shutil.rmtree(self.profile, ignore_errors=True)
        return panics


def run_case(browser, origin, name):
    case = CASES[name]
    browser.run("POST", "/url", {"url": origin + "/case"})
    # Assigning innerHTML does not run scripts, so the case's own script is run after it.
    html, *scripts = re.split(r"<script>(.*?)</script>", case["html"])
    browser.script(f"document.querySelector('main').innerHTML = {json.dumps(html)};"
                   + "".join(scripts))
    if "iframe" in html:
        time.sleep(0.5)
    browser.script(case["setup"])
    if "/frame" in case["setup"]:
        time.sleep(0.5)
    start, end = browser.script(f"return [{case['start']}, {case['end']}]")
    browser.drag(start, end, case.get("during"), case.get("keys"))
    return browser.script("return finish()")


def run_page(browser, origin, path):
    browser.run("POST", "/window/rect", {"width": 1000, "height": 1600})
    browser.run("POST", "/url", {"url": origin + path})
    time.sleep(0.3)
    start, end = browser.script(MEASURE + WPT_POINTS)
    if not start or not end:
        return "The page shows no source or no target"
    browser.drag(start, end)
    return browser.script(WPT_RESULT)


def compare(first, second):
    first, second = (json.loads(path.read_text()) for path in (first, second))
    same = 0
    for name in sorted(first.keys() | second.keys()):
        left, right = first.get(name), second.get(name)
        if left == right:
            same += 1
            continue
        print("==", name)
        if not all(isinstance(result, dict) for result in (left, right)):
            print("  ", left, "\n  ", right)
            continue
        for key in left.keys() | right.keys():
            if left.get(key) != right.get(key):
                for result in (left, right):
                    print(f"  {key}:", json.dumps(result.get(key), ensure_ascii=False))
    print(f"{same} of {len(first.keys() | second.keys())} are the same")


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("binary", nargs="?", help="a Servo build, or chromedriver")
    parser.add_argument("names", nargs="*", help="cases or pages to run, instead of all of them")
    parser.add_argument("--chrome", help="the browser for chromedriver")
    parser.add_argument("--wpt", type=Path, help="drive the manual pages of this WPT checkout")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--pref", action="append", default=[], help="a Servo preference to set")
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--compare", nargs=2, type=Path)
    args = parser.parse_args()
    if args.compare:
        return compare(*args.compare)
    if not args.binary:
        parser.error("Pass a browser")
    names = args.names or (WPT_PAGES if args.wpt else list(CASES))
    server = http.server.ThreadingHTTPServer(
        ("127.0.0.1", 0), functools.partial(Handler, directory=args.wpt or "/nonexistent"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    origin = f"http://127.0.0.1:{server.server_port}"
    binary = str(Path(shutil.which(args.binary) or args.binary).absolute())

    def run(name):
        browser = Browser(binary, args.chrome, args.pref)
        try:
            result = (run_page if args.wpt else run_case)(browser, origin, name)
        except Exception as error:
            result = f"{type(error).__name__}: {error}"
        if panics := browser.close():
            result = f"PANIC {panics} {result}"
        return name, result

    with ThreadPoolExecutor(args.jobs) as pool:
        results = dict(pool.map(run, names))
    text = json.dumps(results, indent=1, ensure_ascii=False)
    if args.out:
        args.out.write_text(text + "\n")
    else:
        print(text)


if __name__ == "__main__":
    main()
