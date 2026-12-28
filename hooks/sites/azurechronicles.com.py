"""Azure Chronicles' sign-in, for the chapters that an account has unlocked.

The novel page lists every chapter, with a padlock on those that are locked, which the spec leaves
out. The site's own script takes the padlock off a chapter once it is unlocked. The login is a
cookie, and YAML cannot build a request from a login.

A chapter that is still locked fails with that as the reason. Nothing here spends coins.
"""

from __future__ import annotations

from typing import Any

from hooks.lib import cookie_login, wordpress_login

SITE = "https://azurechronicles.com/"
COOKIE = "wordpress_logged_in_413e74fdac7bbac9a36f195bd3cce7ab"

BROWSER_LOGIN = cookie_login.browser_login(f"{SITE}login/", COOKIE)
LOGIN_FORM = cookie_login.login_form(COOKIE, wordpress_login.REMEMBER)


def login(ctx: Any) -> None:
    wordpress_login.sign_in(ctx, "azurechronicles.com", COOKIE)


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take. Opens no chapter."""
    login(ctx)
    wordpress_login.check(ctx, SITE)


def chapter_body(value: Any, document: Any, ctx: Any) -> Any:
    if not value:  # the box that offers to unlock a chapter stands in place of its text
        wordpress_login.refuse_locked(document, ctx, "#acl-overlay #acl-msg")
    return value
