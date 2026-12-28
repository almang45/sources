---
name: write-hook
description: Write the Python escape hatch for a site that cannot be described as data — when a hook is justified, the signature and context, where the file goes, and the import rule CI enforces. Use when working in hooks/ or when a spec needs an if, arithmetic, decryption or a protocol the format does not model.
---

# Writing a hook

A hook is Python in a repository of data, so it is the last resort and gets a closer review. Read section 9 of the
[Source Definition Format](https://github.com/lncrawl/sourcelib/blob/main/docs/format.md) before you write one: it
is the contract.

## 1. Make sure you need it

| You want to                              | YAML does it with                                                          |
| ---------------------------------------- | -------------------------------------------------------------------------- |
| find a list that is not on the page      | `toc.request.from`, which tries several requests                           |
| read JSON, or HTML inside JSON           | `json`, or `json` with `css`                                               |
| read data a script assigns               | `regex` up to the `=`, and `json` for the path                             |
| read every entry of a list               | `*` in the path: `genres.*.name`                                           |
| use an id or a token from another page   | `vars`, with a request of its own if needed                                |
| build an address out of ids              | `const`: `{origin}/novel/{vars.dir}/{item.chapter_id}`. See `specs/renovels.org.yaml` |
| page from zero, or by the first row      | `first: 0`, or `step` set to a page size the site returns in full          |

A hook is right for decryption, for a value that needs an `if` or arithmetic, for paging by a start and an end, or
where only the answer knows the next address, and for a step that needs a `{vars}` or `{query}` value in its arguments.

Look in `hooks/shared/` first. If five or more sites need the same thing, the format is missing a feature: say so
instead of writing another copy.

## 2. Put it in the right place

| It serves      | Path                     |
| -------------- | ------------------------ |
| one host       | `hooks/sites/<host>.py`  |
| several hosts  | `hooks/shared/<name>.py` |
| other hooks    | `hooks/lib/<name>.py`    |

**A hook must not import from `hooks/sites/`.** The loader refuses it, and so does CI.

**A hook imports only what `HOOK_IMPORTS` in `.github/scripts/check_layout.py` lists**: text, codecs, parsing,
`bs4`, `Crypto`, parts of `sourcelib`, and other hooks. Every installed app runs a hook, so it never opens a file,
starts a program or makes a client of its own: a request goes through `ctx.session`. `poe layout` also refuses
`eval`, `exec`, `open` and dunder attributes. A module the list lacks is added to it in the same pull request.

If a base needs the hook, put it in `hooks/shared/` and bind it in the base.

## 3. Write it

- The function's name is the point it serves, with an underscore for the dot: `toc.items` is `toc_items`.
- It takes `(value, document, ctx)` and returns the value. `check_response` and `login` have their own shapes.
- When the login is a cookie of the site, add a `BROWSER_LOGIN` dictionary with a `url`, a `cookie` and a
  `username` to the file of the `login` hook, as `hooks/sites/uaa.com.py` does. The lncrawl app then opens a
  browser there for the reader, and gives the hook that username with the cookie's value as the password.
- `hooks/lib/cookie_login.py` writes both dictionaries for such a site, checks what the reader gave, and sends the
  cookie with every page of the crawl. For a WordPress site use `hooks/lib/wordpress_login.py` as well, which says
  how to find the cookie's name. `hooks/sites/eternalune.com.py` uses both.
- Some sites keep a token in local storage instead. Give `storage`, how its key starts, and `field`, its name in
  the JSON kept there, in place of `cookie`, as `hooks/sites/wuxiaworld.com.py` does. The `url` must be on the
  subdomain that keeps it.
- When the username or the password of a login is not a name and a password, say so in a `LOGIN_FORM` dictionary
  beside the hook: `password` (what it is), `help` (where to find it), `note` (what to know before using the
  login, such as what it spends), and `usernames` (the only ones the hook takes, each with a few words on what
  it does). A reader can keep a login for each of
  them and choose the one to use. See `hooks/sites/wuxiaworld.com.py`.
- Write a `check_login(ctx)` in the same file, which the app calls when the reader tests a login. It asks the site,
  returns nothing when the site takes the login, and raises a `ValueError` with the reason when it does not. It must
  spend nothing. It is not a point of the format, so do not bind it in the spec.
- The app makes a crawl for every chapter, and `login` runs in each. A `login` that posts a password posts it once
  for each chapter, so leave signing in to `check_login` where chapters do not need it, as
  `hooks/sites/lnmtl.com.py` does.
- `ctx` has the HTTP session, the resolved spec, `vars`, and `state`, which lasts for one crawl. Use
  `ctx.key(name)` for a key in `state`, so that two hooks cannot collide.
- **Never keep anything about a crawl in the module.** It is loaded once and shared by all of them.
- Type the parameters as `Any`.
- **Do not copy or adapt the crawler's Python.** It is GPL-3.0. Write what the site does, from the site.
- The docstring says what YAML could not do, and what you tried. `hooks/shared/blogger_feed.py` is a good example.

Then bind it in the spec:

```yaml
hooks: hooks/sites/example.com.py # every point the file defines
```

Finish with steps 5 and 6 of the `add-source` skill.
