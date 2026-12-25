# Popular sites in Servo and Safari

This check loads the 100 home pages of [`sites.txt`](../sites.txt) in Servo and in Safari's engine on one Mac, and compares the layout of every element. It asks where pages look or behave differently, which [the check against Chrome and Firefox](../results/sites.json) does not: that one counts pages that load and show their text.

12 pending patches came out of the first run, on 25 December 2026. Three more were dropped, because other pending patches do the same.

## Result

| 93 sites | Before | After |
| --- | ---: | ---: |
| Elements at the same place and size, mean of the sites | 80.6% | 86.8% |
| Sites with at least 95% of them | 40 | 50 |
| Sites whose page height is within 1% of Safari's | 76 | 81 |
| Pixels that differ, mean of the sites | 1.9% | 2.0% |

* **Before** is the series at `hyphensproperty` with the 29 pending patches that applied together that day. **After** adds 15 patches: the 12 below and the three that were dropped. It was not measured again with the patches that replace those.
* Every page that could be recorded now loads. Before, `edition.cnn.com` never fired `load`.
* Safari's engine loaded each page twice from the recording. It matches itself on 98.6% of the elements, so that is about the most to expect.
* The pixel count did not improve. TikTok accounts for the rise: its page varies between loads of either build.
* The biggest gains are craigslist (18% to 97%), nikkei (32% to 92%), Facebook Business (51% to 100%), Roblox (61% to 100%) and Agoda (62% to 99%).

Of the 100 sites, `mail.ru`, `dzen.ru`, `auto.drom.ru`, `emaktab.uz` and `hrms.indianrail.gov.in` did not answer from this network. Seven others answered with a 403 or 202 page, which was compared as it was. CNN and Etsy are not in the table. CNN has no layout from before, and Etsy's page for blocked visitors sometimes reloads before it can be measured. [All figures](../results/safari-sites.json) are saved for each site.

## Using the pages

* **Typing.** A script opened the first menu of each page and put text in the first text field with `execCommand("insertText")`. The text was missing on about 45 sites, because the command did nothing in text fields. With a dropped patch that does what the pending `textfieldcommands` does, 51 of 52 fields hold the same text as in Safari. On the last one, Safari's page had moved focus to a consent dialog.
* **Menus.** Every menu that opened in one browser opened in the other.
* **Scrolling.** After scrolling to 1,500px, 81% of the elements match, from 87% before scrolling. The pages that drop have rotating content, or change their height in Safari as they scroll.
* **Changes from script.** [This page](../bench/site-gaps/relayout.html) changes controls and text, then compares them with a fresh layout. That is how `casechange` was found.

## The patches

| Patch | What differed |
| --- | --- |
| `fontascent`, `systemfont`, `localname`, `boldadvance`, `fonttracking`, `cjkfallback` | Fonts on a Mac: line heights, `system-ui`, `local()`, letter spacing, and the fonts for Chinese and Japanese |
| `rotatescale`, `wrapmincontent` | Elements with `rotate` and `scale`, and flex rows that wrap |
| `svgattributevar`, `svgredrawload` | Black icons, and pages with animated SVG that never finish loading |
| `linksizes`, `casechange` | `link.sizes`, and changes of `text-transform` |

A later patch, `quirkmargins`, drops the space above the first heading, paragraph or list of a page in quirks mode. Together with the 12 above it takes the error pages of uniqlo.com (67%) and sigizikesga.kemkes.go.id (0%) to 100%. The table above was measured without it.

The dropped ones made a drop-down as wide as its longest option, which the pending `selectwidestoption` does, let script type into text fields, which `textfieldcommands` does, and let checkboxes and radio buttons change size, which `checkablestretch` and `zerosizecheckbox` do.

## WPT pages lost

Each patch was tested on the pages near its change, before and after. All 12 were also tested together on 20,708 pages of CSS, DOM and MathML. One page is lost, and stays lost on repeats: `text-transform-upperlower-006`, where Servo now draws an extra combining dot as WebKit does.

Other pages changed in one run and not in the next. One at a time, at least three times each, all but one give the same results on both builds, or fail at times on both. The exception is `mo-lspace-rspace-with-positive-scriptlevel`, which failed in 4 of 21 runs with the patches and in none without. It measures two boxes without waiting for its web font, and fails when the font arrives between them. The first layout of a page takes equally long on both builds, 2.8ms.

## Still different

* lequipe.fr, `classroom.google.com`, `m.yahoo.co.jp` and `m.dcinside.com` match on less than 55% of their elements. We have not found the causes.
* `system-ui` lines with Chinese, Japanese or Korean text are 22px to 24px high at 16px, and 18px in Safari. Fallback fonts for kana and Korean don't follow the serifs of the text around them.
* In quirks mode, `<body>` fills the window. Safari takes the margin below its last child off that height, and Servo does not.
* `<meter>` and `<progress>` are 100px and 200px wide at any font size. [HTML](https://html.spec.whatwg.org/multipage/rendering.html#the-progress-element-2) and Safari use 5em and 10em. Buttons have less padding than Safari's, 2px at the top, 6px at the sides and 3px at the bottom.
* aternos.org, lichess.org, tgju.org and clarin.com give `::-webkit-scrollbar` a width. Servo has no such scroll bars, so their pages are wider.
* Servo loads some web fonts that a page declares but doesn't use, and starts fewer lazy images.
* `tools.usps.com` shows a check for automated browsers, and `remotedesktop.google.com` a page for unsupported ones. We left both alone.
* The pending patch `imagealttext` drops the declared size of an image that fails to load. Safari keeps it.

## What this does not show

* This is Safari's engine, not the Safari app. Safari only takes a proxy from the settings of the whole Mac, so a small program with a `WKWebView` stands in for it, with Safari's user agent. It uses the WebKit that Safari 27.0.1 uses.
* These are home pages, loaded once from a recording, without an account. Nothing was submitted and nothing was signed in to.
* The share of matching elements is not a share of visible faults. One early difference moves everything below it.

## Commands

It needs a Mac with Xcode's `swiftc`, `mitmdump`, and Python with Pillow. Recordings and screenshots are other people's work, so keep them in `.runs`.

```sh
python3 scripts/servo_safari.py --record .runs/safari
python3 scripts/servo_safari.py --fill .runs/safari --servo BINARY
python3 scripts/servo_safari.py --replay .runs/safari --servo BINARY --out .runs/pages --report .runs/run.json --repeat
python3 scripts/servo_safari.py --replay .runs/safari --servo BINARY --out .runs/used --report .runs/used.json \
    --act servo/bench/safari/use.js
```
