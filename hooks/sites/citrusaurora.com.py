"""Citrus Aurora's sign-in, for the chapters that an account has unlocked.

The theme lists every chapter and marks with `premium-block` those that the reader has not
unlocked, which the spec leaves out. With a login the site marks fewer of them, so the same list
gets longer. The login is a cookie, and YAML cannot build a request from a login.

A chapter that is still locked fails instead of being saved as the notice that the site shows.
Nothing here spends coins.
"""

from __future__ import annotations

from typing import Any

from hooks.lib import cookie_login, wordpress_login

SITE = "https://citrusaurora.com/"
COOKIE = "wordpress_logged_in_fc620c918df5d6a835ce666c3c89622c"

BROWSER_LOGIN = cookie_login.browser_login(SITE, COOKIE)
LOGIN_FORM = cookie_login.login_form(COOKIE, wordpress_login.REMEMBER)


def login(ctx: Any) -> None:
    wordpress_login.sign_in(ctx, "citrusaurora.com", COOKIE)


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take. Opens no chapter."""
    login(ctx)
    wordpress_login.check(ctx, SITE)


def chapter_body(value: Any, document: Any, ctx: Any) -> Any:
    wordpress_login.refuse_locked(document, ctx, wordpress_login.MADARA_LOCKED)
    return value
