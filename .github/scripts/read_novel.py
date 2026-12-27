#!/usr/bin/env python3
"""Show what a spec reads on a live novel: the chapter list, and how chapters start and end.

`try` says whether each field found something, and prints the opening words of a chapter. What is
usually wrong is further down: a menu among the chapters, a list one page short, adverts under the
text. This prints the parts that show it.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

from bs4 import BeautifulSoup
from sourcelib import CrawlError, Interpreter, Repository
from sourcelib.net.scraper import ScraperFetcher
from sourcelib.tools.fixtures import KeptFetcher

ROOT = Path(__file__).resolve().parents[2]

#: Chapter rows shown at each end of the list.
ROWS = 5
#: Paragraphs shown at each end of a chapter.
EDGE = 4


def paragraphs(body: str) -> list[str]:
    """The text of each paragraph, with a picture shown as its address."""
    soup = BeautifulSoup(body, "html.parser")
    for image in soup.find_all("img"):
        image.replace_with(f"[image {image.get('src')}]")
    blocks = soup.find_all("p") or [soup]
    return [text for block in blocks if (text := " ".join(block.get_text(" ").split()))]


def number(title: str) -> int | None:
    found = re.search(r"\d+", title)
    return int(found.group()) if found else None


def show_list(chapters: list[Any]) -> None:
    print(f"\n{len(chapters)} chapters")
    for index, chapter in enumerate(chapters, 1):
        if index <= ROWS or index > len(chapters) - ROWS:
            print(f"  {index:>5}  {chapter.title}  {chapter.url}")
        elif index == ROWS + 1:
            print("    ...")

    repeated = len(chapters) - len({chapter.url for chapter in chapters})
    if repeated:
        print(f"  look: {repeated} row(s) repeat an address already in the list")
    numbers = [n for chapter in chapters if (n := number(chapter.title)) is not None]
    jumps = [
        f"{a} to {b}" for a, b in zip(numbers, numbers[1:], strict=False) if b - a not in (0, 1)
    ]
    if jumps:
        more = f" and {len(jumps) - 5} more" if len(jumps) > 5 else ""
        print(f"  look: the numbers in the titles jump, {', '.join(jumps[:5])}{more}")


def show_chapter(position: int, title: str, body: str, whole: bool) -> None:
    texts = paragraphs(body)
    print(f"\nchapter {position}: {title}  ({len(texts)} paragraphs, {len(body)} characters)")
    if whole or len(texts) <= EDGE * 2:
        shown = texts
    else:
        shown = [*texts[:EDGE], f"... {len(texts) - EDGE * 2} more ...", *texts[-EDGE:]]
    for text in shown:
        print(f"  | {text if whole or len(text) <= 300 else text[:299] + '…'}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.partition("\n")[0])
    parser.add_argument("spec", type=Path, help="specs/<host>.yaml")
    parser.add_argument("url", help="A novel on that host")
    parser.add_argument(
        "--chapter",
        type=int,
        action="append",
        metavar="N",
        help="Print the Nth chapter whole. Repeat for more. "
        "Without it, the ends of the first, middle and last",
    )
    parser.add_argument("--pages", type=Path, metavar="FILE", help="The file `try --pages` keeps")
    options = parser.parse_args()

    path = options.spec.resolve()
    repository = Repository(ROOT)
    pace = repository.pace(path)
    with ScraperFetcher(origin=pace.origin, rate_limit=pace.rate_limit) as live:
        fetcher = KeptFetcher(live, options.pages) if options.pages else live
        try:
            interpreter = Interpreter.load(repository.read(path), fetcher, root=ROOT)
            novel = interpreter.read_novel(options.url)
            print(novel.title)
            chapters = novel.chapters
            show_list(chapters)

            count = len(chapters)
            wanted = options.chapter or sorted({1, (count + 1) // 2, count})
            for position in wanted:
                if not 1 <= position <= count:
                    print(f"\nthere is no chapter {position}", file=sys.stderr)
                    return 1
                chapter = interpreter.download_chapter(novel, chapters[position - 1])
                body = chapter.body or ""
                show_chapter(position, chapter.title, body, whole=bool(options.chapter))
        except CrawlError as error:
            print(f"\n{error}", file=sys.stderr)
            return 1
        finally:
            if options.pages:
                fetcher.save()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
