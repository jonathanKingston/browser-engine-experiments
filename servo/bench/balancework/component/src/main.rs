#[derive(Clone, Debug)]
struct Config {
    n: usize,
    width: i32,
    start: usize,
    indent: [i32; 2],
    advance: i32,
    whitespace: i32,
    ellipsis: i32,
    varied: bool,
    first_scale: i32,
    cloned_edge_fixture: bool,
}
impl Config {
    fn plain(n: usize, width: i32) -> Self {
        Self {
            n,
            width,
            start: 0,
            indent: [0; 2],
            advance: 0,
            whitespace: 0,
            ellipsis: 0,
            varied: false,
            first_scale: 1,
            cloned_edge_fixture: false,
        }
    }
}
#[derive(Debug, PartialEq)]
struct Outcome {
    changed: bool,
    breaks: Vec<usize>,
    lines: usize,
    greedy_variance: f64,
    balanced_variance: f64,
    visits: usize,
    elapsed_ns: u128,
}
mod before {
    include!("before.rs");
    include!("wrapper.rs");
}
mod after {
    include!("after.rs");
    include!("wrapper.rs");
}
fn main() {
    for n in [0, 1, 2, 5, 12, 20, 100, 1024] {
        for width in [0, 1, 3, (n / 2).max(1) as i32, i32::MAX / 2] {
            let c = Config::plain(n, width);
            let b = before::run(&c);
            let a = after::run(&c);
            assert_eq!(a.changed, b.changed, "small input {c:?}");
            assert_eq!(a.breaks, b.breaks, "small input {c:?}");
        }
    }
    println!("PASS 40 small, empty, tiny and huge-width before/after comparisons");
    for width in [0, 1, 10] {
        let mut c = Config::plain(1200, width);
        c.indent = [0, -1000];
        let b = before::run(&c);
        let a = after::run(&c);
        assert!(b.changed, "baseline balances negative hanging indent {c:?}");
        assert_eq!(
            a.lines, b.lines,
            "negative hanging indent preserves line count"
        );
        assert!(a.changed, "negative hanging indent {c:?}: {a:?}");
        assert!(
            a.balanced_variance < a.greedy_variance,
            "must improve {c:?}"
        );
        assert!(a.visits <= 40 * (c.n + 12), "signed search is bounded");
    }
    println!("PASS 3 zero/tiny-width negative hanging-indent regressions");
    // Varying the cloned edges can make greedy line counts nonmonotonic in width.
    // Leading zero-width segments put this edge pattern above the fallback threshold.
    for width in [0, 1, 33, 34, 35, 36, 60] {
        let mut c = Config::plain(1032, width);
        c.cloned_edge_fixture = true;
        let b = before::run(&c);
        let a = after::run(&c);
        assert_eq!(a.lines, b.lines, "cloned edges preserve line count {c:?}");
        assert!(a.visits <= 40 * (c.n + 12), "cloned-edge search is bounded");
        assert!(
            a.balanced_variance <= a.greedy_variance,
            "cloned-edge candidate must not worsen variance {c:?}"
        );
        if width == 34 {
            assert_eq!(a.lines, 2, "lower width reaches the two-line branch");
        } else if width == 35 {
            assert_eq!(a.lines, 3, "higher width reaches the three-line branch");
        }
        println!("cloned edges width={width}: before={b:?} after={a:?}");
    }
    println!("PASS 7 large cloned-edge cases, including nonmonotonic greedy line counts");
    let mut fixtures = Vec::new();
    for n in [1025, 2048, 4000, 8000, 16000] {
        for width in [(n / 2) as i32, (n * 3 / 5) as i32] {
            fixtures.push(Config::plain(n, width));
        }
    }
    let mut c = Config::plain(1800, 1200);
    c.start = 17;
    c.indent = [13, -5];
    c.first_scale = 2;
    fixtures.push(c);
    let mut c = Config::plain(1800, 1400);
    c.varied = true;
    c.advance = 3;
    c.whitespace = 1;
    fixtures.push(c);
    let mut c = Config::plain(1800, 1000);
    c.ellipsis = 400;
    fixtures.push(c);
    let mut c = Config::plain(1800, 0);
    c.whitespace = 1;
    fixtures.push(c);
    let mut c = Config::plain(1800, 1);
    c.whitespace = 1;
    fixtures.push(c);
    for c in &fixtures {
        let a = after::run(c);
        assert!(
            a.visits <= 40 * (c.n + 12),
            "linear visit budget {c:?} {a:?}"
        );
        if a.changed {
            let tolerance = 64.
                * f64::EPSILON
                * a.greedy_variance
                    .abs()
                    .max(a.balanced_variance.abs())
                    .max(1.);
            assert!(
                a.balanced_variance <= a.greedy_variance + tolerance,
                "must improve {c:?} {a:?}"
            );
        }
        println!("after {c:?}: {a:?}");
    }
    println!(
        "PASS {} large fixtures: bounded work, preserved line count, no worse variance",
        fixtures.len()
    );
    for n in [1000, 2000, 4000, 8000, 16000] {
        let c = Config::plain(n, (n * 3 / 5) as i32);
        let b = before::run(&c);
        let a = after::run(&c);
        println!(
            "paired n={n} before_visits={} after_visits={} before_ms={:.4} after_ms={:.4} after_lines={}",
            b.visits,
            a.visits,
            b.elapsed_ns as f64 / 1e6,
            a.elapsed_ns as f64 / 1e6,
            a.lines
        );
    }
}
