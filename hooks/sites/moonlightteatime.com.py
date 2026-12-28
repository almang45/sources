"""Moonlight Tea Time's sign-in, for the chapters that an account has bought.

The site keeps its token in a cookie, and needs it in two places. The list comes from an API on
another host, which reads the token from a header and says of each chapter whether the reader has
bought it. The text is in the chapter's page, which reads the token from the cookie. YAML cannot
build either from a login, and the header is the `toc.request` point.

An API that does not know a token answers the list as if to a visitor, and the bought chapters
would be missing without a word. So the account is asked for first, which refuses such a token.
Nothing here spends coins.
"""

from __future__ import annotations

from typing import Any

from sourcelib.core.document import Document

from hooks.lib import cookie_login

API = "https://moonlight-teatime-production.up.railway.app/api"
COOKIE = "token"

BROWSER_LOGIN = cookie_login.browser_login("https://moonlightteatime.com/login", COOKIE)
LOGIN_FORM = cookie_login.login_form(COOKIE, "A login of this site lasts seven days.")


def login(ctx: Any) -> None:
    value = cookie_login.cookie_value(ctx, COOKIE)
    if value:
        cookie_login.send(ctx, "moonlightteatime.com", {COOKIE: value})


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take. Buys nothing."""
    try:
        ctx.session.fetch("GET", f"{API}/auth/profile", headers=_headers(ctx))
    except Exception as error:
        if "HTTP 401" not in str(error):
            raise
        raise ValueError(
            "the site did not accept the token, which may be wrong or have expired"
        ) from error


def toc_request(target: Any, ctx: Any) -> Document:
    headers = _headers(ctx)
    if headers:
        check_login(ctx)
    url = f"{API}/novels/{ctx.vars['slug']}/chapters"
    response = ctx.session.fetch("GET", url, headers=headers)
    return Document(url=response.url, text=response.text, headers=response.headers)


def _headers(ctx: Any) -> dict[str, str]:
    token = cookie_login.cookie_value(ctx, COOKIE)
    return {"authorization": f"Bearer {token}"} if token else {}
