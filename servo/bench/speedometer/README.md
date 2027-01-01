# Speedometer tools

Tools for finding out what makes a Speedometer suite slow, used on Linux. The results are in [the note on the speed gap](../../notes/speedometer-gap.md). For the runs on the dashboard, use `scripts/servo_benchmarks.py` on a Mac, as [described here](../../notes/speedometer-history.md).

* `suites.py` times a few suites in several builds, step by step, and can record a `perf` profile.
* `profiles.py` reads such a profile, only inside the timed parts. It shows the calls below a function, or compares two profiles. It needs `perf` and `rustfilt`.
* `wpt-beside.sh` runs WPT pages on two builds at the same time. Two runs of 11,450 pages took 15 minutes on four cores, with three processes each.

```sh
python3 servo/bench/speedometer/suites.py --speedometer .runs/ext/speedometer --rounds 4 \
    --suites TodoMVC-jQuery,Charts-observable-plot before=before/servoshell after=after/servoshell
python3 servo/bench/speedometer/suites.py --speedometer .runs/ext/speedometer --rounds 1 \
    --suites TodoMVC-jQuery --perf jquery.data after=after/servoshell
python3 servo/bench/speedometer/profiles.py tree jquery.data 'Node>::replace_all'
```

What to look out for:

* Build both sides with the same settings: `--optimized`, and `CARGO_PROFILE_RELEASE_STRIP=none` and `RUSTFLAGS=-Cforce-frame-pointers=yes` for a profile. An older build with other settings once looked like a slowdown.
* Check that a patch is really in the build before you time it. We once compared the same code twice and saw "no effect".
* Runs of the same build differ by up to 4% on the shorter suites.
* Only the `-sync` and `-async` measures count for the score. A profile of the whole run mostly shows the preparation of the suites.
* Nothing else should run on the machine.
