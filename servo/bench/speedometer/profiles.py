"""Read the profiles that suites.py records, only inside the parts that Speedometer times.

  profiles.py tree PROFILE REGEX   the calls below the first frame that matches, in % of the page's thread
  profiles.py diff BEFORE AFTER    ms for each step on each thread, and by function on the page's thread"""
import argparse
import bisect
from collections import Counter
import json
from pathlib import Path
import re
import subprocess

STEPS = ("-sync", "-async")


def samples(profile, perf):
    script = subprocess.Popen([perf, "script", "-i", profile, "--no-inline", "--max-stack", "200",
                               "-F", "comm,time,period,ip,sym"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    text = subprocess.run(["rustfilt"], stdin=script.stdout, stdout=subprocess.PIPE, check=True).stdout
    if script.wait():
        raise SystemExit(f"perf can't read {profile}")
    for block in text.decode(errors="replace").split("\n\n"):
        head, *stack = block.strip("\n").split("\n")
        if not (found := re.match(r"\s*(.*?)\s+([\d.]+):\s+(\d+)", head)):
            continue
        frames = [re.sub(r"::h[0-9a-f]{16}|\[[0-9a-f]{12,16}\]|\+0x\w+$", "",
                         (frame.split(None, 1) + ["?"])[1]) for frame in stack]
        # Compiled script has no symbols.
        frames = ["(script)" if frame.startswith("[unknown") else frame for frame in frames]
        yield found[1], float(found[2]), int(found[3]) / 1e6, frames


def align(windows, times):
    """Servo without our patches has no usable timeOrigin. The page's thread is busy in nearly all of
    the timed parts, so take the shift that puts most of its samples in them."""
    def caught(shift):
        return sum(bisect.bisect(times, end + shift) - bisect.bisect(times, start + shift)
                   for start, end in windows)
    if caught(0) > len(times) / 2:
        return 0
    low = times[0] - windows[0][0] - 0.3
    high = times[-1] - max(end for _, end in windows) + 0.3
    return max((low + step / 1000 for step in range(int((high - low) * 1000))), key=caught)


def load(profile, perf):
    windows = sorted((start, end) for name, start, end in json.loads(Path(f"{profile}.windows").read_text())
                     if name.endswith(STEPS))
    found = list(samples(profile, perf))
    shift = align(windows, sorted(when for thread, when, _, _ in found if thread.startswith("Script")))
    kept = []
    for thread, when, ms, frames in found:
        index = bisect.bisect(windows, (when - shift, float("inf"))) - 1
        if index >= 0 and when - shift <= windows[index][1]:
            kept.append((re.sub(r"[#\d]+", "", thread), ms, frames))
    return kept, len(windows) / len(STEPS)


def tree(args):
    kept, _ = load(args.profile, args.perf)
    page = [frames[::-1] for thread, _, frames in kept if thread.startswith("Script")]
    root = [0, {}]
    for frames in page:
        start = next((index for index, frame in enumerate(frames) if re.search(args.regex, frame)), None)
        if start is None:
            continue
        node = root
        node[0] += 1
        for frame in frames[start:start + 40]:
            node = node[1].setdefault(frame, [0, {}])
            node[0] += 1

    def show(node, depth):
        for frame, child in sorted(node[1].items(), key=lambda item: -item[1][0]):
            share = 100 * child[0] / len(page)
            if share >= args.least and depth <= args.depth:
                print(f"{share:5.1f} {'  ' * depth}{frame[:140]}")
                show(child, depth + 1)

    show(root, 0)


def diff(args):
    sides = []
    for profile in (args.before, args.after):
        kept, steps = load(profile, args.perf)
        threads, inclusive, own = Counter(), Counter(), Counter()
        for thread, ms, frames in kept:
            threads[thread] += ms / steps
            if thread.startswith("Script") and frames:
                own[frames[0]] += ms / steps
                for frame in set(frames):
                    inclusive[frame] += ms / steps
        sides.append((threads, inclusive, own))
    for title, before, after in zip(("threads", "with the calls below", "alone"), *sides):
        print(f"\n{title}")
        names = sorted(before.keys() | after.keys(), key=lambda name: -abs(after[name] - before[name]))
        for name in names[:args.rows]:
            print(f"{before[name]:8.2f} {after[name]:8.2f} {after[name] - before[name]:+8.2f}  {name[:140]}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--perf", default="perf")
    commands = parser.add_subparsers(required=True)
    command = commands.add_parser("tree")
    command.add_argument("profile")
    command.add_argument("regex")
    command.add_argument("--least", type=float, default=1, help="hide smaller shares, in %%")
    command.add_argument("--depth", type=int, default=12)
    command.set_defaults(run=tree)
    command = commands.add_parser("diff")
    command.add_argument("before")
    command.add_argument("after")
    command.add_argument("--rows", type=int, default=30)
    command.set_defaults(run=diff)
    args = parser.parse_args()
    args.run(args)


if __name__ == "__main__":
    main()
