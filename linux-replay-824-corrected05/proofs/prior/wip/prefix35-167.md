# Prefix35 versus private #167

**Two integration items remain: one SVG import-context conflict and one cleanly applying embedded-image change that misses the kit's new object-loading path.** No duplicated fix was found between the examined 35-stage kit and #167 stages 824–836. Keep #167 excluded from the frozen #177/35-stage projection until those items are handled and the combined source is validated. This review does not alter the current queue.

The compared private head is `7d79a3d06a5549da135e81b657319aeea470a7b5`, read from the specified isolated `handoff.git`. The kit is `.runs/swarm/port823/corrected03/prep/linux-replay-823-corrected03/manifest.json`, using its **formatted** profile and its explicitly recorded payload overrides. All seven recorded base component trees match #167's stage-823 base. All 37 kit payload hashes match the manifest.

The kit's formatted endpoint is Servo `500af3712709418b531412531aabb6efe962afd8`, Stylo `a9bdec360367cbc33569bf4ede427f6a19fb8bd5`, and usvg `23d6e0ecc93bb08c5a131668ce4ebfc27190e676`. Read-only, in-memory application of #167's hunks in their recorded order found **63 exact preimages out of 64**. The single failing-context hunk was recorded and skipped, so this is not a successful complete replay or a compile result. [prefix35-167.json](prefix35-167.json) records each stage, path, hunk, payload hash and source identity.

No ref scan, build, browser, WPT run, source/index/queue edit, publication, or change to either proposal occurred. Only this report and its evidence file were written.

## Embedded-image request URL needs a second initialization path

#167 stage 833, `embedurl`, adds `EmbeddedImage::request_url`, assigns the original request URL in `EmbeddedImageElement::update_image`, and uses it in `finish_image`:

```rust
let url = state.request_url.borrow().clone().unwrap_or(final_url);
```

The kit's `objectchild` adds `EmbeddedImageContext<HTMLObjectElement>::from_object_response` in the **same** `components/script/dom/html/embedded_content/embedded_image.rs` file. Raster objects now arrive through `ObjectRequest::process_response` in `htmlobjectelement.rs`; their connection and data/type mutation hooks queue representation selection instead of calling `update_image`.

The new object path therefore bypasses #167's only assignment to `request_url`. A fresh object's value stays `None`, so `finish_image` falls back to the redirected `final_url`. The two patches apply without a textual conflict, but #167's original-request-URL behavior is not extended to the kit's replacement object path.

The source already carries the required original URL:

* Kit `servo/acid3-local/objectchild.patch:1713` calls `EmbeddedImageContext::from_object_response(cx, &object, self.url.clone())`.
* The helper at `objectchild.patch:373` accepts that `ServoUrl` and uses it only for `LoadType::Image(url)`.
* #167 `servo/patches/0833-embedurl.patch` adds the field, the `update_image` assignment and the `finish_image` fallback, but does not know about that later helper.

When composing the candidates, initialize the added field in `from_object_response` from the supplied original URL before it is moved into the blocker, using the same `safe_borrow_mut(cx.no_gc())` convention. For example, the narrow added assignment would be:

```rust
*state.request_url.safe_borrow_mut(cx.no_gc()) = Some(url.clone());
```

This is a documented integration obligation, not an applied patch. Final response URLs still serve separate purposes in cache lookup and child-document navigation; the missing assignment concerns the image state's original-request bookkeeping. `objectdocs` supplies object window/document accessors and is not a duplicate of this image behavior.

## SVG conflict is adjacent imports, not competing behavior

#167 stage 834, `svgnesteduse`, changes the `html5ever` import in `components/script/dom/svg/svgsvgelement.rs` to add `QualName`. Its first hunk includes the old `layout_api` import as following context. Kit `objectsize` has already added `SVGIntrinsicSize` to that following import, so the full preimage no longer matches. In the opposite order, the `objectsize` import hunk includes the old `html5ever` line as preceding context, so it needs the same combined resolution.

Retain both additions:

```rust
use html5ever::{LocalName, Prefix, QualName, local_name, ns};
use layout_api::{BoxAreaType, SVGElementData, SVGIntrinsicSize};
```

All six remaining `svgnesteduse` hunks have exact preimages after the kit. Their behavior is distinct:

| Change | Purpose | Relationship |
| --- | --- | --- |
| Kit `objectchild` / `objectdocs` | Select image versus embedded document, manage the child navigable and fallback, expose accessible object documents/windows | No replacement in #167. Preserve the corrected shared-HTMLElement `content_document()` calls. |
| Kit `objectsize` | Compute SVG natural dimensions and send updates from the child document to its object container | Shares the SVG source file and import context only. |
| Kit `svgobjectbox` | Size the object SVG root's border box from the negotiated embedding viewport, without replacing descendant computed lengths | Separate layout/style/data changes; no duplicated nested-use behavior. |
| #167 `svgnesteduse` | Expand nested referenced SVG content into a collected `defs` subtree, deduplicate referenced nodes, and detect referenced text | Distinct serialization/reference work. Keep alongside intrinsic-size and viewport behavior after the import resolution. |
| #167 `svgshapetransform` | Preserve transforms on shapes without path geometry and defer geometry-relative transform boxes appropriately | Changes usvg `parser/converter.rs`; the kit's only usvg change, `filtercss`, changes `parser/filter.rs`. No direct hunk conflict or duplicate fix. |

## Other stages in the bounded check

| #167 stage | Check against the 35-stage kit |
| --- | --- |
| 824 `attrborrow` | Separate attribute-value borrow lifetime changes; all three hunks match. |
| 825 `openorigin` | Shares `windowproxy.rs` with `objectchild`, but updates `window.open` load-origin attribution. The kit updates child-window lookup and removes an obsolete iframe import. Both hunks match. |
| 826 `timelineorigin` | Shares `document.rs` with several kit changes; changes timeline sampling to the performance time origin. Both hunks match and are separate from embedding/size/navigation-container methods. |
| 827 `counterremove` | Shares `document.rs` and shared layout API files with the kit, but records counter-affecting style removal and requests counter rebuilding. Its import, trait and method hunks match. |
| 828 `clampbreak` / 829 `ellipsisdirection` | Inline clamp/bidi paths are separate from the kit's column and flex fragmentation paths. All hunks match. |
| 830 `shadowthreads` / 831 `shadowbounds` | Canvas backend/shadow changes; no shared kit source paths. All hunks match. |
| 832 `traversefallback` | Navigation traversal fallback path; no shared kit source path. Hunk matches. |
| 835 `pseudosiblings` | Selector context/matching/stylist changes; kit Stylo changes concern media features, filter values and the class preference. All hunks match. |

Matching hunks establish only textual compatibility in the examined order. They do not establish runtime equivalence or freedom from regressions. #167's recorded WPT pair belongs to its own source endpoint, not this prospective combination, so it cannot be carried over as validation or counted again as new gains.

For any later combined candidate, preserve the original WPT files and expectations. Batch the existing object/embedded-image redirect and replacement controls with object document access, SVG intrinsic-size mutation, object viewport, nested-use/text and shape-transform controls on immutable parent/candidate builds. Keep the two-line corrected `objectchild` calls and the original source attribution. The present #177 kit remains frozen and this report introduces no new queue dependency.
