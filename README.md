<div align="center">

<img src="https://raw.githubusercontent.com/lncrawl/lightnovel-crawler/dev/res/lncrawl-icon.png" width="112" alt="Lightnovel Crawler" />

# Lightnovel Crawler Sources

The files that tell [Lightnovel Crawler](https://github.com/lncrawl/lightnovel-crawler) how to read each website.

[![Checks](https://img.shields.io/github/actions/workflow/status/lncrawl/sources/validate.yml?branch=main&label=checks&logo=github&logoColor=white)](https://github.com/lncrawl/sources/actions/workflows/validate.yml?query=branch%3Amain)
[![sourcelib](https://img.shields.io/pypi/v/lncrawl-sourcelib?label=sourcelib&logo=pypi&logoColor=white)](https://pypi.org/project/lncrawl-sourcelib/)
[![License](https://img.shields.io/github/license/lncrawl/sources)](LICENSE)

[**Request a site**](https://github.com/lncrawl/sources/issues/new?template=new-source.yml) ·
[**Report a broken site**](https://github.com/lncrawl/sources/issues/new?template=broken-source.yml) ·
[**Do it yourself**](#do-it-yourself) ·
[**With an AI tool**](#with-an-ai-tool) ·
[**Guides**](docs/README.md)

</div>

---

A source is one small YAML file for one website. This is a complete one, for a site that uses a known template:

```yaml
spec: 1
extends: base/wordpress.yaml
base_url: https://example.com/
```

Other files also say where the title is, how to find the chapter list, and which element holds the chapter text.
Most broken sites can be fixed by changing a few of those lines. You do not need to know Python, and the fix
does not have to wait for a new version of the app.

## What would you like to do?

| I want to…               | Do this                                                                                                                                                                                                                 |
| ------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Read novels**          | Nothing. The app downloads these files by itself.                                                                                                                                                                       |
| **Report a broken site** | Fill in [this form](https://github.com/lncrawl/sources/issues/new?template=broken-source.yml) with a link to a novel that shows the problem. A bot reads it and opens a pull request with a fix, or says what it found. |
| **Request a new site**   | Fill in [this form](https://github.com/lncrawl/sources/issues/new?template=new-source.yml) with a link to one novel. A bot tries to draft the source and opens a pull request, or says why it could not.                |
| **Do it myself**         | Use [the commands](#do-it-yourself) or [an AI tool](#with-an-ai-tool).                                                                                                                                                  |
| **Do it in the app**     | From version 4.15.0, an admin of a server can write a source in the web editor, test it, and send it here as a pull request.                                                                                            |

Sites with novels and sites with comics are both welcome.

## Do it yourself

Open this repository in [Codespaces](https://codespaces.new/lncrawl/sources), or in VS Code with Docker, and the
tools come installed. On your own computer you need [uv](https://docs.astral.sh/uv/), but not the app:

```bash
git clone https://github.com/lncrawl/sources && cd sources
uv sync
```

**1. Let the tool try.** It tries every template in `base/` on the novel, and saves a source if one works.

```bash
uv run poe new https://example.com/novel/some-book
```

**2. If none works, write the file.** These two show what is on the pages, with selectors to use:

```bash
# The novel and its chapter list
uv run poe explain https://example.com/novel/some-book

# The text of a chapter
uv run poe text https://example.com/novel/some-book/chapter-1
```

**3. Test it on the live site.** Do this for a file that `new` saved as well.

```bash
# What each field reads
uv run poe try specs/example.com.yaml https://example.com/novel/some-book

# The chapter list, and how chapters start and end
uv run poe read specs/example.com.yaml https://example.com/novel/some-book
```

**4. Open a pull request** with one site in it. A comment on it will show what the source read from the live site.

[Adding a source](docs/adding-a-source.md) is the full walkthrough, and [CONTRIBUTING.md](CONTRIBUTING.md) has the
rules.

## With an AI tool

Claude Code, Codex, Cursor and similar tools can do most of this work, small models included. Use one that can run
commands inside a clone of this repository. A chat window that cannot run anything only guesses at selectors.

For better results:

- **Run it on your own computer.** Many sites block cloud machines, and then a source that is fine looks broken.
- **Give it a link to one novel,** best one with a few dozen chapters. The front page of the site is not enough.
- **Say what you see in your browser:** how many chapters there are, and what the first and last are called.
- **Do one site at a time,** in a new conversation.

<details open>
<summary><b>Prompt to add a site</b></summary>

```text
Read AGENTS.md, then follow .claude/skills/add-source/SKILL.md step by step.

Add a source for this novel: https://example.com/novel/some-book
In my browser it has 48 chapters, from "Prologue" to "Epilogue".

Show me the output of `poe try` and `poe read` when you are done. If something does not
work, tell me what you saw instead of guessing. Do not commit.
```

</details>

<details>
<summary><b>Prompt to fix a site</b></summary>

```text
Read AGENTS.md, then follow .claude/skills/fix-source/SKILL.md step by step.

Fix the source for example.com. This novel shows the problem:
https://example.com/novel/some-book
It finds 20 chapters, but the site has 312.

Tell me the cause before you change anything, and show me the output of `poe try` and
`poe read` when you are done. If something does not work, tell me what you saw instead of
guessing. Do not commit.
```

</details>

> [!IMPORTANT]
> Check the result yourself, because a wrong source often passes every test. Run `poe read` as in step 3 above and
> compare it with the site. Look for missing chapters, menu links among them, and adverts in the text.

<details>
<summary><b>If the site asks whether you are human</b></summary>

The tool cannot answer for you. Run the test yourself, and answer the check in the window that opens:

```bash
SOURCELIB_BROWSER=headed uv run poe try specs/example.com.yaml https://example.com/novel/some-book
```

In PowerShell, run `$env:SOURCELIB_BROWSER = "headed"` first, and then the rest of the command.

If it still fails, open an issue and paste the output. Someone on another network may be able to finish it.

</details>

## How a change reaches users

```mermaid
flowchart LR
    A[Pull request] --> B[Tests] --> C[Merge] --> D[Release] --> E[Apps]
```

After the merge, a maintainer runs the **Release** workflow. It uploads the live sources, the templates and the hooks to
<https://lncrawl.github.io/sources/>, and installed apps download them from there.

<details>
<summary><b>Versions, older crawlers and disabled sites</b></summary>

- The app uses these files from version 4.15.0 on. Older versions have Python crawlers of their own, and take only the
  list of disabled sites from here. CI checks that the oldest version still supported can read every source.
- A Python crawler that somebody added to their own app is used only for a site with no file here, in `specs/` or in
  `disabled/`.
- The app refuses the sites in `disabled/`, and shows people the reason written there.
- A `v*` tag pushed by hand publishes as well, but without the checks that **Release** runs first.

</details>

## What is in this repository

| Path                   | Contents                                                                              |
| ---------------------- | ------------------------------------------------------------------------------------- |
| `specs/<host>.yaml`    | One source for each supported site.                                                   |
| `disabled/<host>.yaml` | Sites that are down, blocked, protected or unfinished. The `disabled:` line says why. |
| `base/<name>.yaml`     | Templates that sources can extend.                                                    |
| `hooks/`               | Python helpers for the few sites that YAML cannot describe.                           |
| `fixtures/<host>/`     | Recorded pages, used to test a source offline.                                        |
| `schema/`              | The JSON Schema that editors use for autocomplete, generated by `sourcelib`.          |
| `docs/`                | Guides for writing and fixing sources.                                                |

The host in a file name is lowercase and has no scheme and no `www.`.

The files are read at runtime by [sourcelib](https://github.com/lncrawl/sourcelib). Its
[Source Definition Format](https://github.com/lncrawl/sourcelib/blob/main/docs/format.md) describes every field and
rule. The [guides](docs/README.md) here are shorter and have worked examples.

## Licence

[Apache-2.0](LICENSE). The crawler itself is GPL-3.0-or-later, and [NOTICE](NOTICE) explains why these sources are
independent of its code.
