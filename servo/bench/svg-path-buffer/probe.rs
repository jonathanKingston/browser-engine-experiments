// SPDX-License-Identifier: MIT
// Compare complete parser output, including the exact bits of every coordinate.
use std::hint::black_box;
use std::io::{self, BufRead, Write};
use std::time::Instant;

use svgtypes::{Error, SimplePathSegment as Segment, SimplifyingPathParser};

fn encoded(item: Result<Segment, Error>) -> Vec<u8> {
    let mut bytes = Vec::new();
    let (tag, values): (u8, Vec<f64>) = match item {
        Ok(Segment::MoveTo { x, y }) => (1, vec![x, y]),
        Ok(Segment::LineTo { x, y }) => (2, vec![x, y]),
        Ok(Segment::CurveTo {
            x1,
            y1,
            x2,
            y2,
            x,
            y,
        }) => (3, vec![x1, y1, x2, y2, x, y]),
        Ok(Segment::Quadratic { x1, y1, x, y }) => (4, vec![x1, y1, x, y]),
        Ok(Segment::ClosePath) => (5, vec![]),
        Err(error) => {
            let message = format!("{error:?}");
            bytes.push(6);
            bytes.extend_from_slice(&(message.len() as u64).to_le_bytes());
            bytes.extend_from_slice(message.as_bytes());
            return bytes;
        }
    };
    bytes.push(tag);
    for value in values {
        bytes.extend_from_slice(&value.to_bits().to_le_bytes());
    }
    bytes
}

fn check() {
    let mut output = io::BufWriter::new(io::stdout().lock());
    output.write_all(b"SVGBUF1\n").unwrap();
    for line in io::stdin().lock().lines() {
        let line = line.unwrap();
        let mut fields = line.splitn(3, '\t');
        let name = fields.next().unwrap();
        let clone_after: usize = fields.next().unwrap().parse().unwrap();
        let path = fields.next().unwrap();
        output
            .write_all(&(name.len() as u64).to_le_bytes())
            .unwrap();
        output.write_all(name.as_bytes()).unwrap();
        let mut parser = SimplifyingPathParser::from(path);
        let mut copy = None;
        let mut count = 0;
        loop {
            if count == clone_after {
                copy = Some(parser.clone());
            }
            let item = parser.next().map(encoded);
            if let Some(copy) = &mut copy {
                assert_eq!(
                    item,
                    copy.next().map(encoded),
                    "clone differs: {name}, item {count}"
                );
            }
            let Some(bytes) = item else { break };
            output.write_all(&bytes).unwrap();
            count += 1;
        }
        assert!(parser.next().is_none(), "parser resumed after end: {name}");
        output.write_all(&[0]).unwrap();
        output.write_all(&(count as u64).to_le_bytes()).unwrap();
    }
    output.flush().unwrap();
}

fn arc_path(radius: &str) -> String {
    format!("M{radius} 0 A{radius} {radius} 0 0 1 -{radius} 0")
}

fn bench(radius: &str, iterations: usize) {
    assert!(iterations > 0);
    let path = arc_path(radius);
    let started = Instant::now();
    let mut count = 0usize;
    let mut last = None;
    for _ in 0..iterations {
        for item in SimplifyingPathParser::from(black_box(path.as_str())) {
            let segment = black_box(item.unwrap());
            count += 1;
            last = Some(segment);
        }
    }
    let elapsed = started.elapsed().as_nanos();
    // Keeping the exact last curve in the report also detects incomplete drains.
    let last = encoded(Ok(last.unwrap()));
    let last = last
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    println!(
        "{{\"elapsed_ns\":{elapsed},\"iterations\":{iterations},\"segments\":{count},\"last\":\"{last}\"}}"
    );
}

fn oracle(radius: &str) {
    let r: f64 = radius.parse().unwrap();
    let path = arc_path(radius);
    let mut parser = SimplifyingPathParser::from(path.as_str());
    assert_eq!(
        encoded(parser.next().unwrap()),
        encoded(Ok(Segment::MoveTo { x: r, y: 0.0 }))
    );
    let arc = kurbo::Arc::from_svg_arc(&kurbo::SvgArc {
        from: (r, 0.0).into(),
        to: (-r, 0.0).into(),
        radii: (r, r).into(),
        x_rotation: 0.0,
        large_arc: false,
        sweep: true,
    })
    .unwrap();
    let mut count = 1usize;
    let mut last = Vec::new();
    // This bypasses svgtypes' buffer and uses the unchanged curve generator.
    for element in arc.append_iter(0.1) {
        let kurbo::PathEl::CurveTo(a, b, p) = element else {
            panic!("unexpected curve")
        };
        let expected = encoded(Ok(Segment::CurveTo {
            x1: a.x,
            y1: a.y,
            x2: b.x,
            y2: b.y,
            x: p.x,
            y: p.y,
        }));
        let actual = encoded(parser.next().expect("missing curve"));
        assert_eq!(actual, expected, "curve {count}");
        last = actual;
        count += 1;
    }
    assert!(parser.next().is_none(), "extra curve");
    let last = last
        .iter()
        .map(|byte| format!("{byte:02x}"))
        .collect::<String>();
    println!("{{\"segments\":{count},\"last\":\"{last}\"}}");
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    match args.get(1).map(String::as_str) {
        Some("check") => check(),
        Some("bench") => bench(&args[2], args[3].parse().unwrap()),
        Some("oracle") => oracle(&args[2]),
        _ => panic!("usage: svg-path-buffer check | bench RADIUS ITERATIONS | oracle RADIUS"),
    }
}
