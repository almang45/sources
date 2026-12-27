"""Open the pull request for a draft, and answer the issue that asked for it.

The draft comes from a job that read a website, so nothing in it is trusted: only the two files a
draft can have are taken, and its text is only ever printed inside a code block.

An issue is closed only when something else covers it: the site is supported, or an older request
asks for the same site. A site that is turned off, did not open or could not be read stays open.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

from reporting import code_block, folded, plain

ROOT = Path(__file__).resolve().parents[2]
REPO = os.environ["GITHUB_REPOSITORY"]
HOME = f"https://github.com/{REPO}"
LINK = re.compile(r"https?://[^\s<>\"'()\[\]]+")

ANSWERS = {
    "no-link": "### 🔗 I need a link\n\nEdit the request to add the link of one novel, not the "
    "front page of the site. Then remove the `new source` label and add it again.",
    "known": "### ✅ {host} is already supported\n\nI am closing this, because there is nothing to "
    f"add. If the site does not work for you, [report it]({HOME}/issues/new?template="
    "broken-source.yml) with the link of a novel that shows the problem.",
    "disabled": "### 💤 {host} is turned off\n\nIt was supported before. If it works in your "
    "browser, say so here, and somebody can turn it on again.\n\n{why}",
    "duplicate": "### 🔁 Already requested in #{older}\n\nI am closing this, so that **{host}** is "
    "followed in one place. Comment here if that is wrong.",
    "unread": "### ✍️ {host} needs somebody to write it\n\nNo template fits, and I could not work "
    "it out from the pages. "
    f"[How to write one]({HOME}/blob/main/docs/adding-a-source.md), also "
    f"[with an AI tool]({HOME}#with-an-ai-tool).\n\n{{log}}",
    "unreachable": "### 🌐 GitHub could not open {host}\n\n**The site may be fine.** Many sites "
    "refuse GitHub's machines and work at home. On your own computer, this does the same job:"
    "\n\n{command}\n\nTo try again from here, remove the `new source` label and add it again."
    "\n\n{log}",
    "drafted": "### ✅ I drafted {host}\n\n{link}\n\nIt is added once somebody has checked it.",
    "partly": "### 🟡 I drafted a part of {host}\n\n{link}\n\nA template reads it, but some fields "
    "are missing. Somebody has to finish it.",
    "built": "### 🟡 I worked out a draft for {host}\n\n{link}\n\nNo template fits this site, so "
    "somebody has to check it with care.",
    "waiting": "### ⏳ A draft for {host} is waiting already\n\n{link}",
}

BODIES = {
    "drafted": "A template reads this site. Before merging, read the chapter titles and one "
    "chapter: a wrong list looks fine as a number.",
    "partly": "**Some fields could not be read. This needs work before it is merged.**",
    "built": "**No template fits this site, so the selectors were worked out by rules.** Check the "
    "chapter list and one chapter before merging.",
}


def call(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, check=check)


def comment(status: str, result: dict[str, Any], **values: str) -> str:
    """What to tell whoever asked. Short, with everything long behind a click."""
    report = str(result.get("report") or "")
    link = result.get("url")
    command = ""
    if isinstance(link, str) and LINK.fullmatch(link):
        # In single quotes, which a link cannot hold, so a shell reads no part of it as a command.
        command = code_block(f"SOURCELIB_BROWSER=headed uv run poe draft '{link}'", "bash")
    return ANSWERS[status].format(
        host=result.get("host", ""),
        command=command,
        log=folded("What I tried", report) if report else "",
        why=folded("Why it was turned off", report) if report else "",
        **values,
    )


def describe(result: dict[str, Any], issues: list[str]) -> str:
    """The body of the pull request."""
    parts = [BODIES[result["status"]]]
    if doubts := [plain(doubt) for doubt in result.get("doubts") or []][:10]:
        parts.append("**Look at these first**\n\n" + "\n".join(f"- [ ] {d}" for d in doubts))
    if result["status"] == "built":
        host, link = result["host"], str(result.get("url"))
        if LINK.fullmatch(link):
            command = f"uv run poe read specs/{host}.yaml '{link}'"
            parts.append(f"To see the list and the text:\n\n{code_block(command, 'bash')}")
    parts.append(folded("What it read", result.get("report") or ""))
    parts += [f"Closes #{issue}" for issue in issues]
    return "\n\n".join(parts)


def same_site(host: str, issue: str) -> list[str]:
    """Older open requests for *host*, the oldest first."""
    if not issue:
        return []
    listed = call(
        *("gh", "issue", "list", "--repo", REPO, "--state", "open", "--label", "new source"),
        *("--limit", "500", "--json", "number,body"),
    )
    found = []
    for other in json.loads(listed.stdout):
        links = [
            link for link in LINK.findall(other["body"] or "") if urlsplit(link).path.strip("/")
        ]
        name = (urlsplit(links[0]).hostname or "").removeprefix("www.") if links else ""
        if name == host and other["number"] < int(issue):
            found.append(str(other["number"]))
    return sorted(found, key=int)


def open_pull_request(result: dict[str, Any], files: Path, issues: list[str]) -> tuple[str, str]:
    """The answer to give, and the link that goes with it."""
    host, status = result["host"], result["status"]
    names = [f"specs/{host}.yaml", f"fixtures/{host}/recording.json.gz"]
    if not (files / names[0]).is_file():
        raise SystemExit("the draft has no spec")
    branch = f"draft/{host}"
    compare = f"[Open the pull request]({HOME}/compare/main...{branch}?expand=1)"
    if call("git", "ls-remote", "--heads", "origin", branch).stdout:
        listed = call(
            *("gh", "pr", "list", "--repo", REPO, "--head", branch, "--state", "open"),
            *("--json", "url", "--jq", ".[0].url"),
            check=False,
        )
        return "waiting", listed.stdout.strip() or compare

    call("git", "switch", "-c", branch)
    for name in names:
        if (files / name).is_file():
            target = ROOT / name
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes((files / name).read_bytes())
            call("git", "add", "--", name)
    call("git", "commit", "-m", f"Add {host}")
    call("git", "push", "origin", branch)
    # A push made with a workflow's own token starts no other workflow. Asking for one does.
    call("gh", "workflow", "run", "validate.yml", "--repo", REPO, "--ref", branch, check=False)

    created = call(
        *("gh", "pr", "create", "--repo", REPO, "--base", "main", "--head", branch),
        *("--title", f"Add {host}", "--body", describe(result, issues)),
        # What a template reads is ready for a look. The rest is not ready to merge by accident.
        *(() if status == "drafted" else ("--draft",)),
        check=False,
    )
    if created.returncode == 0:
        return status, created.stdout.strip()
    # A repository setting decides whether a workflow may open pull requests.
    print(created.stderr)
    return status, compare


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("draft", type=Path)
    parser.add_argument("--issue", default="")
    args = parser.parse_args()

    result = json.loads((args.draft / "result.json").read_text(encoding="utf-8"))
    host, status = result.get("host", ""), result["status"]
    if host and not re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host):
        raise SystemExit(f"not a host: {host!r}")
    if args.issue and not args.issue.isdigit():
        raise SystemExit("not an issue number")

    older = same_site(host, args.issue) if host else []
    values = {}
    if status in BODIES:
        issues = [*older, args.issue] if args.issue else []
        status, values["link"] = open_pull_request(result, args.draft / "files", issues)
    elif older and status != "known":
        status, values["older"] = "duplicate", older[0]

    text = comment(status, result, **values)
    print(text)
    if args.issue:
        call("gh", "issue", "comment", args.issue, "--repo", REPO, "--body", text)
        if status in ("known", "duplicate"):
            call("gh", "issue", "close", args.issue, "--repo", REPO, "--reason", "not planned")


if __name__ == "__main__":
    main()
