"""Find the stages behind a WPT URL or a patched source file."""
import argparse
import re

from servo_results import comparisons, load_pair
from servo_score import DATA, PINS, focused_stages, reference

# wptserve generates these pages from a script of the same name.
GENERATED = (
    (re.compile(r"\.any(\.[a-z-]+)*\.html$"), ".any.js"),
    (re.compile(r"\.(window|worker|extension)\.html$"), r".\1.js"),
    (re.compile(r"\.test262(-module)?(\.strict)?\.html$"), ".js"),
)
PATCHED = re.compile(rb"^(?:diff --git a/(.+) b/\1|rename (?:from|to) (.+))$", re.M)


def test_file(url):
    """Name the WPT file that a URL is served from."""
    path = url.split("?")[0]
    for pattern, script in GENERATED:
        path = pattern.sub(script, path)
    return path


def test_urls(urls):
    files = {}
    for url in urls:
        files.setdefault(test_file(url), []).append(url)
    return files


def patched_paths(raw):
    return {(same or renamed).decode() for same, renamed in PATCHED.findall(raw)}


def patched_files(pins=PINS, read=lambda file: (DATA / file).read_bytes()):
    """List the stages that patch each file, in series order, by repository."""
    files = {}
    for stage in pins["patches"]:
        for repo, file in stage["files"].items():
            for path in sorted(patched_paths(read(file))):
                files.setdefault(repo, {}).setdefault(path, []).append(stage["name"])
    return files


def pairs(inventory):
    """Yield each saved comparison with the names of the stages it measured."""
    for previous, stages in comparisons(focused_stages()):
        before, after = load_pair(previous, stages[-1], inventory)
        yield [stage["name"] for stage in stages], before, after


def url_index(measured):
    """Keep each URL's measurements in series order: stages, then status before and after.

    The last entry is the newest saved status. A changed entry also covers a URL
    whose status held while its assertions changed.
    """
    index = {}
    for names, before, after in measured:
        for url, row in before.items():
            index.setdefault(url, []).append(
                (names, row[0], after[url][0], row != after[url]))
    return index


def label(names):
    return names[0] if len(names) == 1 else f"{names[0]}..{names[-1]}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--url", nargs="+", help="list the saved comparisons that ran a URL")
    group.add_argument("--file", nargs="+", metavar="PATH",
                       help="list the stages that patch a source file")
    group.add_argument("--expected", action="store_true",
                       help="list each URL's newest saved status and the stages that changed it")
    args = parser.parse_args()
    if args.file:
        files = patched_files()
        for path in args.file:
            found = [(repo, name) for repo, paths in files.items() for name in paths.get(path, [])]
            if not found:
                parser.error(f"No stage patches {path}")
            for repo, name in found:
                print(path, repo, name, sep="\t")
        return
    inventory, _ = reference()
    index = url_index(pairs(inventory))
    if args.expected:
        for url in sorted(index):
            entries = index[url]
            print(url, entries[-1][2],
                  " ".join(label(names) for names, _, _, changed in entries if changed), sep="\t")
        return
    for url in args.url:
        url = url.removeprefix("/")
        if url not in index:
            parser.error(f"No saved comparison ran {url}")
        for names, before, after, changed in index[url]:
            print(url, label(names), before, after, "changed" if changed else "", sep="\t")


if __name__ == "__main__":
    main()
