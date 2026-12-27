"""The chapter list, the chapter text and the synopsis for RanobeLib.

A novel here can have several translations, and each row of the list names the ones that hold that
chapter. A reader follows one of them, so the list keeps to the translation with the most chapters
and falls back to another where it has a gap. That is a count and a comparison, which no selector
makes.

The text and the synopsis come in one of two shapes: markup, or the site editor's own tree of nodes,
in which a paragraph can stand at any depth.

An illustration is a node of that tree which holds no address, only the name of a file. The files
of a chapter are listed beside its text, each with a path on the site, so a picture is a lookup
from one part of the answer into another.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterator
from html import escape
from typing import Any
from urllib.parse import urlencode, urljoin


def toc_items(value: Any, document: Any, ctx: Any) -> list[dict[str, Any]]:
    chapters = json.loads(document.text)["data"]
    seen = Counter(branch.get("branch_id") for row in chapters for branch in _open(row))
    api = str(document.url).split("?")[0].rstrip("/").removesuffix("/chapters")

    rows = []
    for row in chapters:
        branches = [branch.get("branch_id") for branch in _open(row)]
        if not branches:
            continue
        where = {"volume": row["volume"], "number": row["number"]}
        best = max(branches, key=lambda branch: seen[branch])
        if best is not None:
            where["branch_id"] = best
        name = str(row.get("name") or "").strip()
        rows.append(
            {
                "title": f"Глава {row['number']}" + (f". {name}" if name else ""),
                "url": f"{api}/chapter?{urlencode(where)}",
                # Chapters are numbered from one again in each volume.
                "volume": row["volume"],
            }
        )
    return rows


def novel_synopsis(value: Any, document: Any, ctx: Any) -> str:
    return _markup(json.loads(document.text)["data"].get("summary"))


def chapter_body(value: Any, document: Any, ctx: Any) -> str:
    data = json.loads(document.text)["data"]
    # The API is on another host. The paths of the files are the site's own.
    site = str(getattr(ctx.spec, "base_url", "") or "")
    pictures = {
        str(file.get("name")): urljoin(site, str(file["url"]))
        for file in data.get("attachments") or []
        if file.get("url")
    }
    return _markup(data.get("content"), pictures)


def _markup(content: Any, pictures: dict[str, str] | None = None) -> str:
    if isinstance(content, str):
        return content
    return "".join(_blocks(content, pictures or {}))


def _open(row: Any) -> list[Any]:
    """The translations of a row that a visitor may read. One under review answers with nothing."""
    return [branch for branch in row.get("branches") or [] if "moderation" not in branch]


def _blocks(node: Any, pictures: dict[str, str]) -> Iterator[str]:
    if isinstance(node, list):
        for child in node:
            yield from _blocks(child, pictures)
    elif isinstance(node, dict):
        kind = node.get("type")
        children = node.get("content") or []
        if kind == "image":
            for picture in _images(node, pictures):
                yield f"<p>{picture}</p>"
        elif kind == "horizontalRule":
            yield "<hr>"
        elif any(_inline(child) for child in children):
            # Whatever the editor calls a block, one that holds text is a line of the story.
            line = _line(children, pictures)
            if line.strip():
                tag = "h3" if kind == "heading" else "p"
                yield f"<{tag}>{line}</{tag}>"
        else:
            yield from _blocks(children, pictures)


def _inline(node: Any) -> bool:
    return isinstance(node, dict) and ("text" in node or node.get("type") == "hardBreak")


def _line(children: list[Any], pictures: dict[str, str]) -> str:
    parts: list[str] = []
    for child in children:
        if not isinstance(child, dict):
            continue
        kind = child.get("type")
        if kind == "hardBreak":
            parts.append("<br>")
        elif kind == "image":
            parts.extend(_images(child, pictures))
        else:
            parts.append(escape(str(child.get("text") or "")))
    # A break at either end divides nothing, and a line of breaks alone is an empty one.
    while parts and parts[-1] == "<br>":
        parts.pop()
    while parts and parts[0] == "<br>":
        parts.pop(0)
    return "".join(parts)


def _images(node: Any, pictures: dict[str, str]) -> Iterator[str]:
    """One node can hold several pictures. Each names a file of the chapter."""
    for image in (node.get("attrs") or {}).get("images") or []:
        address = pictures.get(str(image.get("image"))) if isinstance(image, dict) else None
        if address:
            yield f'<img src="{escape(address)}">'
