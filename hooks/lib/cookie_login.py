"""A login that is one of the site's own cookies, copied from the reader's browser.

Many sites cannot be signed in to with a name and a password from here: the form asks for a puzzle,
or signing in for every chapter would post the password each time. Their browser keeps a cookie
that stands for the account, and that is the login: the cookie's value is the password, and
`cookie` is the username.

`send` keeps the cookies with the crawl, so that every page asked for has them, the later pages of
a list too. A `*.request` hook can put a cookie on the first page only. They go to the site they
are given for and to its subdomains, and end with the crawl.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

USERNAME = "cookie"


def browser_login(url: str, name: str) -> dict[str, str]:
    """`BROWSER_LOGIN` for a site whose login is the cookie *name*, and that signs in at *url*."""
    return {"url": url, "cookie": name, "username": USERNAME}


def login_form(name: str, note: str = "") -> dict[str, Any]:
    """`LOGIN_FORM` for the same."""
    return {
        "password": "Value of the login cookie",
        "help": f"Sign in to the site in your browser and copy the cookie named '{name}'. "
        "Do not sign out there afterwards, because that can end this login too.",
        "note": note,
        "usernames": {USERNAME: "Your account"},
    }


def cookie_value(ctx: Any, name: str) -> str:
    """The value of the cookie *name* that the reader gave, or nothing without a login."""
    credentials = ctx.state.get("credentials")
    if not credentials:
        return ""
    if credentials["username"].strip().lower() != USERNAME:
        raise ValueError(
            "This source signs in with a cookie, not with a name and a password. Sign in to the "
            f"site in a browser, and give the value of its '{name}' cookie as the password, with "
            f"'{USERNAME}' as the username."
        )
    value = credentials["password"].strip()
    if value.startswith(f"{name}="):
        value = value[len(name) + 1 :]
    if not value or any(mark in value for mark in "; \t\r\n"):
        raise ValueError(
            f"The password is not the value of one cookie. Give only that of '{name}'."
        )
    return value


def send(ctx: Any, host: str, cookies: Mapping[str, str]) -> None:
    """Send *cookies* with every request of this crawl to *host* and its subdomains."""
    # Not a part of `ctx` that the format promises: the session of the scraper behind it. Every
    # application so far has it. This is the one place to change if that ends.
    session = getattr(ctx.session, "session", None)
    if not hasattr(session, "set_cookie"):
        raise ValueError("This application cannot sign in to a site with a cookie")
    for name, value in cookies.items():
        session.set_cookie(name, value, domain=host)
