/* Extracted from Servo MPL-2.0 patch textwrapbalance.patch.
 * This Source Code Form is subject to the terms of the Mozilla Public
 * License, v. 2.0. https://mozilla.org/MPL/2.0/ */
use std::ops::{Range,Add,Sub,AddAssign};
#[derive(Clone,Copy,Default,PartialEq,PartialOrd)] struct Au(i32);
impl Au {fn zero()->Self{Self(0)} fn is_zero(&self)->bool{self.0==0}}
impl Add for Au{type Output=Self;fn add(self,b:Self)->Self{Self(self.0+b.0)}}
impl Sub for Au{type Output=Self;fn sub(self,b:Self)->Self{Self(self.0-b.0)}}
impl AddAssign for Au{fn add_assign(&mut self,b:Self){self.0+=b.0}}
#[derive(Clone,Copy)] struct TrailingPunctuation {advance:Au}
struct LogicalSides1D<T>{start:T,end:T}
const MAX_LINES:usize=12;
struct MeasuredSegment {
    inline_size: Au,
    trailing_white_space: Au,
    incorporates_trailing_white_space: bool,
    trailing_punctuation: Option<TrailingPunctuation>,
    follows_trailing_punctuation: bool,
    /// The start edges of inline boxes that go to the next line if this one ends here.
    trailing_inline_box_starts: Au,
    hyphen: Au,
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
                segment.hyphen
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
}fn main(){
 for count in [1000usize,2000,4000,8000,16000] {
  let segments:Vec<_>=(0..count).map(|_|MeasuredSegment{inline_size:Au(1),trailing_white_space:Au(0),incorporates_trailing_white_space:false,trailing_punctuation:None,follows_trailing_punctuation:false,trailing_inline_box_starts:Au(0),hyphen:Au(0),cloned_edges:LogicalSides1D{start:Au(0),end:Au(0)}}).collect();
  let mut times=Vec::new();
  for _ in 0..3{
   let mut p=Paragraph{first_line_segments:&segments,segments:&segments,range:0..count,indents:[Au(0);2],available_size:Au((count/2) as i32),ellipsis:Au(0)};
   let mut breaks=Vec::new();let start=std::time::Instant::now();assert!(p.balance(&mut breaks));times.push(start.elapsed().as_secs_f64()*1000.);assert_eq!(breaks,vec![count/2]);
  }
  println!("segments={count} lines=2 elapsed_ms={times:?}");
 }
 for bytes in [0usize,1,1024,8192]{
  let symbol="x".repeat(bytes);let mut text="1".to_string();let count=(1000usize).saturating_sub(text.chars().count());
  assert!(count<=1000);text.insert_str(0,&symbol.repeat(count));
  println!("counter_symbol_bytes={bytes} repetitions={count} output_bytes={}",text.len());
 }
}
