#!/usr/bin/env python3
"""Read every recorded site again, offline, and say what is wrong.

The first question is whether the spec still reads the recorded pages as it did when they were saved,
which is what `sourcelib run replay` compares. The second is whether a chapter holds a site's own
text. A recording keeps how long each chapter was and not what it said, so a body that brought the
reader's menus or a login form along was recorded as correct, and passed every gate from then on:
that is how the freewebnovel family came to print its font list in every chapter.

Reading the pages is what takes the time, so both are answered from one reading. The second looks
for three things a story does not have:

- a form control or a menu, whatever the language;
- a line that is only a link or a label, such as `Next Chapter`, `Share this:` or `Password`;
- many lines that are the same in every chapter, which is what a footer, a comment form or a list
  of other novels looks like. A few are normal: translators sign their chapters.

A recording holds three chapters, so what a site adds to only some of them can still be missed.
Where a finding is right to be there, name the host in `body-expected.json` and say why.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import warnings
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import NamedTuple

from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning
from parts import add_part
from sourcelib import Interpreter, Repository
from sourcelib.tools.fixtures import compare, hosts, load, path_for
from sourcelib.tools.trial import summarise

# A paragraph that is only an address is ordinary in a chapter: a translator's donation link is one.
# It is read here as text, and the parser otherwise warns that it looks like something to fetch.
warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = ROOT / ".github" / "body-expected.json"

CONTROLS = re.compile(r"<(select|option|textarea|input|form|button|nav|iframe)\b", re.IGNORECASE)
PARAGRAPH = re.compile(r"<p\b[^>]*>(.*?)</p>", re.IGNORECASE | re.DOTALL)

#: The whole line is words a link to another chapter is made of. Quotes, `!` and `?` rule a line
#: out, so that somebody saying "Next!" is not taken for one. An underscore between two links joins
#: their words, and `\b` sees no edge there, so the edges are spelled out.
NAVIGATION = re.compile(
    r"(?=.*(?<![^\W_])(?:prev(?:ious)?|next|toc|table of contents?|chapter list)(?![^\W_]))"
    r"(?:[^\w\"“”‘’'!?]|_|(?:prev(?:ious)?|next|toc|table of contents?|index|home|main|page|list"
    r"|all|back|last|chapters?|ch|post)(?![^\W_]))+",
    re.IGNORECASE,
)
LABEL = re.compile(
    r"(?:share this:?|like this:?|like loading\W*|share on (?:x|twitter|facebook)\b.*|related(?: posts)?:?"
    r"|e-?mail address:?|username\b.{0,20}|password\W*|remember me|(?:lost|forgot) your password\W*"
    r"|leave a (?:reply|comment)\b.*|post comment|your e-?mail address will not be published\b.*"
    r"|log ?in|log ?in ?(?:/|\||or) ?(?:register|sign ?up)|.{0,20}log ?in to (?:buy|read|unlock)\b.*"
    r"|premium (?:chapter|content)|advertisements?|report(?: (?:chapter|error))?\W*|chapter end"
    r"|if you find any errors\b.*|join [\d,.]+ other subscribers)",
    re.IGNORECASE,
)

#: How many lines may be the same in every chapter. Credits and notes stay under it.
REPEATED = 6


def accepted() -> dict[str, str]:
    """The hosts whose findings are right to be there, each with the reason."""
    return json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}


def lines(body: str) -> list[str]:
    """The text of each paragraph, in order."""
    found = PARAGRAPH.findall(body)
    texts = (BeautifulSoup(p, "html.parser").get_text(" ") for p in found)
    return [line for text in texts if (line := " ".join(text.split()))]


def look(bodies: list[str]) -> list[str]:
    """What does not belong, in words."""
    found = []
    controls = sorted({name.lower() for body in bodies for name in CONTROLS.findall(body)})
    if controls:
        found.append(f"holds {', '.join(f'<{name}>' for name in controls)}")

    chapters = [lines(body) for body in bodies]
    seen = dict.fromkeys(line for chapter in chapters for line in chapter)
    labels = [line for line in seen if NAVIGATION.fullmatch(line) or LABEL.fullmatch(line)]
    if labels:
        found.append(f"has {_quoted(labels)}")

    if len(chapters) >= 3:
        same = set.intersection(*(set(chapter) for chapter in chapters))
        same = [line for line in seen if line in same and len(re.findall(r"\w", line)) >= 4]
        if len(same) > REPEATED:
            found.append(f"repeats {len(same)} lines in every chapter: {_quoted(same)}")
    return found


def _quoted(texts: list[str], most: int = 4) -> str:
    shown = ", ".join(repr(text if len(text) <= 50 else f"{text[:49]}…") for text in texts[:most])
    return shown if len(texts) <= most else f"{shown} and {len(texts) - most} more"


class Result(NamedTuple):
    """What one recording showed. Nothing in either list means that it is as it should be."""

    host: str
    #: What the spec reads differently now, or why it reads nothing.
    changed: list[str]
    #: What does not belong in a chapter.
    junk: list[str]


def check(host: str) -> Result:
    """Read one recorded site again."""
    repository = Repository(ROOT)
    path = repository.spec_path(host)
    if not path.exists():
        return Result(host, [f"recorded, but specs/{path.name} is gone"], [])

    try:
        recording = load(ROOT, host)
        interpreter = Interpreter.load(repository.read(path), recording.fetcher(), root=ROOT)
        novel = interpreter.read_novel(recording.url)
    except Exception as error:
        return Result(host, [f"{type(error).__name__}: {error}"], [])

    chapters = {chapter.id: chapter for chapter in novel.chapters}
    bodies: list[str] = []
    sampled, failures = [], []
    for wanted in recording.expected.get("bodies") or []:
        body = ""
        try:
            if chapter := chapters.get(wanted["id"]):
                body = interpreter.download_chapter(novel, chapter).body or ""
        except Exception as error:
            failures.append(f"chapter {wanted['id']}: {type(error).__name__}: {error}")
        bodies.append(body)
        sampled.append({"id": wanted["id"], "characters": len(body)})

    changed = compare(recording.expected, summarise(novel, sampled))
    # A chapter that could not be read when it was recorded either is no change.
    return Result(host, changed and changed + failures, look(bodies))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument(
        "names", nargs="*", metavar="HOST|SPEC", help="What to read. Every recorded site by default"
    )
    add_part(parser)
    options = parser.parse_args()

    expected = accepted()
    recorded = hosts(ROOT)
    if not recorded:
        print("no recordings found", file=sys.stderr)
        return 1
    asked = [Path(name).stem if name.endswith(".yaml") else name for name in options.names]
    if unknown := sorted(set(asked) - set(recorded)):
        print(f"no recording for {', '.join(unknown)}", file=sys.stderr)
        return 1

    # The largest first. One that is left for the end keeps a single process busy after the others
    # are done, and in this order every part gets its share of them.
    wanted = sorted(set(asked or recorded), key=lambda host: (-size(host), host))[options.part]
    with ProcessPoolExecutor() as pool:
        results = sorted(pool.map(check, wanted))

    problems = {}
    for host, changed, junk in results:
        found = changed + ([] if host in expected else junk)
        # An entry nothing needs any more would hide the next problem at that host.
        if host in expected and not (changed or junk):
            found = [f"named in {EXPECTED.name}, and nothing is wrong with it"]
        if found:
            problems[host] = found
    for host in set(expected) - set(recorded):
        problems[host] = [f"named in {EXPECTED.name}, and there is no recording of it"]

    for host, found in sorted(problems.items()):
        for line in found:
            print(f"{host}: {line}")
    if problems:
        print(f"\n{len(problems)} sites need a look, of {len(results)} that were read")
        return 1
    print(f"ok: {len(results)} of {len(recorded)} recorded sites read as they were recorded")
    return 0


def size(host: str) -> int:
    return path_for(ROOT, host).stat().st_size


if __name__ == "__main__":
    raise SystemExit(main())
