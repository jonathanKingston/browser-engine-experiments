#!/usr/bin/env python3
"""Generate deterministic sample pages for perfrun.py under .runs/compare/pages."""
import html
import random
import re
from pathlib import Path

import markdown

HERE = Path(__file__).resolve().parent
REPO = next((d for d in HERE.parents if (d / "servo/pins.json").is_file()), Path.cwd())
OUT = REPO / ".runs" / "compare" / "pages"
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "img").mkdir(exist_ok=True)
README = (REPO / "servo" / "README.md").read_text()
WORDS = [w for w in re.findall(r"[a-z]{2,12}", README.lower())]
rng = random.Random(1234)


def words(n):
    return " ".join(rng.choice(WORDS) for _ in range(n))


def sentence():
    s = words(rng.randint(6, 22))
    return s[0].upper() + s[1:] + rng.choice([".", ".", ".", ",", ";"])


def paragraph(links=True):
    parts = []
    for _ in range(rng.randint(3, 7)):
        s = html.escape(sentence())
        if links and rng.random() < 0.6:
            w = s.split(" ")
            i = rng.randrange(len(w))
            w[i] = f'<a href="#ref-{rng.randint(1, 400)}">{w[i]}</a>'
            if rng.random() < 0.3:
                j = rng.randrange(len(w))
                w[j] = f"<b>{w[j]}</b>"
            if rng.random() < 0.3:
                w.append(f'<sup class="ref"><a href="#cite-{rng.randint(1, 400)}">[{rng.randint(1, 400)}]</a></sup>')
            s = " ".join(w)
        parts.append(s)
    return "<p>" + " ".join(parts) + "</p>"


def svg_image(i, w=320, h=200):
    hue = (i * 47) % 360
    shapes = []
    r = random.Random(i)
    for k in range(12):
        shapes.append(f'<circle cx="{r.randint(0, w)}" cy="{r.randint(0, h)}" r="{r.randint(8, 50)}" '
                      f'fill="hsl({(hue + k * 20) % 360},70%,{r.randint(35, 75)}%)" fill-opacity="0.7"/>')
    path = f"M0 {h} " + " ".join(f"L{x} {r.randint(h // 3, h)}" for x in range(0, w + 1, 16)) + f" L{w} {h} Z"
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
           f'<rect width="100%" height="100%" fill="hsl({hue},40%,92%)"/>{"".join(shapes)}'
           f'<path d="{path}" fill="hsl({hue},50%,30%)" fill-opacity="0.5"/></svg>')
    name = f"img/fig{i}.svg"
    (OUT / name).write_text(svg)
    return name


PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{title}</title>
<meta name="viewport" content="width=device-width">
<style>{css}</style></head>
<body>{body}</body></html>
"""

ARTICLE_CSS = """
html { font: 14px/1.6 sans-serif; color: #202122; background: #f8f9fa; }
body { margin: 0; }
header.top { position: sticky; top: 0; z-index: 3; display: flex; align-items: center; gap: 16px;
  padding: 8px 24px; background: #fff; border-bottom: 1px solid #a2a9b1; }
header.top .logo { font: bold 20px serif; } header.top input { flex: 1; max-width: 400px; padding: 6px; }
.layout { display: flex; max-width: 1200px; margin: 0 auto; }
nav.side { flex: 0 0 160px; padding: 16px; font-size: 13px; }
nav.side ul { list-style: none; padding: 0; } nav.side li { margin: 4px 0; }
main { flex: 1; min-width: 0; background: #fff; border: 1px solid #a7d7f9; border-right: 0; padding: 16px 32px; }
h1 { font: 28px/1.3 serif; border-bottom: 1px solid #a2a9b1; margin: 0 0 8px; }
h2 { font: 21px/1.3 serif; border-bottom: 1px solid #a2a9b1; margin: 24px 0 8px; }
h3 { font-size: 16px; margin: 16px 0 4px; }
a { color: #3366cc; text-decoration: none; } a:hover { text-decoration: underline; }
sup.ref { font-size: 75%; line-height: 1; }
.infobox { float: right; clear: right; width: 280px; margin: 0 0 16px 16px; border: 1px solid #a2a9b1;
  background: #f8f9fa; font-size: 12px; border-collapse: collapse; }
.infobox th, .infobox td { padding: 3px 6px; vertical-align: top; text-align: left; border-top: 1px solid #eaecf0; }
.infobox caption { font-weight: bold; font-size: 15px; padding: 4px; }
.toc { display: inline-block; border: 1px solid #a2a9b1; background: #f8f9fa; padding: 8px 16px; font-size: 13px; }
.toc ol { counter-reset: item; list-style: none; padding-left: 16px; margin: 0; }
.toc li::before { counter-increment: item; content: counters(item, ".") " "; color: #555; }
figure.thumb { float: right; clear: right; margin: 4px 0 12px 16px; padding: 3px; border: 1px solid #c8ccd1;
  background: #f8f9fa; font-size: 12px; width: 222px; }
figure.thumb img { display: block; width: 220px; height: auto; border: 1px solid #c8ccd1; }
table.wikitable { border-collapse: collapse; margin: 12px 0; background: #f8f9fa; font-size: 13px; }
table.wikitable th, table.wikitable td { border: 1px solid #a2a9b1; padding: 4px 8px; }
table.wikitable th { background: #eaecf0; }
table.wikitable tr:nth-child(even) td { background: #fff; }
ol.references { font-size: 12px; columns: 2 300px; column-gap: 32px; }
ol.references li { break-inside: avoid; margin-bottom: 4px; }
.navbox { clear: both; width: 100%; border: 1px solid #a2a9b1; margin-top: 16px; font-size: 12px; border-collapse: collapse; }
.navbox th { background: #ccf; padding: 4px; } .navbox td { padding: 4px 8px; border-top: 2px solid #fdfdfd; }
.navbox td.group { background: #ddf; font-weight: bold; white-space: nowrap; text-align: right; }
.navbox td.list a + a::before { content: " · "; color: #202122; }
footer { padding: 16px 24px; font-size: 12px; color: #54595d; }
.__perf_probe main { padding: 16px 30px; }
"""


def article():
    body = ['<header class="top"><span class="logo">Encyclopedia</span><input placeholder="Search">'
            '<a href="#">Log in</a></header><div class="layout"><nav class="side"><ul>']
    body += [f'<li><a href="#">{html.escape(words(2).title())}</a></li>' for _ in range(24)]
    body.append("</ul></nav><main><h1>Layout engine</h1>")
    rows = "".join(f"<tr><th>{html.escape(words(1).title())}</th><td>{html.escape(words(rng.randint(2, 8)))}</td></tr>"
                   for _ in range(18))
    body.append(f'<table class="infobox"><caption>Layout engine</caption><tr><td colspan=2>'
                f'<img src="{svg_image(0, 270, 180)}" width=270 height=180 alt=""></td></tr>{rows}</table>')
    body.append(paragraph())
    sections = []
    for s in range(1, 41):
        subs = [f"{s}.{t}" for t in range(1, rng.randint(1, 5))]
        sections.append((s, words(rng.randint(1, 4)).title(), subs))
    toc = ['<div class="toc"><b>Contents</b><ol>']
    for s, title, subs in sections:
        toc.append(f'<li><a href="#s{s}">{html.escape(title)}</a>')
        if subs:
            toc.append("<ol>" + "".join(f'<li><a href="#s{t}">{html.escape(words(3).title())}</a></li>' for t in subs) + "</ol>")
        toc.append("</li>")
    toc.append("</ol></div>")
    body.append("".join(toc))
    fig = 1
    for s, title, subs in sections:
        body.append(f'<h2 id="s{s}">{html.escape(title)}</h2>')
        if s % 3 == 0:
            body.append(f'<figure class="thumb"><img src="{svg_image(fig)}" width=220 height=138 alt="">'
                        f"<figcaption>{html.escape(sentence())}</figcaption></figure>")
            fig += 1
        for _ in range(rng.randint(2, 4)):
            body.append(paragraph())
        for t in subs:
            body.append(f'<h3 id="s{t}">{html.escape(words(3).title())}</h3>')
            for _ in range(rng.randint(1, 3)):
                body.append(paragraph())
        if s % 5 == 0:
            head = "".join(f"<th>{html.escape(words(1).title())}</th>" for _ in range(5))
            trs = "".join("<tr>" + "".join(f"<td>{html.escape(words(rng.randint(1, 3)))}</td>" for _ in range(5)) + "</tr>"
                          for _ in range(12))
            body.append(f'<table class="wikitable"><tr>{head}</tr>{trs}</table>')
        if s % 7 == 0:
            body.append("<ul>" + "".join(f"<li>{html.escape(sentence())}</li>" for _ in range(8)) + "</ul>")
    body.append('<h2 id="references">References</h2><ol class="references">')
    for i in range(1, 401):
        body.append(f'<li id="cite-{i}"><a href="#">^</a> {html.escape(words(4).title())}. '
                    f'<i>{html.escape(words(6))}</i>. Retrieved {rng.randint(1, 28)} {rng.choice(["March", "June", "October"])} 20{rng.randint(10, 26)}.</li>')
    body.append("</ol>")
    for n in range(3):
        trs = []
        for g in range(6):
            links = "".join(f'<a href="#">{html.escape(words(rng.randint(1, 2)))}</a>' for _ in range(rng.randint(8, 20)))
            trs.append(f'<tr><td class="group">{html.escape(words(2).title())}</td><td class="list">{links}</td></tr>')
        body.append(f'<table class="navbox"><tr><th colspan=2>{html.escape(words(3).title())}</th></tr>{"".join(trs)}</table>')
    body.append("</main></div><footer>" + html.escape(sentence() * 3) + "</footer>")
    return PAGE.format(title="Layout engine - Encyclopedia", css=ARTICLE_CSS, body="\n".join(body))


def table():
    css = """
html { font: 13px/1.4 system-ui, sans-serif; } body { margin: 16px; }
.toolbar { display: flex; gap: 8px; margin-bottom: 8px; }
table { border-collapse: collapse; width: 100%; font-variant-numeric: tabular-nums; }
thead th { position: sticky; top: 0; background: #334; color: #fff; text-align: left; padding: 6px 8px; }
td { padding: 4px 8px; border-bottom: 1px solid #ddd; }
tbody tr:nth-child(odd) { background: #f6f7fb; } tbody tr:hover { background: #ffe; }
td.num { text-align: right; } td.neg { color: #b00; }
.tag { display: inline-block; padding: 0 6px; border-radius: 8px; background: #def; font-size: 11px; }
"""
    cols = ["Id", "Name", "Region", "Owner", "Status", "Units", "Price", "Change"]
    rows = []
    for i in range(3000):
        change = rng.uniform(-10, 10)
        rows.append(f"<tr><td>{i + 1}</td><td>{html.escape(words(2).title())}</td><td>{rng.choice(['EMEA', 'APAC', 'AMER'])}</td>"
                    f"<td>{html.escape(words(1).title())}</td><td><span class=tag>{rng.choice(['open', 'closed', 'pending'])}</span></td>"
                    f"<td class=num>{rng.randint(1, 99999):,}</td><td class=num>{rng.uniform(1, 999):.2f}</td>"
                    f"<td class='num{' neg' if change < 0 else ''}'>{change:+.2f}%</td></tr>")
    body = ('<div class="toolbar"><input placeholder="Filter"><button>Export</button><select><option>All</option>'
            '<option>Open</option></select></div><table><thead><tr>' + "".join(f"<th>{c}</th>" for c in cols) +
            "</tr></thead><tbody>" + "\n".join(rows) + "</tbody></table>")
    return PAGE.format(title="Data table", css=css, body=body)


def dashboard():
    css = """
:root { --bg: #0f1222; --card: #1a1f38; --fg: #e8eaf6; --muted: #8f96c2; --accent: #6c8cff; --radius: 12px; }
html { font: 14px/1.5 system-ui, sans-serif; color: var(--fg); background: var(--bg); }
body { margin: 0; display: grid; grid-template-columns: 220px 1fr; grid-template-rows: 56px 1fr; min-height: 100vh; }
header { grid-column: 1 / -1; display: flex; align-items: center; justify-content: space-between; padding: 0 20px;
  background: linear-gradient(90deg, #232a52, #151a33); box-shadow: 0 2px 8px rgba(0,0,0,.4); position: sticky; top: 0; z-index: 2; }
aside { padding: 16px; border-right: 1px solid #262c4f; } aside a { display: block; color: var(--muted); padding: 6px 10px; border-radius: 8px; text-decoration: none; }
aside a:first-child { background: #262c4f; color: var(--fg); }
main { padding: 20px; display: grid; grid-template-columns: repeat(auto-fill, minmax(260px, 1fr)); gap: 16px; align-content: start; }
.card { background: var(--card); border-radius: var(--radius); padding: 16px; box-shadow: 0 4px 16px rgba(0,0,0,.25);
  display: flex; flex-direction: column; gap: 8px; border: 1px solid rgba(255,255,255,.05); }
.card.wide { grid-column: span 2; } .card h3 { margin: 0; font-size: 13px; color: var(--muted); text-transform: uppercase; letter-spacing: .08em; }
.kpi { font-size: 28px; font-weight: 700; } .delta { font-size: 12px; padding: 2px 8px; border-radius: 999px; align-self: flex-start; }
.up { background: rgba(80,200,120,.15); color: #6fdc95; } .down { background: rgba(255,90,90,.15); color: #ff8a8a; }
.row { display: flex; justify-content: space-between; align-items: center; gap: 8px; border-top: 1px solid #262c4f; padding-top: 6px; }
.bar { height: 6px; border-radius: 3px; background: #262c4f; overflow: hidden; } .bar > i { display: block; height: 100%; background: linear-gradient(90deg, var(--accent), #b06cff); }
.avatar { width: 28px; height: 28px; border-radius: 50%; background: radial-gradient(circle at 30% 30%, #fff8, #6c8cff); flex: none; }
svg { width: 100%; height: 80px; }
.__perf_probe .card { padding: 15px; }
"""
    cards = []
    for i in range(72):
        pts = " ".join(f"{x * 10},{80 - rng.randint(5, 75)}" for x in range(30))
        kind = i % 4
        if kind == 0:
            inner = (f'<div class="kpi">{rng.randint(100, 99999):,}</div><span class="delta {rng.choice(["up", "down"])}">'
                     f'{rng.uniform(-20, 20):+.1f}%</span><svg viewBox="0 0 290 80" preserveAspectRatio="none">'
                     f'<polyline points="{pts}" fill="none" stroke="#6c8cff" stroke-width="2"/></svg>')
        elif kind == 1:
            inner = "".join(f'<div class="row"><span class="avatar"></span><span style="flex:1">{html.escape(words(2).title())}</span>'
                            f"<b>{rng.randint(1, 999)}</b></div>" for _ in range(5))
        elif kind == 2:
            inner = "".join(f'<div>{html.escape(words(1).title())}</div><div class="bar"><i style="width:{rng.randint(5, 100)}%"></i></div>'
                            for _ in range(5))
        else:
            bars = "".join(f'<rect x="{x * 14}" y="{80 - (h := rng.randint(5, 78))}" width="10" height="{h}" rx="2" fill="hsl({220 + x * 4},70%,65%)"/>'
                           for x in range(20))
            inner = f'<svg viewBox="0 0 280 80">{bars}</svg><p style="margin:0;color:var(--muted)">{html.escape(sentence())}</p>'
        wide = " wide" if i % 11 == 0 else ""
        cards.append(f'<section class="card{wide}"><h3>{html.escape(words(2))}</h3>{inner}</section>')
    nav = "".join(f'<a href="#">{html.escape(words(1).title())}</a>' for _ in range(14))
    body = f'<header><b>Metrics</b><span>{html.escape(words(3))}</span></header><aside>{nav}</aside><main>{"".join(cards)}</main>'
    return PAGE.format(title="Dashboard", css=css, body=body)


def readme():
    css = """
html { font: 16px/1.5 -apple-system, "Segoe UI", sans-serif; color: #1f2328; }
body { max-width: 980px; margin: 0 auto; padding: 32px 45px; }
h1, h2 { border-bottom: 1px solid #d1d9e0; padding-bottom: .3em; } code { background: #eff1f3; padding: .2em .4em; border-radius: 6px; font-size: 85%; }
pre { background: #f6f8fa; padding: 16px; overflow: auto; border-radius: 6px; } pre code { background: none; padding: 0; }
a { color: #0969da; } table { border-collapse: collapse; } td, th { border: 1px solid #d1d9e0; padding: 6px 13px; }
li + li { margin-top: .25em; }
"""
    body = markdown.markdown(README, extensions=["tables", "fenced_code"])
    return PAGE.format(title="Servo WPT experiments", css=css, body=body)


def landing():
    css = """
:root { --brand: #5b4dff; --ink: #14122b; --soft: #f4f3ff; --r: 16px; --shadow: 0 10px 30px -10px rgba(40,30,120,.35); }
* { box-sizing: border-box; } html { font: 17px/1.6 system-ui, sans-serif; color: var(--ink); }
body { margin: 0; }
nav { position: sticky; top: 0; z-index: 5; display: flex; gap: 24px; align-items: center; padding: 14px 6vw;
  background: rgba(255,255,255,.85); border-bottom: 1px solid #eee; }
nav .sp { flex: 1; } nav a { color: inherit; text-decoration: none; }
.btn { display: inline-block; padding: 10px 18px; border-radius: 999px; background: var(--brand); color: #fff !important;
  box-shadow: var(--shadow); transition: transform .2s; } .btn:hover { transform: translateY(-2px); }
.hero { display: grid; grid-template-columns: 1.1fr 1fr; gap: 48px; align-items: center; padding: 80px 6vw;
  background: radial-gradient(1200px 400px at 10% -10%, #e5e1ff, transparent), linear-gradient(180deg, #fff, var(--soft)); }
.hero h1 { font-size: 52px; line-height: 1.1; margin: 0 0 16px; letter-spacing: -.02em; }
.hero img { width: 100%; height: auto; border-radius: var(--r); box-shadow: var(--shadow); transform: rotate(-2deg); }
.logos { display: flex; flex-wrap: wrap; justify-content: center; gap: 40px; padding: 32px 6vw; opacity: .6; filter: grayscale(1); }
.logos span { font: 700 22px/1 serif; }
.features { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; padding: 64px 6vw; }
.feature { padding: 24px; border-radius: var(--r); background: #fff; box-shadow: var(--shadow); position: relative; overflow: hidden; }
.feature::after { content: ""; position: absolute; inset: auto -40px -40px auto; width: 120px; height: 120px; border-radius: 50%;
  background: conic-gradient(from 90deg, var(--brand), #ff7ad9, var(--brand)); opacity: .15; }
.feature .icon { width: 44px; height: 44px; border-radius: 12px; background: linear-gradient(135deg, var(--brand), #ff7ad9); }
.split { display: flex; gap: 48px; align-items: center; padding: 64px 6vw; } .split:nth-of-type(even) { flex-direction: row-reverse; background: var(--soft); }
.split img { flex: 1 1 0; min-width: 0; border-radius: var(--r); object-fit: cover; aspect-ratio: 16 / 10; }
.split div { flex: 1 1 0; }
.pricing { display: flex; flex-wrap: wrap; gap: 24px; justify-content: center; padding: 64px 6vw; }
.plan { flex: 0 1 300px; border: 1px solid #e3e1f5; border-radius: var(--r); padding: 28px; }
.plan.pop { border: 2px solid var(--brand); transform: scale(1.04); box-shadow: var(--shadow); }
.plan ul { padding-left: 1.2em; } .price { font-size: 40px; font-weight: 800; }
.faq details { border-bottom: 1px solid #eee; padding: 12px 0; } .faq { padding: 32px 6vw; max-width: 900px; margin: auto; }
footer { display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 24px; padding: 48px 6vw; background: var(--ink); color: #bbb; }
footer a { display: block; color: #ddd; text-decoration: none; font-size: 14px; }
@media (max-width: 800px) { .hero, .features { grid-template-columns: 1fr; } .split { flex-direction: column !important; } }
.__perf_probe .feature { padding: 23px; }
"""
    b = [f'<nav><b>Acme</b><span class="sp"></span>' + "".join(f'<a href="#">{w.title()}</a>' for w in words(5).split()) +
         '<a class="btn" href="#">Get started</a></nav>']
    b.append(f'<section class="hero"><div><h1>{html.escape(words(5).title())}</h1><p>{html.escape(sentence() + " " + sentence())}</p>'
             f'<a class="btn" href="#">Start free trial</a></div><img src="{svg_image(100, 640, 420)}" alt=""></section>')
    b.append('<div class="logos">' + "".join(f"<span>{w.title()}</span>" for w in words(10).split()) + "</div>")
    b.append('<section class="features">' + "".join(
        f'<div class="feature"><div class="icon"></div><h3>{html.escape(words(3).title())}</h3><p>{html.escape(sentence() + " " + sentence())}</p></div>'
        for _ in range(12)) + "</section>")
    for i in range(8):
        b.append(f'<section class="split"><img src="{svg_image(200 + i, 640, 400)}" alt=""><div><h2>{html.escape(words(4).title())}</h2>'
                 f"{paragraph(False)}{paragraph(False)}<a class=btn href=#>Learn more</a></div></section>")
    b.append('<section class="pricing">' + "".join(
        f'<div class="plan{" pop" if i == 1 else ""}"><h3>{html.escape(words(1).title())}</h3><div class="price">${i * 20 + 9}</div><ul>' +
        "".join(f"<li>{html.escape(words(4))}</li>" for _ in range(6)) + '</ul><a class="btn" href="#">Choose</a></div>'
        for i in range(3)) + "</section>")
    b.append('<section class="faq">' + "".join(
        f"<details{' open' if i < 3 else ''}><summary>{html.escape(sentence())}</summary>{paragraph(False)}</details>" for i in range(14)) + "</section>")
    b.append("<footer>" + "".join("<div><b>" + html.escape(words(1).title()) + "</b>" + "".join(f'<a href="#">{html.escape(words(2))}</a>' for _ in range(6)) + "</div>"
                                  for _ in range(5)) + "</footer>")
    return PAGE.format(title="Acme - landing", css=css, body="".join(b))


def forms():
    css = """
html { font: 14px/1.4 sans-serif; } body { margin: 16px; } form { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px 16px; }
fieldset { border: 1px solid #ccc; border-radius: 6px; } label { display: flex; flex-direction: column; gap: 2px; }
.__perf_probe form { gap: 9px 16px; }
"""
    items = []
    types = ["text", "email", "number", "date", "checkbox", "radio", "range", "color", "password", "search", "tel", "url"]
    for i in range(480):
        t = types[i % len(types)]
        k = i % 16
        if k == 13:
            items.append(f'<label>{html.escape(words(2))}<select>' + "".join(f"<option>{html.escape(words(2))}</option>" for _ in range(12)) + "</select></label>")
        elif k == 14:
            items.append(f"<label>{html.escape(words(2))}<textarea rows=2>{html.escape(sentence())}</textarea></label>")
        elif k == 15:
            items.append(f"<button type=button>{html.escape(words(2))}</button>")
        else:
            items.append(f'<label>{html.escape(words(2))}<input type="{t}" value="{"" if t in ("checkbox", "radio", "color", "range", "date") else html.escape(words(1))}"></label>')
    return PAGE.format(title="Forms", css=css, body="<form>" + "".join(items) + "</form>")


def intl():
    css = """html { font: 16px/1.7 sans-serif; } body { margin: 24px; max-width: 900px; } p { margin: 0 0 12px; }
[dir=rtl] { text-align: right; } .__perf_probe p { margin: 0 0 11px; }"""
    latin = [sentence() for _ in range(40)]
    cjk = "汉字测试布局引擎排版中文日本語の文章を表示するための長い段落です한국어텍스트레이아웃"
    arabic = "هذا نص عربي طويل لاختبار تخطيط النص ثنائي الاتجاه في محرك المتصفح "
    hindi = "यह ब्राउज़र इंजन में पाठ लेआउट का परीक्षण करने के लिए हिंदी पाठ है "
    emoji = "🚀🧪📐🖌️✨🧭"
    paras = []
    for i in range(400):
        k = i % 5
        if k == 0:
            paras.append(f"<p>{html.escape(' '.join(rng.sample(latin, 5)))}</p>")
        elif k == 1:
            paras.append("<p lang=zh>" + "".join(rng.choice(cjk) for _ in range(300)) + "</p>")
        elif k == 2:
            paras.append(f'<p dir=rtl lang=ar>{arabic * 6} <b>{html.escape(words(3))}</b> {arabic * 3}</p>')
        elif k == 3:
            paras.append(f"<p lang=hi>{hindi * 6}</p>")
        else:
            paras.append(f"<p>{html.escape(sentence())} {emoji} {html.escape(sentence())} <i>{html.escape(words(5))}</i> {emoji * 2}</p>")
    return PAGE.format(title="International text", css=css, body="".join(paras))


for name, fn in [("article", article), ("table", table), ("dashboard", dashboard), ("readme", readme),
                 ("landing", landing), ("forms", forms), ("intl", intl)]:
    (OUT / f"{name}.html").write_text(fn())
    print(name, (OUT / f"{name}.html").stat().st_size)
