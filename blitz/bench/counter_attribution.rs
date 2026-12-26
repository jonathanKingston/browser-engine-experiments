//! Bounded diagnostic, run unchanged on the pin and both composed variants.
//! The largest vulnerable representation here is 66,000 bytes.

use blitz_dom::{DocumentConfig, node::Marker};
use blitz_html::HtmlDocument;

fn main() {
    let symbol = "x".repeat(66);
    let html = format!(
        "<!doctype html><style>
        @counter-style bounded {{ system: extends decimal; pad: 1000 '{symbol}'; suffix: '' }}
        #anonymous {{ list-style-type: symbols(symbolic '{symbol}') }}
        #author {{ list-style-type: bounded }}
        #generated {{ counter-reset: n 1 }}
        #generated::before {{ content: counter(n, bounded) }}
        </style><ol start=1000><li id=anonymous>x</li></ol>
        <ol><li id=author>x</li></ol><div id=generated></div>"
    );
    let mut doc = HtmlDocument::from_html(&html, DocumentConfig::default());
    doc.resolve_at_time_origin();
    for name in ["anonymous", "author"] {
        let id = doc.query_selector(&format!("#{name}")).unwrap().unwrap();
        let item = doc.get_node(id).unwrap().element_data().unwrap();
        #[allow(unreachable_patterns)] // The original pin has no image marker variant.
        let text = match &item.list_item_data.as_ref().unwrap().marker {
            Marker::String(text) => text.clone(),
            Marker::Char(ch) => ch.to_string(),
            _ => panic!("expected text marker"),
        };
        println!(
            "{name}: bytes={} prefix={:?}",
            text.len(),
            text.chars().take(12).collect::<String>()
        );
        assert!(text.len() < 100_000);
    }
    let id = doc.query_selector("#generated").unwrap().unwrap();
    let text = doc
        .get_node(id)
        .unwrap()
        .before()
        .map(|before| doc.get_node(before).unwrap().text_content())
        .unwrap_or_default();
    println!(
        "generated: bytes={} prefix={:?}",
        text.len(),
        text.chars().take(12).collect::<String>()
    );
    assert!(text.len() < 100_000);
}
