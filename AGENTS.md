# AGENTS.md

The **source definitions** for [Lightnovel Crawler](https://github.com/lncrawl/lightnovel-crawler): one
YAML file per website, saying where the title, the chapter list and the chapter text are. This repository
is data. The only Python in it is hooks and CI scripts.

## Start here

Read the one guide that fits the task and follow its steps in order. Do not read the rest up front.

| Task                                                  | Guide                                |
| ----------------------------------------------------- | ------------------------------------ |
| Add a site that has no file in `specs/`               | `.claude/skills/add-source/SKILL.md` |
| Fix a site that is broken, wrong, moved or turned off | `.claude/skills/fix-source/SKILL.md` |
| Write or change a template in `base/`                 | `.claude/skills/add-base/SKILL.md`   |
| Write Python for a site YAML cannot describe          | `.claude/skills/write-hook/SKILL.md` |

Look these up when a step needs them, and read only the section you need:

| Question                                        | File                                                                    |
| ----------------------------------------------- | ----------------------------------------------------------------------- |
| Which keys, placeholders and pipe steps exist   | [docs/reference.md](docs/reference.md)                                  |
| How a list, a pager, JSON or comics are written | [docs/patterns.md](docs/patterns.md), which has an index                |
| What an error message means                      | [docs/troubleshooting.md](docs/troubleshooting.md)                      |
| The exact rule                                  | [the format](https://github.com/lncrawl/sourcelib/blob/main/docs/format.md) |

## Rules

1. **Do not guess.** Selectors come from a page you fetched, steps from the reference, and results from a
   command you ran. When you could not check something, say so.
2. **`PASSED` does not mean correct.** Read the chapter titles, and the start and end of a chapter. A menu
   among the chapters, a list one page short, and adverts in the text all pass.
3. **Never turn a site off yourself.** A challenge, a `403`, a timeout or a small page often means only that
   the site refuses *your* network or an unattended browser. Report what you saw and stop. The user decides,
   after trying a visible browser and a second network.
4. **Never commit or push unless the user asks in that moment.** Earlier approval does not carry over.
5. **Chapters behind a login, a password or a payment are left out**, never worked around.
6. **One host per pull request**, with the `try` output pasted in.
7. **Do not change a base to fix one host.** Override it in that host's file.
8. **One spec serves every novel on its site.** Nothing in it may name one novel. Test it on two.
9. **Go easy on the site.** Keep pages with `--pages`, and never download a whole novel to check it.
   `--sample 10` is enough.

## Commands

Setup is `uv sync`, with [uv](https://docs.astral.sh/uv/). `uv run poe` lists every task.

```bash
uv run poe new <novel-url>                          # try every base, and save a spec if one fits
uv run poe draft <novel-url>                        # what the bot does: `new`, else work a spec out by rules
uv run poe fix <novel-url>                          # what the bot does for a report: find the fault, repair the spec
uv run poe explain <novel-url>                      # describe a page: what repeats, which scripts hold data
uv run poe text <chapter-url>                       # find the element that holds a chapter's text
uv run sourcelib spec check specs/<host>.yaml       # check one file, in a second
uv run poe try specs/<host>.yaml <novel-url>        # run a spec on the live site, field by field
uv run poe read specs/<host>.yaml <novel-url>       # the chapter list, and how chapters start and end
uv run poe search specs/<host>.yaml "<a title>"     # the only test of a `search` stage
uv run poe resolve specs/<host>.yaml                # the spec with its base merged in
uv run poe record specs/<host>.yaml <novel-url>     # save the pages as an offline test
uv run poe all                                      # everything CI checks. Takes a minute or two
```

A novel URL is one novel's own page, never the site's front page.

**Give a command that reads a site at least three minutes before you stop it.** When a site asks for a person, the
command prints nothing for about 90 seconds and then says so. See
[troubleshooting](docs/troubleshooting.md#the-site-asks-for-a-person).

## Layout

| Path                    | What it holds                                                                 |
| ----------------------- | ----------------------------------------------------------------------------- |
| `specs/<host>.yaml`     | One live source for each host                                                 |
| `base/<name>.yaml`      | Templates that specs extend. They have no `base_url`                          |
| `disabled/<host>.yaml`  | Sources that are turned off, each with a `disabled:` reason users see         |
| `hooks/`                | Python helpers: `sites/` for one host, `shared/` for many, `lib/` for imports |
| `fixtures/<host>/`      | Recorded pages, replayed offline in CI                                        |
| `schema/source.v1.json` | Generated from the interpreter, and the only generated file that is committed |

## What breaks silently

- **The filename is the host**: lowercase, without scheme, `www.` or port. `base_url` must agree.
- **Mappings merge.** To replace an inherited key, set the old one to `null`. `poe resolve` shows the result.
- **Lists replace**, except `fallback`. A `pipe` or `require` in a child drops the base's own. `require` is what
  keeps locked chapters out, so repeat what the base named.
- **Installed apps have an older interpreter** and lose a whole site over one key they do not know. In a base
  that is every site below it. `poe compat` checks for it. Never raise its version to make a spec pass.
- **Disabling is a `git mv` to `disabled/`** with a reason that says what was seen, in words a reader
  understands. Never delete a spec. A dead site nobody wrote a spec for gets `base_url`, `disabled` and
  `novel: {}`. `extends` may not point into `disabled/`.
- **Turning a site off also turns it off in old apps.** Version 4.14 and older read no spec, but they refuse every
  host in `disabled/`, through an index that lightnovel-crawler builds from it. When their own Python crawler can
  still read the site, the host belongs in `READ_BY_OLD_CRAWLERS` in that repository's `scripts/index_gen.py`.
- **What a site publishes is never a reason to turn it off**, adult stories and comics included. Comics need
  `has_manga: true`.
- **A fixture passes long after the site changed.** Only `try` tests the site.

## Conventions

- A comment in a spec records why something is odd: the site's behaviour, not what the selector says.
- Commit subjects are imperative, with no type prefix and **no AI attribution trailers**.
- Prose is plain and short, with few em-dashes. Python is formatted by `poe lint-fix`.
- Merging reaches nobody by itself. A maintainer runs the **Release** workflow, which runs every
  check on `main` again and tags it only when they pass. The tag publishes it.
- To test an unreleased interpreter, run `poe link ../sourcelib`, then call `.venv/bin/sourcelib` directly.
  `uv run` and `poe` put the locked version back.
