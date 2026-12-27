"""UAA's sign-in, the chapters a reader may open, and telling a chapter from a notice.

Each row of the chapter list says who may read it. A visitor is listed the chapters marked for
visitors, and a login adds those marked for members. A row with any other mark is left out, since
nothing here pays for a chapter. YAML has no `if` to list by whether there is a login, which is
the `toc.items` point. The rows of a novel in volumes stand under their volume's heading, and rows
from a hook need their volumes from a hook too, which is the `toc.volumes` point.

The site's login form asks for a picture puzzle, so a name and a password cannot sign in from
here. The login is the site's own `token` cookie instead: sign in to the site in a browser, copy
the value of the cookie named `token`, and give it as the password with `token` as the username.
A request can carry a cookie only as a header, which YAML cannot build from a login. That is the
`chapter.request` point.

A page that holds a notice in place of the chapter is refused instead of being saved. A visitor
gets only a few chapters a day: after five from one address, every chapter marked for visitors
asked for a login, on three novels. The site gives an account some free chapters a day and then
asks for coins, and those chapters fail with the site's reason. An account with automatic payment
turned on is charged by the site itself when a page is opened, so turn that off to spend nothing.

The reasons are the codes of the page's own `UAA_LIMIT`. Zero is a chapter, and one is a page
that wants a login. The others are named as the site's reader script names them.
"""

from __future__ import annotations

import re
from typing import Any
from urllib.parse import urljoin, urlsplit

from sourcelib.core.document import Document

LIMIT_CODE = re.compile(r"window\.UAA_LIMIT\s*=\s*\{\s*code\s*:\s*(-?\d+)")

VISITORS, MEMBERS = "游客", "注册会员"

HOW_TO_SIGN_IN = (
    "Sign in to the site in a browser, and give the value of its 'token' cookie as the "
    "password, with 'token' as the username"
)

#: For an application that can open a browser for the reader: the page to sign in on, the cookie to
#: take as the password once they have, and the username to give with it.
BROWSER_LOGIN = {"url": "https://www.uaa.com/", "cookie": "token", "username": "token"}

#: What an application asks for when the reader gives the login by hand.
LOGIN_FORM = {
    "password": "Value of the 'token' cookie",
    "help": "Sign in to the site in your browser and copy the cookie named 'token'.",
    "usernames": {"token": "Your account"},
}

#: The reader's own page. A visitor gets it too, with no number after "ID".
MEMBER_PAGE = "https://www.uaa.com/member/center"

#: Why the page holds no chapter, by the code the site's reader acts on.
REFUSED = {
    -1: "the site tried to buy this chapter with the account's coins and could not",
    1: "the site did not accept the login. The token may have expired: copy a new one",
    3: "the account's free chapters for today are used up, and it has no coins for this one",
    4: "the account's free chapters for today are used up, and the site asks coins for this one",
    478: "the site asks for a puzzle first. Open a chapter in a browser, answer it, and try again",
}


def login(ctx: Any) -> None:
    """Refuse a login that is not a token. The token itself is read by `_token`."""
    _token(ctx)


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take. Opens no chapter, so it uses up none."""
    page = chapter_request(MEMBER_PAGE, ctx)
    number = page.node.select_one("#ctUid")
    if number is None:
        raise ValueError("the site's member page has changed, so this login could not be tested")
    if not number.get_text(strip=True):
        raise ValueError("the site did not accept the token, which may be wrong or have expired")


def toc_items(value: Any, document: Any, ctx: Any) -> list[dict[str, Any]]:
    open_to = {VISITORS, MEMBERS} if _token(ctx) else {VISITORS}
    rows: list[dict[str, Any]] = []
    volumes: list[dict[str, str]] = []
    heading = ""
    listed = 0
    # Both in one selection, which comes in the order of the page.
    for row in document.node.select("#ndcBody .ndc-vol__t, #ndcBody a.ndc-row[href]"):
        if row.name != "a":
            heading = row.get_text(strip=True)
            continue
        listed += 1
        mark = row.select_one(".ndc-acc")
        if mark is None or mark.get_text(strip=True) not in open_to:
            continue
        name = row.select_one(".ndc-name")
        title = row.get("title") or (name.get_text(strip=True) if name else "")
        if heading:  # the first chapter listed under it, so a volume with none is left out
            volumes.append({"title": heading})
            heading = ""
        entry: dict[str, Any] = {"title": title, "url": urljoin(str(document.url), row["href"])}
        if volumes:
            entry["volume"] = len(volumes)
        rows.append(entry)
    if listed and not rows and MEMBERS not in open_to:
        raise ValueError(f"every chapter of this novel needs an account. {HOW_TO_SIGN_IN}")
    ctx.state["uaa/volumes"] = volumes
    return rows


def toc_volumes(value: Any, document: Any, ctx: Any) -> list[dict[str, str]]:
    return ctx.state.get("uaa/volumes", [])


def chapter_request(target: Any, ctx: Any) -> Document:
    token = _token(ctx)
    # The token is the account itself, so it goes to the site alone, whatever host a row names.
    host = (urlsplit(str(target)).hostname or "").lower()
    ours = host == "uaa.com" or host.endswith(".uaa.com")
    headers = {"cookie": f"token={token}"} if token and ours else {}
    response = ctx.session.fetch("GET", str(target), headers=headers)
    return Document.from_html(response.text, url=response.url, headers=response.headers)


def chapter_body(value: Any, document: Any, ctx: Any) -> Any:
    found = LIMIT_CODE.search(document.text)
    code = int(found.group(1)) if found else 0
    if code == 0:
        return value
    if code == 1 and not _token(ctx):
        # Also what a chapter marked for visitors answers, once a few were read that day.
        raise ValueError(f"the site asks for a login to show this chapter. {HOW_TO_SIGN_IN}")
    raise ValueError(REFUSED.get(code) or f"the site refused this chapter, with its code {code}")


def _token(ctx: Any) -> str:
    credentials = ctx.state.get("credentials")
    if not credentials:
        return ""
    if credentials["username"].strip().lower() != "token":
        raise ValueError(
            "This source cannot sign in with a name and a password, because the site asks for a "
            f"picture puzzle. {HOW_TO_SIGN_IN}."
        )
    token = credentials["password"].strip()
    if token.lower().startswith("token="):
        token = token[len("token=") :]
    if not token or any(mark in token for mark in "; \t\r\n"):
        raise ValueError("The password is not a token. Give only the value of the 'token' cookie.")
    return token
