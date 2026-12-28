"""The Archive's sign-in, for the works that are shown to its members only.

A work can be restricted to people with an account, and then every page of it sends a visitor to
the sign-in page. The login is a cookie, and YAML cannot build a request from a login.

The cookie is the one that "Remember Me" leaves, `remember_user_token`. The other one, of the
session, is given to visitors too, so it does not say that anybody signed in. The Archive signs
out whoever comes without a second cookie, `user_credentials`, which says nothing but that there
is a login, so it is sent beside the first. Both are named in the Archive's own source code.
"""

from __future__ import annotations

from typing import Any
from urllib.parse import urlsplit

from sourcelib.core.document import Document

from hooks.lib import cookie_login

SITE = "https://archiveofourown.org/"
SIGN_IN = f"{SITE}users/login"
COOKIE = "remember_user_token"

BROWSER_LOGIN = cookie_login.browser_login(SIGN_IN, COOKIE)
LOGIN_FORM = cookie_login.login_form(
    COOKIE, "Tick 'Remember Me' when you sign in. The Archive leaves no such cookie without it."
)


def login(ctx: Any) -> None:
    value = cookie_login.cookie_value(ctx, COOKIE)
    if value:
        cookie_login.send(ctx, "archiveofourown.org", {COOKIE: value, "user_credentials": "1"})


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take."""
    login(ctx)
    page = Document.from_html(ctx.session.fetch("GET", SITE).text).node.select_one("body[class]")
    if page is None or not {"logged-in", "logged-out"} & set(page["class"]):
        raise ValueError("the Archive's front page has changed, so this login could not be tested")
    if "logged-in" not in page["class"]:
        raise ValueError("the Archive did not accept the cookie, which may be wrong or expired")


def check_response(response: Any, ctx: Any) -> str | None:
    """Say why a work sent the reader to another page, which has no title and no chapters."""
    path = urlsplit(str(response.url)).path.rstrip("/")
    if path not in ("/users/login", "/lost_cookie"):
        return None
    if ctx.state.get("credentials"):
        return "the Archive did not accept the login, which may have expired"
    return "the Archive shows this work only to people who have signed in"
