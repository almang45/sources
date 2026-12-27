"""Showing text from a website or a pull request in a comment, without it being read as markdown."""

from __future__ import annotations

import re

#: A comment holds 65,536 characters.
MAX_CHARS = 12_000


def code_block(text: str, language: str = "text") -> str:
    """*text* as it is. Inside a block nothing links, mentions anybody or closes the block."""
    text = re.sub(r"[^\S\n]|[\x00-\x09\x0b-\x1f\x7f]", " ", str(text))
    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + "\n… cut"
    longest = max((len(run) for run in re.findall(r"`+", text)), default=0)
    fence = "`" * max(3, longest + 1)
    return f"{fence}{language}\n{text}\n{fence}"


def folded(summary: str, text: str) -> str:
    """*text* in a block that opens with a click, so that the comment itself stays short."""
    return f"<details><summary>{summary}</summary>\n\n{code_block(text)}\n</details>"


def plain(text: str) -> str:
    """One line without anything markdown acts on: no link, mention, image or HTML."""
    text = re.sub(r"[^\w ,.'()/%-]", "", str(text)).replace("_", " ")
    return re.sub(r"\.(?=\S)", " ", text)[:200]
