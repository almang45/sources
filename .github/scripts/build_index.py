#!/usr/bin/env python3
"""Write the published site's landing page.

Without one, the site root is a 404 while every file under it serves correctly. A client
fetching `manifest.json` never notices, but anyone who types the URL sees a broken site and has
no way to tell that from a failed deploy.

The page answers what people come for: whether a site is supported, and if not, why. It is
generated rather than committed. Which sites are on it comes from the manifest that was just built, so
it cannot claim anything the release does not carry. What each can do comes from its definition, read
the way the app reads it.

`.github/site/` holds the page itself. To look at it:

    uv run poe manifest -o dist/manifest.json
    uv run python .github/scripts/build_index.py --manifest dist/manifest.json -o dist/index.html
"""

from __future__ import annotations

import argparse
import base64
import html
import json
import re
from collections import Counter
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from sourcelib import Repository
from sourcelib.spec.validate import capabilities

ROOT = Path(__file__).resolve().parents[2]
SITE = ROOT / ".github" / "site"

REPO = "https://github.com/lncrawl/sources"
APP = "https://github.com/lncrawl/lightnovel-crawler"
#: The format is normative in the interpreter's repository, not this one.
FORMAT = "https://github.com/lncrawl/sourcelib/blob/main/docs/format.md"

LANGUAGES = {
    "ar": "Arabic",
    "en": "English",
    "es": "Spanish",
    "fr": "French",
    "id": "Indonesian",
    "ja": "Japanese",
    "ko": "Korean",
    "ms": "Malay",
    "pt": "Portuguese",
    "ru": "Russian",
    "tr": "Turkish",
    "vi": "Vietnamese",
    "zh": "Chinese",
}

HOST = re.compile(r"[a-z0-9-]+(?:\.[a-z0-9-]+)+")


def fill(text: str, values: dict[str, Any]) -> str:
    """Put each value in the place of its `{{name}}`. A name nobody gave a value is an error."""
    return re.sub(r"\{\{(\w+)\}\}", lambda found: str(values[found[1]]), text)


def day(when: date) -> str:
    return f"{when.day} {when:%b %Y}"


def live(entry: dict[str, Any], repository: Repository) -> dict[str, Any]:
    """What the app can do at a site."""
    spec = repository.read(ROOT / entry["file"])
    # The names in the file, which is what the app goes by too.
    can = capabilities(spec, set(spec.hooks) if isinstance(spec.hooks, dict) else set())
    features = [
        name
        for name, has in (
            ("login", can["can_login"]),
            ("comics", spec.has_manga),
            ("mtl", spec.has_mtl),
        )
        if has
    ]
    language = spec.language or ""
    said = "Search by title or paste a link" if can["can_search"] else "Paste a novel's link"
    said += ". Sign in with your account" if can["can_login"] else ""
    said += ". Comics" if spec.has_manga else ""
    said += ". Machine translated" if spec.has_mtl else ""
    said += f". {LANGUAGES.get(language, language)}" if language else ""
    return {
        "kind": "s" if can["can_search"] else "l",
        "features": features,
        "language": language,
        "about": html.escape(f"{said}."),
        "address": spec.base_url or "",
    }


def off(entry: dict[str, Any], hosts: set[str]) -> dict[str, Any]:
    """Why the app does not read a site. A site it moved to is a link, when that one is read."""
    reason = HOST.sub(
        lambda found: f'<a href="#{found[0]}">{found[0]}</a>' if found[0] in hosts else found[0],
        html.escape(entry.get("reason", "")),
    )
    reason = re.sub(r"\d{4}-\d\d-\d\d", r"<time>\g<0></time>", reason)
    return {"kind": "x", "features": [], "language": "", "about": reason, "address": ""}


def row(host: str, entry: dict[str, Any], site: dict[str, Any], ref: str) -> str:
    name = html.escape(host)
    # Only a site that is read is linked. The others are mostly parked, and sell the visit.
    if site["address"].startswith(("https://", "http://")):
        address = html.escape(site["address"])
        shown = f'<a href="{address}" rel="nofollow noopener noreferrer">{name}</a>'
    else:
        shown = name
    # A shallow checkout has no dates.
    updated = entry.get("updated", 0)
    changed = day(datetime.fromtimestamp(updated, UTC)) if updated else ""
    lines = len((ROOT / entry["file"]).read_text(encoding="utf-8").splitlines())
    return (
        f'<tr id="{name}" data-k="{site["kind"]}" data-f="{" ".join(site["features"])}"'
        f' data-g="{html.escape(site["language"])}" data-u="{updated}" data-w="{lines}">'
        f'<th scope="row">{shown}</th><td>{site["about"]}</td><td>{changed}</td>'
        f'<td><a href="{REPO}/blob/{ref}/{html.escape(entry["file"])}">Definition</a></td></tr>'
    )


def build(manifest: dict[str, Any], release: str, site: str) -> str:
    specs, disabled = manifest["specs"], manifest["disabled"]
    repository = Repository(ROOT)
    sites = {host: live(entry, repository) for host, entry in specs.items()}
    sites |= {host: off(entry, set(specs)) for host, entry in disabled.items()}
    entries = {**specs, **disabled}

    today = datetime.now(UTC).date()
    ref = html.escape(release or "main")
    ribbon = ""
    if release:
        address = f"{REPO}/releases/tag/{ref}"
        ribbon = f'<a class="ribbon" href="{address}">Release <b>{ref}</b> {day(today)}</a>'

    kinds = Counter(one["kind"] for one in sites.values())
    features = Counter(name for one in sites.values() for name in one["features"])
    languages = Counter(one["language"] for one in sites.values() if one["language"])
    options = [
        f'<option value="{html.escape(code)}">{html.escape(LANGUAGES.get(code, code))} ({count})</option>'
        for code, count in languages.most_common()
    ]

    texts = {name: (SITE / f"page.{name}").read_text(encoding="utf-8") for name in ("css", "js")}
    font = base64.b64encode((SITE / "archivo.woff2").read_bytes()).decode("ascii")
    return fill(
        (SITE / "page.html").read_text(encoding="utf-8"),
        {
            "css": fill(texts["css"], {"font": font}),
            "js": fill(texts["js"], {"repo": REPO}),
            "repo": REPO,
            "app": APP,
            "format": FORMAT,
            "site": html.escape(site.rstrip("/")),
            "rev": html.escape(str(manifest.get("rev", "unknown"))),
            "date": day(today),
            "ribbon": ribbon,
            "total": f"{len(sites):,}",
            "live": len(specs),
            "off": len(disabled),
            "search": kinds["s"],
            "link": kinds["l"],
            "login": features["login"],
            "comics": features["comics"],
            "mtl": features["mtl"],
            "languages": "".join(options),
            "extending": sum(
                entry.get("extends", "").startswith("base/") for entry in specs.values()
            ),
            "bases": len(manifest["bases"]),
            "hooks": len(manifest["hooks"]),
            "rows": "\n".join(
                row(host, entries[host], sites[host], ref) for host in sorted(entries)
            ),
        },
    )


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", type=Path, required=True)
    ap.add_argument("-o", "--output", type=Path, required=True)
    ap.add_argument("--release", default="", help="the tag being published")
    ap.add_argument("--site", default="https://lncrawl.github.io/sources")
    args = ap.parse_args()

    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    args.output.write_text(build(manifest, args.release, args.site), encoding="utf-8")
    print(f"{args.output} written for rev {manifest.get('rev')}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
