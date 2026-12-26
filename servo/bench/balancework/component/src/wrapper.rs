thread_local! { static VISITS: std::cell::Cell<usize> = const { std::cell::Cell::new(0) }; }
fn variance(sizes: &[f64]) -> f64 {
    if sizes.is_empty() {
        return 0.;
    }
    let mean = sizes.iter().sum::<f64>() / sizes.len() as f64;
    sizes.iter().map(|s| (s - mean).powi(2)).sum()
}
pub(super) fn run(c: &super::Config) -> super::Outcome {
    let segments: Vec<_> = (0..c.n)
        .map(|i| MeasuredSegment {
            inline_size: Au(if c.varied { 1 + (i % 3) as i32 } else { 1 }),
            trailing_white_space: Au(c.whitespace),
            incorporates_trailing_white_space: true,
            trailing_punctuation: None,
            follows_trailing_punctuation: false,
            trailing_inline_box_starts: Au(0),
            advance_at_line_end: Au(c.advance),
            cloned_edges: LogicalSides1D {
                start: Au(0),
                end: Au(0),
            },
        })
        .collect();
    let mut segments = segments;
    if c.cloned_edge_fixture {
        // (inline advance, repeated start edge, repeated end edge). These model
        // measured segments, not a claim that an arbitrary DOM produces this exact sequence.
        const EDGES: [(i32, i32, i32); 8] = [
            (7, 3, 15),
            (3, 1, 11),
            (7, 5, 14),
            (2, 14, 16),
            (3, 12, 7),
            (1, 15, 1),
            (7, 9, 8),
            (2, 15, 14),
        ];
        assert!(segments.len() >= EDGES.len());
        let padding = segments.len() - EDGES.len();
        for (i, segment) in segments.iter_mut().enumerate() {
            let (advance, start, end) = if i < padding {
                (0, 0, 0)
            } else {
                EDGES[i - padding]
            };
            segment.inline_size = Au(advance);
            segment.cloned_edges = LogicalSides1D {
                start: Au(start),
                end: Au(end),
            };
        }
    }
    let mut first = segments.clone();
    for s in &mut first {
        s.inline_size = Au(s.inline_size.0 * c.first_scale);
    }
    let mut p = Paragraph {
        first_line_segments: &first,
        segments: &segments,
        range: c.start..c.n,
        indents: c.indent.map(Au),
        available_size: Au(c.width),
        ellipsis: Au(c.ellipsis),
    };
    let mut breaks = vec![usize::MAX];
    VISITS.with(|v| v.set(0));
    let started = std::time::Instant::now();
    let changed = p.balance(&mut breaks);
    let elapsed_ns = started.elapsed().as_nanos();
    let visits = VISITS.with(|v| v.get());
    assert_eq!(breaks.remove(0), usize::MAX);
    assert_eq!(p.available_size, Au(c.width));
    let mut start = p.range.start;
    let mut greedy = Vec::new();
    while start < p.range.end {
        let mut line = (start + 1, Au(0));
        p.for_each_line_from(start, |end, size| line = (end, size));
        greedy.push(line.1.0 as f64);
        start = line.0;
    }
    let mut balanced = Vec::new();
    let mut start = p.range.start;
    if changed {
        for end in breaks.iter().copied().chain(std::iter::once(p.range.end)) {
            assert!(end > start);
            let mut size = None;
            p.for_each_line_from(start, |candidate, width| {
                if candidate == end {
                    size = Some(width.0 as f64)
                }
            });
            balanced.push(size.expect("chosen break fits original width"));
            start = end;
        }
        assert_eq!(balanced.len(), greedy.len());
    } else {
        assert!(breaks.is_empty());
        balanced = greedy.clone();
    }
    super::Outcome {
        changed,
        breaks,
        lines: greedy.len(),
        greedy_variance: variance(&greedy),
        balanced_variance: variance(&balanced),
        visits,
        elapsed_ns,
    }
}
