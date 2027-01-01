//! Counter representations fall back before expanding more than 64 KiB.
//! Keep baseline inputs bounded: no case generates more than 128 KiB per counter.
//! <https://drafts.csswg.org/css-counter-styles-3/#generate-a-counter>

use anyrender::render_to_buffer;
use anyrender_vello_cpu::VelloCpuImageRenderer;
use blitz_dom::{DocumentConfig, NodeId, node::Marker, qual_name};
use blitz_html::{HtmlDocument, HtmlProvider};
use blitz_paint::paint_scene;
use blitz_traits::shell::{ColorScheme, Viewport};
use std::sync::Arc;

const BASE_STYLE: &str = r#"
    body { margin: 0; background: white; color: black; font: 12px monospace }
    #generated, li { white-space: pre; height: 18px }
    ol { margin: 0; padding-left: 48px }
    #inside { list-style-position: inside }
    #outside { list-style-position: outside }
    li { list-style-type: budget }
    #generated::before { content: counter(n, budget) }
"#;

fn rule(descriptors: &str) -> String {
    format!(
        "@counter-style budget {{ prefix: '['; suffix: ']'; fallback: lower-alpha; {descriptors} }}"
    )
}

fn html(descriptors: &str, value: i32) -> String {
    // Stylo reserves a literal i32::MIN counter value. Reach it through a
    // valid decrement so the renderer's full signed range is exercised.
    let counter = if value == i32::MIN {
        "counter-reset: n -2147483647; counter-increment: n -1".into()
    } else {
        format!("counter-reset: n {value}")
    };
    format!(
        "<!doctype html><style>{BASE_STYLE}</style><style id=rules>{}</style>\
         <div id=generated style='{counter}'></div>\
         <ol><li id=inside value='{value}'>item</li></ol>\
         <ol><li id=outside value='{value}'>item</li></ol>",
        rule(descriptors)
    )
}

fn make_doc(descriptors: &str, value: i32) -> HtmlDocument {
    load(&html(descriptors, value))
}

fn load(html: &str) -> HtmlDocument {
    let mut doc = HtmlDocument::from_html(
        html,
        DocumentConfig {
            viewport: Some(Viewport::new(320, 100, 1.0, ColorScheme::Light)),
            html_parser_provider: Some(Arc::new(HtmlProvider)),
            incremental: Some(true),
            ..Default::default()
        },
    );
    doc.resolve_at_time_origin();
    doc
}

fn id(doc: &HtmlDocument, selector: &str) -> NodeId {
    doc.query_selector(selector).unwrap().unwrap()
}

fn generated(doc: &HtmlDocument) -> String {
    let host = doc.get_node(id(doc, "#generated")).unwrap();
    host.before()
        .map(|before| doc.get_node(before).unwrap().text_content())
        .unwrap_or_default()
}

fn marker(doc: &HtmlDocument, selector: &str) -> String {
    let node = doc.get_node(id(doc, selector)).unwrap();
    let item = node
        .element_data()
        .unwrap()
        .list_item_data
        .as_ref()
        .unwrap();
    match &item.marker {
        Marker::String(text) => text.clone(),
        Marker::Char(ch) => ch.to_string(),
        Marker::Image(_) => panic!("expected a text marker"),
    }
}

fn assert_text(actual: &str, expected: &str, context: &str) {
    // Avoid printing a large representation when a baseline assertion fails.
    assert!(
        actual == expected,
        "{context}: expected {} bytes, got {} bytes (prefix {:?})",
        expected.len(),
        actual.len(),
        actual.chars().take(16).collect::<String>()
    );
}

fn assert_representation(doc: &HtmlDocument, expected: &str) {
    assert_text(&generated(doc), expected, "counter() representation");
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(doc, selector), &format!("[{expected}]"), selector);
    }
}

// The active series drops author affixes on its pre-existing fallback paths.
// Keep those controls distinct from the newly introduced byte-limit fallback.
fn check_legacy_fallback(descriptors: &str, value: i32, expected: &str) {
    let doc = make_doc(descriptors, value);
    assert_text(&generated(&doc), expected, "legacy counter() fallback");
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(&doc, selector), &format!("{expected}. "), selector);
    }
}

fn check(descriptors: &str, value: i32, expected: &str) {
    assert_representation(&make_doc(descriptors, value), expected);
}

#[test]
fn ordinary_algorithms_keep_their_representations_and_marker_affixes() {
    for (descriptors, value, expected) in [
        ("system: cyclic; symbols: 'a' 'b';", -1, "a"),
        ("system: fixed -2; symbols: 'a' 'b';", -1, "b"),
        ("system: symbolic; symbols: 'a' 'b';", 3, "aa"),
        ("system: alphabetic; symbols: 'a' 'b';", 3, "aa"),
        ("system: numeric; symbols: 'a' 'b';", 5, "bab"),
        (
            "system: additive; additive-symbols: 5 'v', 1 'i';",
            7,
            "vii",
        ),
        ("system: extends lower-alpha; pad: 3 'x';", 2, "xxb"),
    ] {
        check(descriptors, value, expected);
    }
}

#[test]
fn empty_symbols_and_padding_remain_empty() {
    check("system: cyclic; symbols: '';", 1, "");
    check("system: symbolic; symbols: '';", 1000, "");
    check("system: additive; additive-symbols: 1 '';", 1000, "");
    check("system: extends decimal; pad: 1000 '';", 1, "1");
}

#[test]
fn sixty_unicode_codepoints_are_supported() {
    let symbol = "😀".repeat(60);
    check(&format!("system: cyclic; symbols: '{symbol}';"), 1, &symbol);
}

#[test]
fn cyclic_oversize_uses_configured_fallback() {
    let symbol = "x".repeat(65537);
    check(&format!("system: cyclic; symbols: '{symbol}';"), 3, "c");
}

#[test]
fn fixed_oversize_uses_configured_fallback() {
    let symbol = "x".repeat(65537);
    check(&format!("system: fixed 3; symbols: '{symbol}';"), 3, "c");
}

#[test]
fn symbolic_oversize_uses_configured_fallback() {
    let symbol = "x".repeat(512);
    check(
        &format!("system: symbolic; symbols: '{symbol}';"),
        129,
        "dy",
    );
}

#[test]
fn alphabetic_oversize_discards_partial_output() {
    let symbol = "x".repeat(32769);
    check(
        &format!("system: alphabetic; symbols: '{symbol}' 'y';"),
        3,
        "c",
    );
}

#[test]
fn numeric_oversize_discards_partial_output() {
    let symbol = "x".repeat(32769);
    check(
        &format!("system: numeric; symbols: '{symbol}' '{symbol}';"),
        2,
        "b",
    );
}

#[test]
fn additive_terms_share_one_byte_budget() {
    for (size, expected) in [(32768, None), (32769, Some("c"))] {
        let a = "x".repeat(size);
        let b = "y".repeat(size);
        let representation = expected
            .map(str::to_owned)
            .unwrap_or_else(|| format!("{a}{b}"));
        check(
            &format!("system: additive; additive-symbols: 2 '{a}', 1 '{b}';"),
            3,
            &representation,
        );
    }
}

#[test]
fn additive_zero_symbol_obeys_the_byte_budget() {
    let symbol = "z".repeat(65537);
    check(
        &format!("system: additive; additive-symbols: 1 'x', 0 '{symbol}';"),
        0,
        "0",
    );
}

#[test]
fn padding_includes_the_existing_representation() {
    // `extends` inherits its suffix when the author has not supplied one.
    // A new byte-limit fallback must keep that resolved suffix as well.
    let pad = "x".repeat(65536);
    let source = html(
        &format!("system: extends hiragana; pad: 2 '{pad}'; fallback: decimal;"),
        1,
    )
    .replace("prefix: '['; suffix: ']'; ", "");
    let doc = load(&source);
    assert_text(&generated(&doc), "1", "extended style byte fallback");
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(&doc, selector), "1、", selector);
    }

    for size in [65535, 65536] {
        let symbol = "x".repeat(size);
        let expected = if size == 65535 {
            format!("{symbol}1")
        } else {
            "a".into()
        };
        check(
            &format!("system: extends decimal; pad: 2 '{symbol}';"),
            1,
            &expected,
        );
    }
}

#[test]
fn exact_byte_boundaries_preserve_complete_utf8_symbols() {
    for symbol in ["x".repeat(65536), "😀".repeat(16384)] {
        check(&format!("system: cyclic; symbols: '{symbol}';"), 1, &symbol);
    }
    let symbol = "😀".repeat(16385);
    check(&format!("system: cyclic; symbols: '{symbol}';"), 1, "a");
    let pad = "😀".repeat(16383);
    check(
        &format!("system: numeric; symbols: '😀' '1'; pad: 2 '{pad}';"),
        0,
        &"😀".repeat(16384),
    );
}

#[test]
fn integer_extremes_do_not_overflow_or_expand_without_bound() {
    check(
        "system: numeric; symbols: '0' '1';",
        i32::MIN,
        &format!("-1{}", "0".repeat(31)),
    );
    check(
        "system: numeric; symbols: '0' '1';",
        i32::MAX,
        &"1".repeat(31),
    );
    check("system: fixed -2147483648; symbols: 'x';", i32::MIN, "x");
    check_legacy_fallback(
        "system: fixed 2147483647; symbols: 'x';",
        i32::MIN,
        "-2147483648",
    );
    check_legacy_fallback("system: extends decimal; pad: 2147483647 'x';", 1, "a");
    check("system: symbolic; symbols: 'x';", i32::MAX, "2147483647");
}

fn pixels(doc: &mut HtmlDocument) -> Vec<u8> {
    render_to_buffer::<VelloCpuImageRenderer, _>(
        |scene| paint_scene(scene, doc, 1.0, 320, 100, 0, 0),
        320,
        100,
    )
}

fn assert_fresh(doc: &mut HtmlDocument, descriptors: &str, value: i32, expected: &str) {
    let mut fresh = make_doc(descriptors, value);
    assert_representation(doc, expected);
    assert_representation(&fresh, expected);
    for selector in ["#generated", "#inside", "#outside"] {
        let actual = doc.get_node(id(doc, selector)).unwrap().final_layout();
        let expected = fresh.get_node(id(&fresh, selector)).unwrap().final_layout();
        assert_eq!(actual.location, expected.location, "{selector}: location");
        assert_eq!(actual.size, expected.size, "{selector}: size");
    }
    let actual = pixels(doc);
    let expected = pixels(&mut fresh);
    assert!(
        actual.iter().any(|&channel| channel != 255),
        "expected painted content"
    );
    assert!(actual == expected, "mutated and fresh CPU renders differ");
}

#[test]
fn counter_value_mutations_match_fresh_layout_and_paint() {
    let symbol = "x".repeat(512);
    let descriptors = format!("system: symbolic; symbols: '{symbol}';");
    let mut doc = make_doc(&descriptors, 1);
    assert_fresh(&mut doc, &descriptors, 1, &symbol);
    for (value, expected) in [
        (129, "dy".into()),
        (2, symbol.repeat(2)),
        (1, symbol.clone()),
    ] {
        let generated = id(&doc, "#generated");
        doc.mutate().set_attribute(
            generated,
            qual_name!("style"),
            &format!("counter-reset: n {value}"),
        );
        for selector in ["#inside", "#outside"] {
            let item = id(&doc, selector);
            doc.mutate()
                .set_attribute(item, qual_name!("value"), &value.to_string());
        }
        doc.resolve_at_time_origin();
        assert_fresh(&mut doc, &descriptors, value, &expected);
    }
}

#[test]
fn symbol_descriptor_mutations_match_fresh_layout_and_paint() {
    let mut doc = make_doc("system: symbolic; symbols: 'x';", 129);
    let owner = id(&doc, "#rules");
    for symbol in ["y".to_owned(), "x".repeat(512), "z".to_owned()] {
        doc.stylesheet_rule_set_counter_descriptor(owner, &[0], "symbols", &format!("'{symbol}'"))
            .unwrap();
        doc.resolve_at_time_origin();
        let descriptors = format!("system: symbolic; symbols: '{symbol}';");
        let expected = if symbol.len() > 1 {
            "dy".into()
        } else {
            symbol.repeat(129)
        };
        assert_fresh(&mut doc, &descriptors, 129, &expected);
    }
}

#[test]
fn pad_descriptor_mutations_match_fresh_layout_and_paint() {
    let mut doc = make_doc("system: extends decimal; pad: 2 'x';", 1);
    let owner = id(&doc, "#rules");
    for symbol in ["y".to_owned(), "x".repeat(65536), "z".to_owned()] {
        doc.stylesheet_rule_set_counter_descriptor(owner, &[0], "pad", &format!("2 '{symbol}'"))
            .unwrap();
        doc.resolve_at_time_origin();
        let descriptors = format!("system: extends decimal; pad: 2 '{symbol}';");
        let expected = if symbol.len() > 1 {
            "a".into()
        } else {
            format!("{symbol}1")
        };
        assert_fresh(&mut doc, &descriptors, 1, &expected);
    }
}

#[test]
fn replacing_counter_rule_text_matches_fresh_layout_and_paint() {
    let mut doc = make_doc("system: symbolic; symbols: 'x';", 129);
    let owner = id(&doc, "#rules");
    let text_node = doc.get_node(owner).unwrap().children[0];
    for symbol in ["y".to_owned(), "x".repeat(512), "z".to_owned()] {
        let descriptors = format!("system: symbolic; symbols: '{symbol}';");
        doc.mutate().set_node_text(text_node, &rule(&descriptors));
        doc.resolve_at_time_origin();
        let expected = if symbol.len() > 1 {
            "dy".into()
        } else {
            symbol.repeat(129)
        };
        assert_fresh(&mut doc, &descriptors, 129, &expected);
    }
}

fn check_anonymous(algorithm: &str, symbols: &str, value: i32, expected: &str) {
    let counter_style = format!("symbols({algorithm} {symbols})");
    let css = BASE_STYLE.replace("budget", &counter_style);
    let doc = load(&format!(
        "<!doctype html><style>{css} \
         #generated::before {{ content: 'BEGIN ' counter(n, {counter_style}) ' END' }}\
         </style><div id=generated style='counter-reset: n {value}'></div>\
         <ol><li id=inside value='{value}'>item</li></ol>\
         <ol><li id=outside value='{value}'>item</li></ol>"
    ));
    assert_text(
        &generated(&doc),
        &format!("BEGIN {expected} END"),
        algorithm,
    );
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(&doc, selector), &format!("{expected} "), algorithm);
    }
}

#[test]
fn anonymous_symbols_preserve_ordinary_output() {
    for (algorithm, value, expected) in [
        ("cyclic", 3, "a"),
        ("fixed", 2, "b"),
        ("symbolic", 3, "aa"),
        ("alphabetic", 3, "aa"),
        ("numeric", 2, "ba"),
    ] {
        check_anonymous(algorithm, "'a' 'b'", value, expected);
    }
}

#[test]
fn anonymous_symbols_fall_back_without_leaving_partial_generated_content() {
    for (algorithm, size, value) in [
        ("cyclic", 65537, 1),
        ("fixed", 65537, 1),
        ("symbolic", 512, 257),
        ("alphabetic", 32769, 3),
        ("numeric", 32769, 2),
    ] {
        let symbol = "x".repeat(size);
        check_anonymous(
            algorithm,
            &format!("'{symbol}' '{symbol}'"),
            value,
            &value.to_string(),
        );
    }
}

#[test]
fn unused_symbols_and_zero_padding_do_not_spend_the_budget() {
    let unused = "x".repeat(65537);
    for algorithm in ["cyclic", "fixed", "numeric"] {
        let value = if algorithm == "numeric" { 0 } else { 1 };
        check(
            &format!("system: {algorithm}; symbols: 'a' '{unused}';"),
            value,
            "a",
        );
    }
    check(
        &format!("system: extends decimal; pad: 0 '{unused}';"),
        1,
        "1",
    );
}

#[test]
fn separate_counter_representations_have_separate_budgets() {
    let symbol = "x".repeat(32768);
    let source = html(&format!("system: cyclic; symbols: '{symbol}';"), 1).replace(
        "content: counter(n, budget)",
        "content: counter(n, budget) counter(n, budget) counter(n, budget)",
    );
    let doc = load(&source);
    assert_text(
        &generated(&doc),
        &symbol.repeat(3),
        "three counter() values",
    );
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(&doc, selector), &format!("[{symbol}]"), selector);
    }
}

#[test]
fn author_affixes_are_outside_the_representation_budget() {
    let prefix = "p".repeat(65536);
    let doc = make_doc(
        &format!("system: cyclic; symbols: 'x'; prefix: '{prefix}';"),
        1,
    );
    assert_text(&generated(&doc), "x", "counter() excludes author affixes");
    for selector in ["#inside", "#outside"] {
        assert_text(&marker(&doc, selector), &format!("{prefix}x]"), selector);
    }
}

#[test]
fn marker_only_mutations_match_fresh_layout_and_paint() {
    // No generated counter text: marker invalidation must work independently
    // of the generated-content counter walk.
    let symbol = "x".repeat(512);
    let descriptors = format!("system: symbolic; symbols: '{symbol}';");
    let source = |value: i32| {
        format!(
            "<!doctype html><style>{BASE_STYLE}{}</style>\
         <ol><li id=inside value='{value}'>item</li></ol>\
         <ol><li id=outside value='{value}'>item</li></ol>",
            rule(&descriptors)
        )
    };
    let mut doc = load(&source(1));
    for (value, expected) in [
        (129, "dy".into()),
        (2, symbol.repeat(2)),
        (1, symbol.clone()),
    ] {
        for selector in ["#inside", "#outside"] {
            let item = id(&doc, selector);
            doc.mutate()
                .set_attribute(item, qual_name!("value"), &value.to_string());
        }
        doc.resolve_at_time_origin();
        let mut fresh = load(&source(value));
        for selector in ["#inside", "#outside"] {
            assert_text(&marker(&doc, selector), &format!("[{expected}]"), selector);
            assert_text(&marker(&doc, selector), &marker(&fresh, selector), selector);
            let actual = doc.get_node(id(&doc, selector)).unwrap().final_layout();
            let expected = fresh.get_node(id(&fresh, selector)).unwrap().final_layout();
            assert_eq!(actual.location, expected.location);
            assert_eq!(actual.size, expected.size);
        }
        assert!(
            pixels(&mut doc) == pixels(&mut fresh),
            "marker-only renders differ"
        );
    }
}
