"""Lorenovels' sign-in, for the chapters that are for members.

The site runs the Simple Membership plugin, which keeps a login of its own beside WordPress's: a
cookie named by the same hash as WordPress's cookie. With it the feed and the pages show what the
account's membership opens. YAML cannot build a request from a login.

Where the text is not for the reader, the plugin puts a notice in its place, saying whether that
is for want of a login, of the right membership, or of a renewal. A chapter with such a notice
fails with the site's own words instead of being saved as them.
"""

from __future__ import annotations

from typing import Any

from sourcelib.core.document import Document

from hooks.lib import cookie_login

SIGN_IN = "https://lorenovels.com/membership-login/"
COOKIE = "simple_wp_membership_sec_deab74db1a57a079febb94f49d4bc8cf"

BROWSER_LOGIN = cookie_login.browser_login(SIGN_IN, COOKIE)
LOGIN_FORM = cookie_login.login_form(
    COOKIE,
    "Only a paid membership opens the chapters for members. The site ends a login after two days, "
    "or after two weeks when you tick 'Remember Me'.",
)

#: The plugin's notices, whichever of them it is.
NOTICE = ".entry-content [class*='swpm-'][class*='-msg']"


def login(ctx: Any) -> None:
    value = cookie_login.cookie_value(ctx, COOKIE)
    if value:
        cookie_login.send(ctx, "lorenovels.com", {COOKIE: value})


def check_login(ctx: Any) -> None:
    """Refuse a login that the site does not take. Opens no chapter."""
    login(ctx)
    page = Document.from_html(ctx.session.fetch("GET", SIGN_IN).text).node
    if page.select_one(".swpm-login-widget-logged"):  # the account's name and membership
        return
    if page.select_one(".swpm-login-widget-form"):
        raise ValueError("the site did not accept the cookie, which may be wrong or have expired")
    raise ValueError("the site's sign-in page has changed, so this login could not be tested")


def chapter_body(value: Any, document: Any, ctx: Any) -> Any:
    notice = document.node.select_one(NOTICE)
    if notice is not None:
        words = notice.get_text(" ", strip=True)
        raise ValueError(f"the site did not show this chapter, and says: {words}")
    return value
