"""Pixiv's sign-in, for the novels that it shows to members only.

A visitor's search for R-18 novels finds none of them. The login is the site's session cookie, and
YAML cannot build a request from a login. A series comes in pages of thirty, and the cookie has to
go with each of them.

A visitor is given a cookie of the same name. A member's starts with the number of the account and
an underscore, so anything else is refused before it is sent.
"""

from __future__ import annotations

import json
import re
from typing import Any

from hooks.lib import cookie_login

COOKIE = "PHPSESSID"
MEMBERS = re.compile(r"\d+_\w+")

BROWSER_LOGIN = cookie_login.browser_login("https://accounts.pixiv.net/login", COOKIE)
LOGIN_FORM = cookie_login.login_form(
    COOKIE, "R-18 works show only if the settings of your account allow them."
)

#: Whether the cookie is a member's. The site's pages for phones ask this.
STATUS = "https://www.pixiv.net/touch/ajax/user/self/status"


def login(ctx: Any) -> None:
    value = cookie_login.cookie_value(ctx, COOKIE)
    if not value:
        return
    if not MEMBERS.fullmatch(value):
        raise ValueError(
            f"This is the '{COOKIE}' cookie of a visitor. Sign in to the site first, and copy it "
            "after that: it then starts with the number of your account."
        )
    cookie_login.send(ctx, "pixiv.net", {COOKIE: value})


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take."""
    login(ctx)
    refused = "the site did not accept the cookie, which may be wrong or have expired"
    try:
        answer = ctx.session.fetch("GET", STATUS).text
    except Exception as error:
        if "HTTP 401" not in str(error):
            raise
        raise ValueError(refused) from error
    try:
        accepted = json.loads(answer)["body"]["user_status"]["is_logged_in"]
    except (ValueError, KeyError, TypeError):
        raise ValueError(
            "the site's answer has changed, so this login could not be tested"
        ) from None
    if not accepted:
        raise ValueError(refused)
