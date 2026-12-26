use std::fmt::Write as _;
#[derive(Clone, Copy, Debug)] pub(super) enum SymbolsType { Cyclic, Fixed, Symbolic, Alphabetic, Numeric }
type Symbol=String;
fn symbol_text(s:&Symbol)->&str {s}
struct AdditivePair {weight:i32,symbol:Symbol}
struct Pairs(Vec<AdditivePair>);
struct Descriptors { additive_symbols:Option<Pairs>,pad:Option<(i32,Symbol)> }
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
pub(super) fn additive(value:i32,pairs:&[(i32,String)])->Option<String> {
    let descriptors=Descriptors{additive_symbols:Some(Pairs(pairs.iter().map(|(w,s)|AdditivePair{weight:*w,symbol:s.clone()}).collect())),pad:None};
    let integer=|value:&i32|*value;
    let fallback=||Some(value.to_string());
    let mut text=String::new();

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
                            return fallback();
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
                    return fallback();
                }
            }
            if remaining != 0 || (value == 0 && text.is_empty()) {
                return fallback();
            }
    Some(text)
}
pub(super) fn pad(mut text:String,n:i32,symbol:&str)->Option<String> {
    let descriptors=Descriptors{additive_symbols:None,pad:Some((n,symbol.to_string()))};
    let integer=|value:&i32|*value;
    let fallback=||Some("1".to_string());
    if let Some(pad) = &descriptors.pad {
        let count = (integer(&pad.0).max(0) as usize).saturating_sub(text.chars().count());
        let symbol = symbol_text(&pad.1);
        if !repeated_symbol_fits(&text, symbol, count) {
            return fallback();
        }
        text.insert_str(0, &symbol.repeat(count));
    }
    Some(text)
}
