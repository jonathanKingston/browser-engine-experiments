# Read-only text-paint review, 29 December 2026

No candidate source or replay edits and no native jobs were performed for this
review. The queued candidate was `work/direct-candidate.rs` at review time.

## Concrete representation mismatch to reproduce

`TextInputs.children: Vec<String>` does not distinguish Text and CDATASection.
CDATASection inherits Text, so the current `downcast::<Text>()` accepts it.

- Actual type import: `crate::dom::cdatasection::CDATASection`, used already by
  document and characterdata implementations.
- Source implementation: `components/script/dom/characterdata/cdatasection.rs`,
  with `#[dom_struct] pub(crate) struct CDATASection { text: Text }`.
- The equivalent discriminant is
  `NodeTypeId::CharacterData(CharacterDataTypeId::Text(TextTypeId::CDATASection))`.
- `Document::CreateCDATASection` in
  `components/script/dom/document/document.rs:10224` rejects `]]>` at creation
  and rejects an HTML owner document. Create an empty one in an XML document.
- `CharacterData::SetData` in
  `components/script/dom/characterdata/characterdata.rs:152` accepts the string
  directly without this delimiter check; adoption into the HTML document is
  then possible through replaceChildren.
- `XmlSerializer::serialize_character_data` in
  `components/script/dom/xml/xmlserialization.rs:197` writes a CDATA node as
  `<![CDATA[` + raw data + `]]>`. Its ordinary Text arm at line 203 calls
  `push_escaped`, which escapes `>` as `&gt;`.
- usvg `crates/usvg/src/parser/mod.rs:216` calls
  `roxmltree::Document::parse_with_options` and propagates a parsing error.

Therefore an ordinary Text whose data is `]]>` serializes safely. Replacing it
with a CDATA node containing the same data can hit the new retained key, yet a
fresh copy emits `<![CDATA[]]>]]>` and fails XML parsing. The unchanged-RGB branch
returns the prior paint directly; changed RGB can also reuse the prior plain
text tree through the helper. This is an incremental/fresh difference crossing
an existing serializer limitation, not a demonstrated native rendering result.
A plain XML parser accepted the escaped-Text form and rejected the CDATA form
during static validation. Browser confirmation remains necessary.

The gallery now includes valid Text→CDATA and invalid-terminator Text→CDATA
controls, with separate repro commands in its README. A conservative CDATA
bypass or type-discriminated child key avoids this representation crossing.
The parent owns any source fix and its remeasurement.

## Other reviewed paths

No further concrete blocker was found in the unchanged-RGB branch. Its retained
painting need not be recolorable when its effective color is unchanged: intrinsic
color glyphs, decorations and other complex retained paths do not change from
an outer placement update. Other style changes, raw attributes/child text,
selection, animation, viewport, resource IDs and font eviction still guard it.
The byte-color conversion agrees with the existing serializer's legacy-sRGB
round/clamp path (`drawnstyle::absolute_color` → `AbsoluteColor::to_css` →
cssparser `clamp_unit_f32`). Changed RGB additionally validates all parsed,
layouted and flattened fill representations and rejects intrinsic glyph groups.

The raw snapshot adds linear work on initial layout and after an early-cache
miss: copy each text string, copy each retained attribute string, and allocate
the two vectors. For the current simple benchmark label with one nonempty text
child and nonempty x/y attributes, the source adds five heap allocations before
the old clone/serialize/parse path (two vectors and three strings), excluding
allocator details and atom refcounts. Thus the 1000-label first paint adds at
least 5000 allocation operations under that fixture shape; no timing or byte
size was measured. Large unused data attributes are copied too. Nested tspans
can allocate the preceding plain-text prefix before returning ineligible.

Unchanged early-cache hits do not build this snapshot. Plain rectangles return
from the type test without allocations. Actual recolors reconstruct/compare
the key, then clone the retained text metadata while sharing outline paths;
their benefit is avoided document construction/parsing/shaping, not zero work.
First-load `svg-direct` measurements, changed-text controls and nested/rect
controls are needed to bound overhead. Do not infer those costs from the
historical serialization profile or from source inspection alone.
