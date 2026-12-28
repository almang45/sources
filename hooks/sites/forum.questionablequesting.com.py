"""Questionable Questing's sign-in, for the forums that are open to members only.

The login is the cookie that a XenForo forum leaves for "Stay logged in", named `user` after the
prefix that the forum's pages declare, `xf_`. The list of threadmarks comes in pages and the cookie
has to go with each of them, which a hook of one request could not do.
"""

from __future__ import annotations

from typing import Any

from sourcelib.core.document import Document

from hooks.lib import cookie_login

SITE = "https://forum.questionablequesting.com/"
COOKIE = "xf_user"

BROWSER_LOGIN = cookie_login.browser_login(f"{SITE}login/", COOKIE)
LOGIN_FORM = cookie_login.login_form(COOKIE, "Leave 'Stay logged in' ticked when you sign in.")


def login(ctx: Any) -> None:
    value = cookie_login.cookie_value(ctx, COOKIE)
    if value:
        cookie_login.send(ctx, "forum.questionablequesting.com", {COOKIE: value})


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take."""
    login(ctx)
    page = Document.from_html(ctx.session.fetch("GET", SITE).text).node
    known = page.select_one("html[data-logged-in]")
    if known is None:
        raise ValueError("the forum's front page has changed, so this login could not be tested")
    if known["data-logged-in"] != "true":
        raise ValueError("the forum did not accept the cookie, which may be wrong or have expired")
