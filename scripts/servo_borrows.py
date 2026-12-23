"""List mutable borrows in Servo's script crates that a collection could find held.

Tracing borrows every traced `DomRefCell` and `RefCell`. A `borrow_mut()` guard
that is still alive when a call collects therefore panics, but only when a
collection lands there, which tests seldom arrange. `safe_borrow_mut()` rules
that out when compiling. This lists the plain `borrow_mut()` calls that are
left with a guard alive across a call that is given the context.

It reads the source as text, so every line it prints needs reading.
"""
import argparse
from collections import Counter
import io
from pathlib import Path
import re
import subprocess
import tarfile
from typing import NamedTuple

CRATES = "components/script*"
BORROW = re.compile(r"\.borrow_mut\(\)")
USE = re.compile(r"(?<![\w.])cx\b(?!\s*\.\s*no_gc\b)|&mut\s+realm\b")
CLOSURE = re.compile(r"\|[^|;{}()]*\bcx\b[^|;{}()]*\|")
FUNCTION = re.compile(r"\bfn\s+(\w+)")
COLLECTS = re.compile(r"&\s*mut\s+(?:js::context::)?(?:JSContext|CurrentRealm)\b")
SHARED = re.compile(r"\b(?:JSContext|NoGC|CurrentRealm)\b")
LITERAL = re.compile(r"""//[^\n]*|/\*.*?\*/|r(#*)".*?"\1|"(?:\\.|[^"\\])*"|'(?:\\[^\n']{1,9}|[^'\\\n])'""", re.S)
ASSIGN = r"(?<![=!<>])=(?![=>])"
OPEN, CLOSE = "([{", ")]}"


class Hit(NamedTuple):
    path: str
    line: int
    shape: str   # block, argument or binding: what keeps the guard alive
    cell: str    # traced, untraced or unknown
    callee: str  # what receives the context, or "-" for none
    at: int      # the line of that call
    sure: bool   # a function of that name takes a context that can collect
    text: str

    def key(self):
        return self.path, self.shape, self.callee, self.text


def strip(source):
    """Blank comments and literals. Every offset and line stays where it was."""
    return LITERAL.sub(lambda found: re.sub(r"[^\n]", " ", found[0]), source)


def closing(text, at):
    """The index of the bracket that closes the one at `at`."""
    depth = 0
    for index in range(at, len(text)):
        depth += (text[index] in OPEN) - (text[index] in CLOSE)
        if not depth:
            return index
    return len(text)


def opening(text, at):
    """The index of the unclosed bracket before `at`, or -1."""
    depth = 0
    for index in range(at - 1, -1, -1):
        if text[index] in CLOSE:
            depth += 1
        elif text[index] in OPEN:
            if not depth:
                return index
            depth -= 1
    return -1


def statement(text, at):
    """Where the temporaries of the expression at `at` are created and dropped.

    They last to the end of the statement, a match arm, an unbraced closure or
    the right side of `||`.
    """
    start, depth, crossed = at, 0, 0
    while start:
        char = text[start - 1]
        if char in ")]":
            depth += 1
        elif char in "([":
            if depth:
                depth -= 1
            else:
                crossed += 1
        elif not depth and (char in ";{}" or text[start - 2:start] == "=>"):
            break
        elif not depth and char == "|":
            crossed = 0
            break
        start -= 1
    end, depth = at, 0
    while end < len(text):
        char = text[end]
        if char in OPEN:
            depth += 1
        elif char in CLOSE:
            if depth:
                depth -= 1
            elif char == "}" or not crossed:
                break
            else:
                crossed -= 1
        elif not depth and (char == ";" or char == "," and not crossed):
            break
        end += 1
    return start, end


def level(text, pattern):
    """Matches of `pattern` in `text` that are outside every bracket."""
    depth, found = 0, []
    for match in re.finditer(r"[(\[{]|[)\]}]|" + pattern, text):
        if match[0] in OPEN:
            depth += 1
        elif match[0] in CLOSE:
            depth -= 1
        elif not depth:
            found.append(match)
    return found


def held(text, at, after):
    """Return (shape, start, end) for the text a guard taken at `at` is alive across."""
    start, end = statement(text, at)
    head = text[start:at]
    keyword = level(head, r"\b(?:if|while|match|for)\b")
    if keyword:
        brace = after
        while brace < len(text) and text[brace] not in "{;":
            brace = closing(text, brace) + 1 if text[brace] in "([" else brace + 1
        # A plain condition drops its temporaries before the body. A `let`
        # scrutinee, a `match` scrutinee and a `for` iterator keep theirs.
        operand = head[keyword[-1].end():].rsplit("&&", 1)[-1]
        if keyword[-1][0] in ("if", "while") and not re.search(r"\blet\b", operand):
            return "argument", after, brace
        return "block", after, closing(text, brace)
    rest = text[after:end]
    bound = re.match(r"\s*let\s+(?:mut\s+)?(\w+)\b[^=]*=", head)
    if bound and not rest.strip():
        block = opening(text, start)
        block = closing(text, block) if block >= 0 else len(text)
        dropped = re.search(rf"\bdrop\(\s*{bound[1]}\s*\)", text[end:block])
        return "binding", end, end + dropped.start() if dropped else block
    # An assignment evaluates its right side before it takes the guard on its left.
    if not bound and not level(head, ASSIGN) and level(rest, ASSIGN):
        return "argument", after, after
    otherwise = level(rest, r"\belse\b")
    return "argument", after, after + otherwise[0].start() if otherwise else end


def shadowed(text, start, use):
    """Whether a closure after `start` binds the context at `use` for itself."""
    for header in CLOSURE.finditer(text, start):
        if header.start() > use:
            break
        body = header.end() + len(text[header.end():]) - len(text[header.end():].lstrip())
        if use <= (closing(text, body) if text[body:body + 1] == "{" else statement(text, body)[1]):
            return True
    return False


def callee(text, start, use):
    """The name of the call the context at `use` is passed to."""
    bracket = opening(text, use)
    while bracket >= start:
        name = re.search(r"(\w+)\s*(?:::\s*<[^()]*>\s*)?(!?)$", text[:bracket])
        if name and text[bracket] == "(":
            return name[1] + name[2]
        bracket = opening(text, bracket)
    return "?"


def cell(text, at):
    """Whether the field borrowed at `at` is traced, from its declaration in this file."""
    name = re.search(r"\.(\w+)\s*$", text[:at])
    if not name or name[1].isdigit():
        return "unknown"
    for field in re.finditer(rf"^[ \t]*(?:pub(?:\([^)]*\))?\s+)?{name[1]}\s*:", text, re.M):
        brace = opening(text, field.start())
        if brace < 0 or text[brace] != "{" or not re.search(r"\bstruct\b", text[statement(text, brace)[0]:brace]):
            continue
        attributes = []
        for line in reversed(text[:field.start()].splitlines()):
            if line.strip() and not line.strip().startswith("#["):
                break
            attributes.append(line)
        return "untraced" if any("no_trace" in line for line in attributes) else "traced"
    return "unknown"


def contexts(sources):
    """Names of functions that take a context that can collect, and of those that can't."""
    collects, shared = set(), set()
    for text in sources.values():
        for function in FUNCTION.finditer(text):
            bracket = text.find("(", function.end())
            if bracket < 0 or "{" in text[function.end():bracket] or ";" in text[function.end():bracket]:
                continue
            parameters = text[bracket:closing(text, bracket)]
            if COLLECTS.search(parameters):
                collects.add(function[1])
            elif SHARED.search(parameters):
                shared.add(function[1])
    return collects, shared - collects


def scan(sources, blocks=False):
    """Hits in `sources`, a map from path to Rust source. Likeliest first."""
    sources = {path: strip(source) for path, source in sources.items()}
    collects, shared = contexts(sources)
    hits = []
    for path, text in sources.items():
        for borrow in BORROW.finditer(text):
            shape, start, end = held(text, borrow.start(), borrow.end())
            found = None
            for use in USE.finditer(text, start, end):
                name = callee(text, start, use.start())
                if name in shared or name == "in" or shadowed(text, start, use.start()):
                    continue
                found = name, text.count("\n", 0, use.start()) + 1
                break
            if not found and not (blocks and shape == "block"):
                continue
            name, at = found or ("-", 0)
            line = text.count("\n", 0, borrow.start()) + 1
            begin = statement(text, borrow.start())[0]
            words = " ".join(text[begin:borrow.end()].split())
            hits.append(Hit(path, line, shape, cell(text, borrow.start()), name, at, name in collects, words))
    return sorted(hits, key=lambda hit: (hit.cell != "traced", not hit.sure, hit.callee == "-", hit.path, hit.line))


def added(before, after):
    """Hits in `after` that `before` does not have, whatever line they moved to."""
    seen = Counter(hit.key() for hit in before)
    new = []
    for hit in after:
        if seen[hit.key()]:
            seen[hit.key()] -= 1
        else:
            new.append(hit)
    return new


def checkout(tree):
    return {str(path.relative_to(tree)): path.read_text(errors="replace")
            for path in sorted(tree.glob(f"{CRATES}/**/*.rs"))}


def revision(tree, name="HEAD"):
    """The same files as they are in a commit of the checkout at `tree`."""
    listed = subprocess.check_output(["git", "ls-tree", "-d", "--name-only", name, "components/"],
                                     cwd=tree, text=True).split()
    crates = [path for path in listed if Path(path).match(CRATES)]
    archive = subprocess.check_output(["git", "archive", name, *crates], cwd=tree)
    with tarfile.open(fileobj=io.BytesIO(archive)) as files:
        return {member.name: files.extractfile(member).read().decode(errors="replace")
                for member in files if member.isfile() and member.name.endswith(".rs")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--out", type=Path, help="replay_servo.py directory; list what the series adds to the pin")
    group.add_argument("--tree", type=Path, help="any Servo checkout; list everything in it")
    parser.add_argument("--pin", action="store_true", help="with --out, also list what the pin already has")
    parser.add_argument("--blocks", action="store_true",
                        help="also list guards held for a whole block that passes no context on")
    args = parser.parse_args()
    tree = args.tree or args.out / "servo"
    hits = scan(checkout(tree), args.blocks)
    new = hits if args.tree else added(scan(revision(tree), args.blocks), hits)
    for hit in hits if args.tree or args.pin else new:
        call = "-" if hit.callee == "-" else f"{hit.callee}:{hit.at}{'' if hit.sure else '?'}"
        origin = () if args.tree else ("series" if hit in new else "pin",)
        print(f"{hit.path}:{hit.line}", hit.shape, hit.cell, call, *origin, hit.text, sep="\t")
    print(len(hits), "guards" + ("" if args.tree else f", {len(new)} added by the series"))


if __name__ == "__main__":
    main()
