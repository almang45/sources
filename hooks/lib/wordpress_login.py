"""The login of a WordPress site, which is the cookie `wordpress_logged_in_<hash>`.

The hash is the MD5 of the address the site was set up with, `url` in the answer of `/wp-json/`.
`/wp-login.php?reauth=1` also names the cookie, in the headers that clear it. The site leaves the
cookie in a browser for two weeks when "Remember Me" is ticked, and only until it closes otherwise.
"""

from __future__ import annotations

from typing import Any

from sourcelib.core.document import Document

from hooks.lib import cookie_login

REMEMBER = "Tick 'Remember Me' when you sign in, or the site forgets you when the browser closes."

#: What the coin add-on of the Madara theme puts in place of a chapter that was not bought.
MADARA_LOCKED = ".reading-content .content-blocked, .reading-content .premium-block"


def sign_in(ctx: Any, host: str, name: str) -> None:
    """Send the reader's cookie *name* to *host*. Does nothing without a login."""
    value = cookie_login.cookie_value(ctx, name)
    if value:
        cookie_login.send(ctx, host, {name: value})


def check(ctx: Any, url: str) -> None:
    """Refuse a login that the site does not take, by the front page at *url*."""
    page = Document.from_html(ctx.session.fetch("GET", url).text).node.select_one("body[class]")
    if page is None:
        raise ValueError("the site's front page has changed, so this login could not be tested")
    # WordPress itself puts this class on the pages of somebody who is signed in.
    if "logged-in" not in page["class"]:
        raise ValueError("the site did not accept the cookie, which may be wrong or have expired")


def refuse_locked(document: Any, ctx: Any, css: str) -> None:
    """Refuse a page with what matches *css*, which the site shows in place of a chapter."""
    if document.node is None or document.node.select_one(css) is None:
        return
    if ctx.state.get("credentials"):
        raise ValueError(
            "the site keeps this chapter locked. Your account has not unlocked it, or your login "
            "has expired"
        )
    raise ValueError("this chapter is locked, and no login was given")
