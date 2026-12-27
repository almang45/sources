# Contributing

[docs/adding-a-source.md](docs/adding-a-source.md) walks through writing a source. This page has the rules.

## One host per pull request

Each spec covers one host, and so does each pull request. A mirror is its own file that extends the original, and
its own pull request. A revert then touches one file. A change to a base is the exception.

## Setup

```bash
uv sync
uv run poe            # every task, with what it does
uv run poe all        # everything a pull request is checked against
```

Nothing else is needed: no application, no server, no database.

`uv.lock` says which version of the interpreter runs the checks, for you and for CI. A fix in the interpreter has
to be released, and `uv.lock` upgraded, before a spec here can rely on it.

Installed apps have an older interpreter, and lose a site whose definition uses a key it does not know.
`poe compat` checks for that.

**If you also work on the interpreter,** `uv run poe link <path to sourcelib>` uses your copy of it. Then run
`.venv/bin/sourcelib` directly, because `uv run` and `poe` put the locked version back.

## Before you open the pull request

```bash
uv run poe try specs/<host>.yaml <novel-url>       # paste this output into the pull request
uv run poe read specs/<host>.yaml <novel-url>      # the chapter list, and how chapters start and end
uv run poe search specs/<host>.yaml "<a title>"    # if it has a search. Nothing else tests it
uv run poe record specs/<host>.yaml <novel-url>    # save the pages as an offline test
uv run poe all
```

**Read the titles before you believe the count.** 400 chapters may include a menu or a "latest chapters" box. 12
chapters of a long novel is usually one page of the list. Both pass.

**Read one chapter.** Empty chapters, and chapters full of adverts, pass too.

The pull request gets a comment with the changed specs run on their live sites. It uses the first link to that host
in the description, or the recorded novel. Some sites block the machine it runs on, so a failure there does not
prove that the spec is wrong.

If you used an AI tool, you are still the one who checked the result.

## Naming

The filename is the host: lowercase, without scheme, `www.`, port or a slash at the end. `base_url` must agree, and
CI checks it. Do not add files for `http://` or `www.`. A mirror on another domain gets its own file.

## When a site changes its markup

Put the new selector first and keep the old one as a `fallback`:

```yaml
title:
  css: h1.new-title
  fallback:
    - { css: h1.old-title }
```

Both layouts then work, and a wrong guess does less harm. A `fallback` in a child is added before the base's own.

## When a site dies

Check from a second network, and in a visible browser: a site that blocks one network is not dead. Then move the
spec to `disabled/` and say what you saw, in words a reader of the app understands:

```yaml
disabled: "Domain expired"
```

Do not delete it. If the site comes back, so does the spec. A redesigned site needs a new selector, not this.

## Before you write a hook

Most things that look like they need code do not. Check these first:

| You want to | Use |
|---|---|
| Read data out of a `<script>` | `css` to select the script, `json` to read into it |
| Find an element with no class, by its text | `:-soup-contains("...")` |
| Get markup that arrived inside a JSON field | the `parse_html` step |
| Drop rows you do not want | narrow a required field, or `reject` |
| Learn a page count from a pager | `all: true`, a `regex`, then `max` |
| Read a page count from a response header | `header` |
| Post a form full of hidden inputs or a token | `form` to harvest it, `payload` for your own values |
| Reuse a token across every request | a `vars` entry with its own request, cached for the session |
| Handle a chapter split across pages | `paginate` on the chapter request |

If none of them fit, say so in the pull request. A gap that five or more sites share belongs in the
format rather than in five hooks.

## When data really cannot describe it

Some sites need real code: encrypted chapter bodies, a signature scheme, a state blob that is
JavaScript rather than JSON.

| Where | For |
|---|---|
| `hooks/sites/<host>.py` | Hooks for one host. Put all of that host's hooks in this one file. |
| `hooks/shared/<name>.py` | A hook serving several hosts, including a whole template family. |
| `hooks/lib/<name>.py` | Helpers. Imported by hooks, never referenced by a spec. |

Name each function after the hook point it serves, since the spec binds by that name:

```yaml
hooks: hooks/sites/example.com.py       # binds every hook point the file defines
```

A hook may import from `lib/` and `shared/`, which is where shared setup belongs. It must not import
from another host's file in `sites/`.

Check whether a suitable hook already exists before writing one. And prefer the table above this
section: most things that look like they need code do not.

Hooks are Python and go through review like any code. Everything else in a spec is data and is
reviewed as data.

**Write hooks from scratch.** This repository is Apache-2.0 and the crawler is
GPL-3.0-or-later, so a hook may not be copied or adapted from the crawler's existing sources.
Implement the site's behaviour, which is not anyone's copyright: the algorithm it uses, the
byte layout it expects, the header it checks. Reading the old code to understand a site is
fine; pasting it is not.

## Style

- A comment says why a selector is odd, or what the obvious one breaks. Nothing else needs one.
- Use the simplest thing that works. Leave out a `pipe` that is not needed.
