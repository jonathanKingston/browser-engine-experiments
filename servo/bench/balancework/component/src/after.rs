/* This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. If a copy of the MPL was not distributed with this
 * file, You can obtain one at https://mozilla.org/MPL/2.0/. */

use std::ops::Range;
use app_units::Au;
trait Zero { fn zero()->Self; fn is_zero(&self)->bool; }
impl Zero for Au { fn zero()->Self { Self(0) } fn is_zero(&self)->bool { self.0==0 } }
#[derive(Clone,Copy)] struct TrailingPunctuation { advance: Au }
#[derive(Clone,Copy)] struct LogicalSides1D<T> { start:T,end:T }
const MAX_LINES: usize = 12;

/// Keep the exact optimizer's work bounded even when thousands of short segments fit in a line.
/// Larger paragraphs still balance, using a fixed number of linear greedy passes instead.
const MAX_OPTIMIZED_SEGMENTS: usize = 1024;

/// What a line needs to know about a segment that has been committed to it.
#[derive(Clone)]
struct MeasuredSegment {
    inline_size: Au,
    trailing_white_space: Au,
    incorporates_trailing_white_space: bool,
    trailing_punctuation: Option<TrailingPunctuation>,
    follows_trailing_punctuation: bool,
    /// The start edges of inline boxes that go to the next line if this one ends here.
    trailing_inline_box_starts: Au,
    /// The advance to add if this is at the end of a line, for a hyphen or without kerning.
    advance_at_line_end: Au,
    /// The edges that every line repeats for the inline boxes that are open after this segment.
    cloned_edges: LogicalSides1D<Au>,
}

struct Paragraph<'a> {
    /// The segments with the styles of the first line, and with those of the other lines.
    first_line_segments: &'a [MeasuredSegment],
    segments: &'a [MeasuredSegment],
    range: Range<usize>,
    /// The indentation of the first line and of the others.
    indents: [Au; 2],
    available_size: Au,
    /// The size of the ellipsis at the end of the last line, which replaces the segments that
    /// don't fit beside it.
    ellipsis: Au,
}

impl Paragraph<'_> {
    /// Greedily fill lines at the current width, retaining only candidates with the original
    /// line count. The sum of squared deviations lets us reject a narrower but less even result.
    fn greedy_lines(&self, line_count: usize) -> Option<(Vec<usize>, i128)> {
        let mut ends = Vec::with_capacity(line_count);
        let mut start = self.range.start;
        let mut total = 0;
        let mut squares = 0;
        while start < self.range.end {
            if ends.len() == line_count {
                return None;
            }
            let mut line = (start + 1, Au::zero());
            self.for_each_line_from(start, |end, size| line = (end, size));
            let size = i128::from(line.1.0);
            total += size;
            squares += size * size;
            start = line.0;
            ends.push(start);
        }
        // Compare squared deviations exactly, without floating-point cancellation.
        (ends.len() == line_count).then_some((ends, line_count as i128 * squares - total * total))
    }

    /// Find narrower lines without enumerating every pair of wrap opportunities. Each pass is
    /// linear in the number of segments, and signed integer app units require at most 32 passes. Keep
    /// the original number of lines and accept only a lower variance than ordinary wrapping.
    fn balance_by_width(&mut self, line_count: usize, breaks: &mut Vec<usize>) -> bool {
        let original_size = self.available_size;
        let Some(mut best) = self.greedy_lines(line_count) else {
            return false;
        };
        if best.1 <= 0 {
            return false;
        }
        let mut improved = false;
        // A negative indent can leave room for several lines even in a zero-width
        // containing block. Search virtual widths below zero as well, using i64
        // for the interval arithmetic so the full signed range cannot overflow.
        let mut lower = i64::from(i32::MIN);
        let mut upper = i64::from(original_size.0);
        while upper - lower > 1 {
            let middle = lower + (upper - lower) / 2;
            self.available_size = Au(middle as i32);
            if let Some(candidate) = self.greedy_lines(line_count) {
                upper = middle;
                if candidate.1 < best.1 {
                    best = candidate;
                    improved = true;
                }
            } else {
                lower = middle;
            }
        }
        self.available_size = original_size;
        if improved {
            breaks.extend_from_slice(&best.0[..line_count - 1]);
        }
        improved
    }

    /// Call `callback` with the end and the size of each line that can start at this segment.
    fn for_each_line_from(&self, start: usize, mut callback: impl FnMut(usize, Au)) {
        let is_first_line = start == self.range.start;
        let segments = if is_first_line {
            self.first_line_segments
        } else {
            self.segments
        };
        let mut position = self.indents[usize::from(!is_first_line)];
        if !is_first_line {
            let previous = &segments[start - 1];
            position += previous.cloned_edges.start + previous.trailing_inline_box_starts;
        }
        let mut white_space = Au::zero();
        let mut punctuation = None;
        for index in start..self.range.end {
            VISITS.with(|visits| visits.set(visits.get()+1));
            let segment = &segments[index];
            position += segment.inline_size;
            if segment.incorporates_trailing_white_space {
                white_space = Au::zero();
            }
            white_space += segment.trailing_white_space;
            if segment.follows_trailing_punctuation {
                punctuation = segment.trailing_punctuation;
            }
            let mut size = position - white_space + segment.cloned_edges.end -
                segment.trailing_inline_box_starts -
                punctuation.map_or_else(Au::zero, |punctuation| punctuation.advance);
            // Later segments can only be longer, except for a hyphen that wouldn't be shown.
            if index > start && size > self.available_size {
                break;
            }
            size += if index + 1 < self.range.end {
                segment.advance_at_line_end
            } else {
                self.ellipsis
            };
            if index > start && size > self.available_size {
                continue;
            }
            callback(index + 1, size);
        }
    }

    /// Add the breaks of this paragraph if there is a better choice than to fill each line. Returns
    /// whether there is one.
    fn balance(&mut self, breaks: &mut Vec<usize>) -> bool {
        // The number of lines and the sum of their sizes if each line is as long as possible.
        let mut start = self.range.start;
        let mut line_count = 0;
        let mut total_size = Au::zero();
        let ellipsis = std::mem::take(&mut self.ellipsis);
        while start < self.range.end {
            let mut line = (start + 1, Au::zero());
            self.for_each_line_from(start, |end, size| line = (end, size));
            if line.0 == self.range.end && !ellipsis.is_zero() {
                // Only the ellipsis is certain to be on this line.
                line = (start, ellipsis);
                self.for_each_line_from(start, |end, size| {
                    if size + ellipsis <= self.available_size {
                        line = (end, size + ellipsis);
                    }
                });
                self.range.end = line.0;
            }
            line_count += 1;
            if line_count > MAX_LINES {
                return false;
            }
            total_size += line.1;
            start = line.0;
        }
        self.ellipsis = ellipsis;
        let count = self.range.len();
        if line_count < 2 || count < line_count {
            return false;
        }
        if count > MAX_OPTIMIZED_SEGMENTS {
            return self.balance_by_width(line_count, breaks);
        }
        let ideal_size = total_size.0 as f64 / line_count as f64;

        // For each number of lines, the lowest cost of the contents before each segment, and where
        // the last of these lines starts.
        let mut costs = vec![f64::INFINITY; count + 1];
        costs[0] = 0.;
        let mut line_starts = Vec::with_capacity(line_count);
        for _ in 0..line_count {
            let mut next_costs = vec![f64::INFINITY; count + 1];
            let mut starts = vec![0; count + 1];
            for (offset, cost) in costs.iter().enumerate().take(count) {
                if cost.is_infinite() {
                    continue;
                }
                self.for_each_line_from(self.range.start + offset, |end, size| {
                    let end = end - self.range.start;
                    let cost = cost + (size.0 as f64 - ideal_size).powi(2);
                    if cost < next_costs[end] {
                        next_costs[end] = cost;
                        starts[end] = offset;
                    }
                });
            }
            costs = next_costs;
            line_starts.push(starts);
        }
        if costs[count].is_infinite() {
            return false;
        }

        let first_break = breaks.len();
        let mut end = count;
        for starts in line_starts[1..].iter().rev() {
            end = starts[end];
            breaks.push(self.range.start + end);
        }
        breaks[first_break..].reverse();
        true
    }
}
