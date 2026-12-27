"""LNMTL's chapter list, which the novel page ships as data and renders with Vue, and its sign-in.

The chapter table in the served markup is the template rather than the result: its rows read
`<a href="{{ chapter.site_url }}">`, the literal placeholder, so nothing declarative can select a
chapter out of it.

What the page does carry is the bootstrap the component starts from — `lnmtl.volumes = [...]`, one
entry per volume — and the component then asks `/chapter?volumeId=<id>&page=<n>` for the rows. That
is two levels of walk, a page count per volume nested inside a list of volumes, and `paginate`
describes one. Hence a hook.

Both facts were read off the page and its own `volume-chapters` bundle, which spells the request as
`$http.get(route, {page, volumeId})`.

An account is for comments and for the glossary. Every chapter tried was open without one, so a
crawl does not sign in. An application may make a crawl of each chapter, and would post the password
once for each of them. Only testing a login signs in.
"""

from __future__ import annotations

import json
import re
from typing import Any

from sourcelib.core.document import Document

VOLUMES = re.compile(r"lnmtl\.volumes\s*=\s*")

#: Where the component sends its request. The page assigns the same value to a `route` variable, but
#: as a bare string rather than as a property of the bootstrap object, so it is not worth reading.
CHAPTERS = "/chapter"

SIGN_IN = "https://lnmtl.com/auth/login"

#: What an application says where it asks for the login.
LOGIN_FORM = {
    "help": "The email address and the password of your account. Every chapter here can be read "
    "without one, so your downloads do not sign in.",
}


def login(ctx: Any) -> None:
    """Do nothing, since no chapter needs a login. Being here says that the site has one."""


def check_login(ctx: Any) -> None:
    """Sign in, and refuse a login that the site does not take."""
    credentials = ctx.state["credentials"]
    email, password = credentials["username"].strip(), credentials["password"]
    if "@" not in email:
        raise ValueError("this site signs in with an email address, not with a name")
    token = _page(ctx.session.fetch("GET", SIGN_IN)).select_one("form input[name=_token]")
    if token is None:
        raise ValueError("the site's sign-in page has changed, so this login could not be tested")
    form = {"_token": token.get("value", ""), "email": email, "password": password}
    # Refused, it sends the reader back to where they came from. Without a `Referer` that is the
    # front page, which does not say why.
    answer = _page(ctx.session.fetch("POST", SIGN_IN, form=form, headers={"Referer": SIGN_IN}))
    if answer.select_one("a[href*='/auth/logout']"):
        return
    if answer.select_one("input[name=password]") is None:
        raise ValueError("the site did not say whether it took this login")
    reason = answer.select_one(".has-error .help-block, .alert-danger")
    raise ValueError(reason.get_text(" ", strip=True) if reason else "the site refused this login")


def toc_items(value: Any, document: Any, ctx: Any) -> list:
    origin = str(getattr(document, "url", "") or "").split("/novel/")[0]
    rows = []
    for volume in _volumes(getattr(document, "text", "") or ""):
        rows.extend(_volume_rows(volume, origin, ctx))
    return rows


def _volume_rows(volume: dict, origin: str, ctx: Any) -> list:
    number = volume.get("number")
    rows: list = []
    page, last = 1, 1
    while page <= last:
        answer = json.loads(
            ctx.session.fetch("GET", f"{origin}{CHAPTERS}?volumeId={volume['id']}&page={page}").text
        )
        last = int(answer.get("last_page") or 1)
        for chapter in answer.get("data") or []:
            if chapter.get("site_url"):
                rows.append(
                    {
                        "title": chapter.get("title") or "",
                        "url": chapter["site_url"],
                        "volume": number,
                    }
                )
        page += 1
    return rows


def _volumes(markup: str) -> list:
    found = VOLUMES.search(markup)
    if not found:
        raise ValueError("the novel page carries no volume list")
    volumes, _ = json.JSONDecoder().raw_decode(markup[found.end() :])
    return [volume for volume in volumes if volume.get("id")]


def _page(response: Any) -> Any:
    return Document.from_html(response.text, url=response.url).node
