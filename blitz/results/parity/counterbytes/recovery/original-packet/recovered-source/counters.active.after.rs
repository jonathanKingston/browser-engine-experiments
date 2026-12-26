use std::collections::HashMap;
use std::fmt::Write as _;

use super::list::symbol_text;
use blitz_traits::node_id::NodeId;
use style::Atom;
use style::counter_style::{CounterStyle, Symbol, SymbolsType, System};
use style::data::ElementStyles;
use style::properties::ComputedValues;
use style::properties::style_structs::Counters as CountersStruct;
use style::values::computed::{Contain, Content, ContentItem, ContentVisibility};

use crate::document::DocumentFlags;
use crate::layout::damage::ALL_DAMAGE;
use crate::{BaseDocument, node::Marker};

const AFTER_PSEUDO_IDX: usize = 0;
const BEFORE_PSEUDO_IDX: usize = 1;

const LOWER_GREEK: [char; 24] = [
    'α', 'β', 'γ', 'δ', 'ε', 'ζ', 'η', 'θ', 'ι', 'κ', 'λ', 'μ', 'ν', 'ξ', 'ο', 'π', 'ρ', 'σ', 'τ',
    'υ', 'φ', 'χ', 'ψ', 'ω',
];

const MAX_SYMBOLIC_REPEATS: i32 = 1000;
/// Counter representations may use their fallback before exhausting memory.
/// <https://drafts.csswg.org/css-counter-styles-3/#generate-a-counter>
const MAX_COUNTER_BYTES: usize = 64 * 1024;

fn repeated_symbol_fits(text: &str, symbol: &str, count: usize) -> bool {
    text.len() <= MAX_COUNTER_BYTES
        && count <= MAX_SYMBOLIC_REPEATS as usize
        && symbol
            .len()
            .checked_mul(count)
            .is_some_and(|bytes| bytes <= MAX_COUNTER_BYTES.saturating_sub(text.len()))
}

fn append_counter_symbol(text: &mut String, symbol: &str, count: usize) -> Option<()> {
    if !repeated_symbol_fits(text, symbol, count) {
        return None;
    }
    for _ in 0..count {
        text.push_str(symbol);
    }
    Some(())
}

struct CounterEntry {
    value: i32,
    scope_id: usize,
}

#[derive(Default)]
pub(crate) struct CounterState {
    stacks: HashMap<Atom, Vec<CounterEntry>>,
    undo_log: Vec<Atom>,
    next_scope_id: usize,
}

impl CounterState {
    fn alloc_scope(&mut self) -> usize {
        self.next_scope_id += 1;
        self.next_scope_id
    }

    fn undo_mark(&self) -> usize {
        self.undo_log.len()
    }

    fn unwind(&mut self, mark: usize) {
        while self.undo_log.len() > mark {
            let name = self.undo_log.pop().unwrap();
            self.stacks.get_mut(&name).unwrap().pop();
        }
    }

    fn reset(&mut self, name: &Atom, value: i32, scope_id: usize) {
        let stack = self.stacks.entry(name.clone()).or_default();
        if let Some(top) = stack.last_mut().filter(|t| t.scope_id == scope_id) {
            top.value = value;
            return;
        }
        stack.push(CounterEntry { value, scope_id });
        self.undo_log.push(name.clone());
    }

    fn set(&mut self, name: &Atom, value: i32, scope_id: usize, min_scope: usize) {
        let stack = self.stacks.entry(name.clone()).or_default();
        if let Some(top) = stack.last_mut().filter(|e| e.scope_id >= min_scope) {
            top.value = value;
        } else {
            stack.push(CounterEntry { value, scope_id });
            self.undo_log.push(name.clone());
        }
    }

    fn increment(&mut self, name: &Atom, delta: i32, scope_id: usize, min_scope: usize) {
        let stack = self.stacks.entry(name.clone()).or_default();
        if let Some(top) = stack.last_mut().filter(|e| e.scope_id >= min_scope) {
            top.value = top.value.saturating_add(delta);
        } else {
            stack.push(CounterEntry {
                value: delta,
                scope_id,
            });
            self.undo_log.push(name.clone());
        }
    }

    fn apply_style(&mut self, counters: &CountersStruct, scope_id: usize, min_scope: usize) {
        for pair in counters.counter_reset.iter() {
            let value = if pair.is_reversed && pair.value == i32::MIN {
                0
            } else {
                pair.value
            };
            self.reset(&pair.name.0, value, scope_id);
        }
        for pair in counters.counter_set.iter() {
            self.set(&pair.name.0, pair.value, scope_id, min_scope);
        }
        for pair in counters.counter_increment.iter() {
            self.increment(&pair.name.0, pair.value, scope_id, min_scope);
        }
    }

    fn value(&self, name: &Atom) -> Option<i32> {
        self.stacks.get(name)?.last().map(|entry| entry.value)
    }

    fn values(&self, name: &Atom) -> Option<&[CounterEntry]> {
        let stack = self.stacks.get(name)?;
        (!stack.is_empty()).then_some(stack.as_slice())
    }
}

#[inline]
fn content_has_counters(content: &Content) -> bool {
    match content {
        Content::Items(item_data) => item_data.items[..item_data.alt_start]
            .iter()
            .any(|item| matches!(item, ContentItem::Counter(..) | ContentItem::Counters(..))),
        _ => false,
    }
}

#[inline]
fn style_uses_counters(style: &ComputedValues) -> bool {
    let counters = style.get_counters();
    !counters.counter_reset.is_empty()
        || !counters.counter_set.is_empty()
        || !counters.counter_increment.is_empty()
        || content_has_counters(&counters.content)
}

#[inline]
pub(crate) fn element_styles_use_counters(styles: &ElementStyles) -> bool {
    if styles
        .get_primary()
        .is_some_and(|style| style_uses_counters(style))
    {
        return true;
    }
    styles.pseudos.as_optional_array().is_some_and(|styles| {
        styles
            .iter()
            .flatten()
            .any(|style| style_uses_counters(style))
    })
}

pub(crate) fn evaluate_content_text(
    doc: &BaseDocument,
    style: &ComputedValues,
    counters: Option<&CounterState>,
) -> Option<String> {
    match &style.get_counters().content {
        Content::Items(item_data) => {
            let items = &item_data.items[..item_data.alt_start];
            let mut text = String::new();
            let mut has_content = false;
            for item in items {
                match item {
                    ContentItem::String(owned_str) => {
                        text.push_str(owned_str);
                        has_content = true;
                    }
                    ContentItem::Counter(name, counter_style) => {
                        let value = counters.and_then(|c| c.value(&name.0)).unwrap_or(0);
                        format_counter(doc, value, counter_style, &mut text);
                        has_content = true;
                    }
                    ContentItem::Counters(name, sep, counter_style) => {
                        if let Some(entries) = counters.and_then(|c| c.values(&name.0)) {
                            for (i, entry) in entries.iter().enumerate() {
                                if i > 0 {
                                    text.push_str(sep);
                                }
                                format_counter(doc, entry.value, counter_style, &mut text);
                            }
                        } else {
                            format_counter(doc, 0, counter_style, &mut text);
                        }
                        has_content = true;
                    }
                    _ => {}
                }
            }
            has_content.then_some(text)
        }
        _ => None,
    }
}

fn format_counter(doc: &BaseDocument, value: i32, style: &CounterStyle, out: &mut String) {
    match style {
        CounterStyle::None => {}
        CounterStyle::String(s) => out.push_str(s.as_ref()),
        CounterStyle::Name(name) => {
            if let Some(Marker::String(text)) = author_counter(doc, &name.0, value, false) {
                out.push_str(&text);
                return;
            }
            match name.0.as_ref() {
                "cjk-decimal" if value < 0 => {
                    // cjk-decimal has a non-negative range and falls back to decimal.
                    let _ = write!(out, "{value}");
                }
                "decimal" => {
                    let _ = write!(out, "{value}");
                }
                "decimal-leading-zero" => {
                    if value < 0 {
                        let abs = value.unsigned_abs();
                        if abs < 10 {
                            let _ = write!(out, "-0{abs}");
                        } else {
                            let _ = write!(out, "-{abs}");
                        }
                    } else if value < 10 {
                        let _ = write!(out, "0{value}");
                    } else {
                        let _ = write!(out, "{value}");
                    }
                }
                "lower-alpha" | "lower-latin" => format_ascii_alphabetic(value, b'a', out),
                "upper-alpha" | "upper-latin" => format_ascii_alphabetic(value, b'A', out),
                "lower-greek" => format_char_alphabetic(value, &LOWER_GREEK, out),
                "lower-roman" | "upper-roman" if value > 0 => {
                    let mut text = super::list::roman_marker(value as usize);
                    if &*name.0 == "upper-roman" {
                        text.make_ascii_uppercase();
                    }
                    out.push_str(text.trim_end_matches(". "));
                }
                "disc" => out.push('•'),
                "circle" => out.push('◦'),
                "square" => out.push('▪'),
                "disclosure-open" => out.push('▾'),
                "disclosure-closed" => out.push('▸'),
                name => {
                    if let Some(text) = kana(value, name) {
                        out.push_str(&text);
                    } else if let Some(text) =
                        super::list::decimal_marker(name, value.unsigned_abs() as usize)
                    {
                        if value < 0 {
                            out.push('-');
                        }
                        out.push_str(text.trim_end_matches(". ").trim_end_matches('、'));
                    } else {
                        let _ = write!(out, "{value}");
                    }
                }
            }
        }
        CounterStyle::Symbols { ty, symbols } => format_symbols(value, *ty, &symbols.0, out),
    }
}

fn format_ascii_alphabetic(value: i32, base: u8, out: &mut String) {
    if value <= 0 {
        let _ = write!(out, "{value}");
        return;
    }
    let mut n = value as u32;
    let mut buf = [0u8; 8];
    let mut len = 0;
    while n > 0 {
        n -= 1;
        buf[len] = base + (n % 26) as u8;
        len += 1;
        n /= 26;
    }
    for &byte in buf[..len].iter().rev() {
        out.push(byte as char);
    }
}

// CSS Counter Styles 3, predefined alphabetic systems. The marker suffix
// is not part of the representation returned by counter().
pub(super) fn kana(value: i32, name: &str) -> Option<String> {
    let alphabet: &[char] = match name {
        "hiragana" => &[
            'あ', 'い', 'う', 'え', 'お', 'か', 'き', 'く', 'け', 'こ', 'さ', 'し', 'す', 'せ',
            'そ', 'た', 'ち', 'つ', 'て', 'と', 'な', 'に', 'ぬ', 'ね', 'の', 'は', 'ひ', 'ふ',
            'へ', 'ほ', 'ま', 'み', 'む', 'め', 'も', 'や', 'ゆ', 'よ', 'ら', 'り', 'る', 'れ',
            'ろ', 'わ', 'ゐ', 'ゑ', 'を', 'ん',
        ],
        "katakana" => &[
            'ア', 'イ', 'ウ', 'エ', 'オ', 'カ', 'キ', 'ク', 'ケ', 'コ', 'サ', 'シ', 'ス', 'セ',
            'ソ', 'タ', 'チ', 'ツ', 'テ', 'ト', 'ナ', 'ニ', 'ヌ', 'ネ', 'ノ', 'ハ', 'ヒ', 'フ',
            'ヘ', 'ホ', 'マ', 'ミ', 'ム', 'メ', 'モ', 'ヤ', 'ユ', 'ヨ', 'ラ', 'リ', 'ル', 'レ',
            'ロ', 'ワ', 'ヰ', 'ヱ', 'ヲ', 'ン',
        ],
        "hiragana-iroha" => &[
            'い', 'ろ', 'は', 'に', 'ほ', 'へ', 'と', 'ち', 'り', 'ぬ', 'る', 'を', 'わ', 'か',
            'よ', 'た', 'れ', 'そ', 'つ', 'ね', 'な', 'ら', 'む', 'う', 'ゐ', 'の', 'お', 'く',
            'や', 'ま', 'け', 'ふ', 'こ', 'え', 'て', 'あ', 'さ', 'き', 'ゆ', 'め', 'み', 'し',
            'ゑ', 'ひ', 'も', 'せ', 'す',
        ],
        "katakana-iroha" => &[
            'イ', 'ロ', 'ハ', 'ニ', 'ホ', 'ヘ', 'ト', 'チ', 'リ', 'ヌ', 'ル', 'ヲ', 'ワ', 'カ',
            'ヨ', 'タ', 'レ', 'ソ', 'ツ', 'ネ', 'ナ', 'ラ', 'ム', 'ウ', 'ヰ', 'ノ', 'オ', 'ク',
            'ヤ', 'マ', 'ケ', 'フ', 'コ', 'エ', 'テ', 'ア', 'サ', 'キ', 'ユ', 'メ', 'ミ', 'シ',
            'ヱ', 'ヒ', 'モ', 'セ', 'ス',
        ],
        _ => return None,
    };
    let mut text = String::new();
    format_char_alphabetic(value, alphabet, &mut text);
    Some(text)
}

fn format_char_alphabetic(value: i32, alphabet: &[char], out: &mut String) {
    if value <= 0 || alphabet.is_empty() {
        let _ = write!(out, "{value}");
        return;
    }
    let base = alphabet.len() as u32;
    let mut n = value as u32;
    let mut buf = Vec::new();
    while n > 0 {
        n -= 1;
        buf.push(alphabet[(n % base) as usize]);
        n /= base;
    }
    for ch in buf.into_iter().rev() {
        out.push(ch);
    }
}

/// Use the same effective rule for list markers and generated text. The
/// prefix and suffix only belong to the marker, never to counter().
pub(super) fn author_counter(
    doc: &BaseDocument,
    name: &Atom,
    value: i32,
    marker: bool,
) -> Option<Marker> {
    let rule = doc
        .stylist
        .iter_extra_data_origins()
        .find_map(|(data, _)| data.counter_styles.get(name))?;
    let guard = doc.guard.read();
    let rule = rule.read_with(&guard);
    let descriptors = rule.descriptors();
    let integer = |value: &style::values::specified::Integer| {
        use style::values::computed::{Context, ToComputedValue};
        value.resolve().unwrap_or_else(|| {
            // Counter style descriptors are independent of the element using
            // them. Resolve font units against the initial font, like media queries.
            Context::for_media_query_evaluation(
                doc.stylist.device(),
                doc.stylist.quirks_mode(),
                |ctx| value.to_computed_value(ctx),
            )
        })
    };
    let fallback_style = || {
        descriptors
            .fallback
            .as_ref()
            .map(|name| CounterStyle::Name(name.0.clone()))
            .unwrap_or_else(CounterStyle::decimal)
    };
    let fallback = || builtin_counter(fallback_style(), value, marker);
    // A byte-limit fallback replaces only the representation, not author affixes.
    let byte_fallback = |suffix: &str| {
        let Marker::String(mut text) = builtin_counter(fallback_style(), value, false)? else {
            unreachable!()
        };
        if marker {
            text.insert_str(0, descriptors.prefix.as_ref().map_or("", symbol_text));
            text.push_str(descriptors.suffix.as_ref().map_or(suffix, symbol_text));
        }
        Some(Marker::String(text))
    };
    if let Some(range) = &descriptors.range
        && !range.0.is_empty()
        && !range.0.iter().any(|range| {
            use style::counter_style::CounterBound;
            let bound = |b: &CounterBound, infinite| match b {
                CounterBound::Infinite => infinite,
                CounterBound::Integer(n) => integer(n),
            };
            (bound(&range.start, i32::MIN)..=bound(&range.end, i32::MAX)).contains(&value)
        })
    {
        return fallback();
    }

    let mut text = String::new();
    let mut suffix = ". ";
    match rule.resolved_system() {
        System::Extends(base) => {
            let style = CounterStyle::Name(base.clone());
            if descriptors.prefix.is_none()
                && descriptors.suffix.is_none()
                && descriptors.pad.is_none()
            {
                return builtin_counter(style, value, marker);
            }
            let base = builtin_counter(style, value, true)?;
            match base {
                Marker::String(s) => {
                    if let Some(s) = s.strip_suffix('、') {
                        suffix = "、";
                        text.push_str(s);
                    } else {
                        text.push_str(s.strip_suffix(". ").unwrap_or(&s));
                    }
                }
                Marker::Char(c) => {
                    text.push(c);
                    suffix = " ";
                }
                Marker::Image(_) => unreachable!(),
            }
        }
        System::Fixed { first_symbol_value } => {
            let first = first_symbol_value.as_ref().map_or(1, integer);
            let symbols = &descriptors.symbols.as_ref()?.0;
            let Some(symbol) = value
                .checked_sub(first)
                .and_then(|i| symbols.get(i as usize))
            else {
                return fallback();
            };
            if append_counter_symbol(&mut text, symbol_text(symbol), 1).is_none() {
                return byte_fallback(suffix);
            }
        }
        System::Additive => {
            if value < 0 {
                return fallback();
            }
            let mut remaining = value;
            let mut previous = None;
            let mut budget = MAX_SYMBOLIC_REPEATS;
            for pair in descriptors.additive_symbols.as_ref()?.0.iter() {
                let weight = integer(&pair.weight);
                if weight < 0 || previous.is_some_and(|prev| prev <= weight) {
                    return fallback();
                }
                previous = Some(weight);
                if weight == 0 {
                    if value == 0 {
                        if append_counter_symbol(&mut text, symbol_text(&pair.symbol), 1).is_none()
                        {
                            return byte_fallback(suffix);
                        }
                    }
                    break;
                }
                let count = remaining / weight;
                remaining %= weight;
                if count > budget {
                    return fallback();
                }
                budget -= count;
                if append_counter_symbol(&mut text, symbol_text(&pair.symbol), count as usize)
                    .is_none()
                {
                    return byte_fallback(suffix);
                }
            }
            if remaining != 0 || (value == 0 && text.is_empty()) {
                return fallback();
            }
        }
        system => {
            let ty = match system {
                System::Cyclic => SymbolsType::Cyclic,
                System::Numeric => SymbolsType::Numeric,
                System::Symbolic => SymbolsType::Symbolic,
                System::Alphabetic => SymbolsType::Alphabetic,
                _ => unreachable!(),
            };
            if try_format_symbols(value, ty, &descriptors.symbols.as_ref()?.0, &mut text).is_none()
            {
                return byte_fallback(suffix);
            }
        }
    }
    if let Some(pad) = &descriptors.pad {
        let count = (integer(&pad.0).max(0) as usize).saturating_sub(text.chars().count());
        if count > MAX_SYMBOLIC_REPEATS as usize {
            return fallback();
        }
        let symbol = symbol_text(&pad.1);
        if !repeated_symbol_fits(&text, symbol, count) {
            return byte_fallback(suffix);
        }
        text.insert_str(0, &symbol.repeat(count));
    }
    if marker {
        text.insert_str(0, descriptors.prefix.as_ref().map_or("", symbol_text));
        text.push_str(descriptors.suffix.as_ref().map_or(suffix, symbol_text));
    }
    Some(Marker::String(text))
}

// Resolve built-ins directly so an author rule cannot recurse through itself.
fn builtin_counter(style: CounterStyle, value: i32, marker: bool) -> Option<Marker> {
    let style = style::values::computed::ListStyleType(style);
    let result = super::list::marker_for_style(&style, value)?;
    if marker {
        return Some(result);
    }
    match result {
        Marker::String(text) => Some(Marker::String(
            text.trim_end_matches(". ")
                .trim_end_matches('、')
                .to_owned(),
        )),
        Marker::Char(c) => Some(Marker::String(c.to_string())),
        Marker::Image(_) => unreachable!(),
    }
}

pub(super) fn format_symbols(value: i32, ty: SymbolsType, symbols: &[Symbol], out: &mut String) {
    let mut text = String::new();
    if try_format_symbols(value, ty, symbols, &mut text).is_some() {
        out.push_str(&text);
    } else {
        let _ = write!(out, "{value}");
    }
}

fn try_format_symbols(
    value: i32,
    ty: SymbolsType,
    symbols: &[Symbol],
    out: &mut String,
) -> Option<()> {
    let n = symbols.len();
    if n == 0 {
        let _ = write!(out, "{value}");
        return Some(());
    }
    match ty {
        SymbolsType::Cyclic => {
            let idx = (value as i64 - 1).rem_euclid(n as i64) as usize;
            append_counter_symbol(out, symbol_text(&symbols[idx]), 1)?;
        }
        SymbolsType::Fixed => {
            if value >= 1 && (value as usize) <= n {
                append_counter_symbol(out, symbol_text(&symbols[(value - 1) as usize]), 1)?;
            } else {
                let _ = write!(out, "{value}");
            }
        }
        SymbolsType::Symbolic => {
            if value <= 0 {
                let _ = write!(out, "{value}");
                return Some(());
            }
            let zero_based = value - 1;
            let count = zero_based / n as i32 + 1;
            if count > MAX_SYMBOLIC_REPEATS {
                let _ = write!(out, "{value}");
                return Some(());
            }
            let sym = symbol_text(&symbols[(zero_based % n as i32) as usize]);
            append_counter_symbol(out, sym, count as usize)?;
        }
        SymbolsType::Alphabetic => {
            if value <= 0 || n < 2 {
                let _ = write!(out, "{value}");
                return Some(());
            }
            let base = n as u32;
            let mut rem = value as u32;
            let mut indices = Vec::new();
            while rem > 0 {
                rem -= 1;
                indices.push((rem % base) as usize);
                rem /= base;
            }
            for idx in indices.into_iter().rev() {
                append_counter_symbol(out, symbol_text(&symbols[idx]), 1)?;
            }
        }
        SymbolsType::Numeric => {
            if n < 2 {
                let _ = write!(out, "{value}");
                return Some(());
            }
            if value < 0 {
                out.push('-');
            }
            let mut rem = value.unsigned_abs();
            if rem == 0 {
                append_counter_symbol(out, symbol_text(&symbols[0]), 1)?;
                return Some(());
            }
            let base = n as u32;
            let mut indices = Vec::new();
            while rem > 0 {
                indices.push((rem % base) as usize);
                rem /= base;
            }
            for idx in indices.into_iter().rev() {
                append_counter_symbol(out, symbol_text(&symbols[idx]), 1)?;
            }
        }
    }
    Some(())
}

impl BaseDocument {
    pub(crate) fn resolve_counters(&mut self) {
        if !self.flags.contains(DocumentFlags::HAS_COUNTERS) {
            return;
        }

        let root_id = self.root_element().id;
        let needs_eval = self.flags.contains(DocumentFlags::COUNTERS_DIRTY)
            || !self.incremental_layout
            || self.nodes[root_id].has_damaged_descendants()
            || self.nodes[root_id].damage().is_some_and(|d| !d.is_empty());
        self.flags.remove(DocumentFlags::COUNTERS_DIRTY);
        if !needs_eval {
            return;
        }

        let mut state = CounterState::default();
        let mut any_counter_seen = false;
        let mut new_content = HashMap::new();
        let root_scope = state.alloc_scope();

        self.visit_counters(
            root_id,
            &mut state,
            root_scope,
            0,
            &mut any_counter_seen,
            &mut new_content,
        );

        if !any_counter_seen {
            self.flags.remove(DocumentFlags::HAS_COUNTERS);
            self.counter_content.clear();
        } else {
            self.counter_content = new_content;
        }
    }

    fn visit_counters(
        &mut self,
        node_id: NodeId,
        state: &mut CounterState,
        scope_id: usize,
        min_scope: usize,
        any_counter_seen: &mut bool,
        new_content: &mut HashMap<(NodeId, u8), String>,
    ) {
        let (primary, before_style, after_style) = {
            let node = &self.nodes[node_id];
            let Some(style_data) = node.try_stylo_element_data().and_then(|s| s.get()) else {
                return;
            };
            let Some(primary) = style_data.styles.get_primary() else {
                return;
            };
            if primary.get_box().display.is_none() {
                return;
            }
            let (before, after) = match style_data.styles.pseudos.as_optional_array() {
                Some(_) => (
                    style_data
                        .styles
                        .pseudos
                        .get(&style::selector_parser::PseudoElement::Before)
                        .cloned(),
                    style_data
                        .styles
                        .pseudos
                        .get(&style::selector_parser::PseudoElement::After)
                        .cloned(),
                ),
                None => (None, None),
            };
            (primary.clone(), before, after)
        };

        let is_contents = primary.get_box().display.is_contents();
        let (child_undo_mark, child_scope, child_min_scope) = if is_contents {
            (None, scope_id, min_scope)
        } else {
            let counters = primary.get_counters();
            if !counters.counter_reset.is_empty()
                || !counters.counter_set.is_empty()
                || !counters.counter_increment.is_empty()
            {
                *any_counter_seen = true;
                state.apply_style(counters, scope_id, min_scope);
            }

            let mark = state.undo_mark();
            let child_scope = state.alloc_scope();
            // Size query containers and non-visible content-visibility
            // values imply style containment, even while rendering.
            // <https://drafts.csswg.org/css-conditional-5/#container-type>
            let box_style = primary.get_box();
            let child_min_scope = if box_style.slow_clone_contain().contains(Contain::STYLE)
                || box_style.container_type.is_size_container_type()
                || box_style.slow_clone_content_visibility() != ContentVisibility::Visible
            {
                child_scope
            } else {
                min_scope
            };
            (Some(mark), child_scope, child_min_scope)
        };

        if let Some(before_style) = before_style {
            self.evaluate_pseudo_counters(
                node_id,
                BEFORE_PSEUDO_IDX,
                &before_style,
                state,
                child_scope,
                child_min_scope,
                any_counter_seen,
                new_content,
            );
        }

        let child_count = self.nodes[node_id].children.len();
        for i in 0..child_count {
            let child_id = self.nodes[node_id].children[i];
            self.visit_counters(
                child_id,
                state,
                child_scope,
                child_min_scope,
                any_counter_seen,
                new_content,
            );
        }

        if let Some(after_style) = after_style {
            self.evaluate_pseudo_counters(
                node_id,
                AFTER_PSEUDO_IDX,
                &after_style,
                state,
                child_scope,
                child_min_scope,
                any_counter_seen,
                new_content,
            );
        }

        if let Some(mark) = child_undo_mark {
            state.unwind(mark);
        }
    }

    #[allow(clippy::too_many_arguments)]
    fn evaluate_pseudo_counters(
        &mut self,
        owner_id: NodeId,
        pseudo_idx: usize,
        pe_style: &ComputedValues,
        state: &mut CounterState,
        scope_id: usize,
        min_scope: usize,
        any_counter_seen: &mut bool,
        new_content: &mut HashMap<(NodeId, u8), String>,
    ) {
        if pe_style.get_box().display.is_none() || pe_style.ineffective_content_property() {
            return;
        }

        let counters = pe_style.get_counters();
        let has_counter_ops = !counters.counter_reset.is_empty()
            || !counters.counter_set.is_empty()
            || !counters.counter_increment.is_empty();
        let has_counter_content = content_has_counters(&counters.content);

        if !has_counter_ops && !has_counter_content {
            return;
        }
        *any_counter_seen = true;

        if has_counter_ops && !pe_style.get_box().display.is_contents() {
            state.apply_style(counters, scope_id, min_scope);
        }

        if has_counter_content
            && let Some(resolved_text) = evaluate_content_text(self, pe_style, Some(state))
        {
            if let Some(pe_node_id) = self.nodes[owner_id].pe_by_index(pseudo_idx) {
                self.sync_pseudo_counter_text(owner_id, pe_node_id, &resolved_text);
            }
            new_content.insert((owner_id, pseudo_idx as u8), resolved_text);
        }
    }

    fn sync_pseudo_counter_text(&mut self, owner_id: NodeId, pe_node_id: NodeId, new_text: &str) {
        let existing_text_node_id = self.nodes[pe_node_id]
            .children
            .first()
            .copied()
            .filter(|&child_id| self.nodes[child_id].is_text_node());

        match existing_text_node_id {
            Some(text_node_id) => {
                let text_data = self.nodes[text_node_id].text_data_mut().unwrap();
                if text_data.content != new_text {
                    text_data.content.clear();
                    text_data.content.push_str(new_text);
                    self.nodes[pe_node_id].insert_damage(ALL_DAMAGE);
                    self.nodes[owner_id].insert_damage(ALL_DAMAGE);
                    self.nodes[owner_id].mark_ancestors_dirty();
                }
            }
            None => {
                let text_node_id = self.create_text_node(new_text);
                self.nodes[text_node_id].parent = Some(pe_node_id);
                self.nodes[pe_node_id].children.push(text_node_id);
                self.nodes[pe_node_id].insert_damage(ALL_DAMAGE);
                self.nodes[owner_id].insert_damage(ALL_DAMAGE);
                self.nodes[owner_id].mark_ancestors_dirty();
            }
        }
    }
}
