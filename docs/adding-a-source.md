# Adding a source

A source is one YAML file that says where things are on one website. You do not need Python.

If you only have the link of a novel, open a
[request](https://github.com/lncrawl/sources/issues/new?template=new-source.yml) instead. It runs step 2 for you,
and opens the pull request when that is enough. If you use an AI tool, see the
[README](../README.md#with-an-ai-tool).

```bash
uv sync
```

## 1. Check that nobody has it

```bash
ls specs disabled | grep <host>
```

A file in `disabled/` was turned off, and says why. If the site is back, `git mv` it to `specs/` and delete the
`disabled:` line instead of writing a new one.

## 2. Let the tool try

```bash
uv run poe new https://example.com/novel/some-title
```

This tries every template in `base/` on that novel. If one works, it saves a spec of three lines. Go to step 5.

## 3. Look at the pages

```bash
uv run poe explain https://example.com/novel/some-title
uv run poe text https://example.com/novel/some-title/chapter-1
```

`explain` describes the novel's page in a few lines: what repeats and how often, which scripts hold data, and
where a page number would come from. `text` finds the element that holds a chapter's text.

If no rows look like chapters, the list comes from somewhere else. [patterns.md](patterns.md) has the usual
places.

## 4. Write it

The filename is the host: `specs/example.com.yaml`, lowercase, without scheme, `www.` or port.

```yaml
spec: 1
base_url: https://example.com/
language: en

novel:
  title: { css: h1.entry-title }

toc:
  request: { page: novel }
  items:
    css: ul.chapter-list li a
    fields:
      title: {}
      url: { attr: href }

chapter:
  body: { css: "#chapter-content" }
```

Only the title, the rows and the body are needed. The cover, authors, tags and synopsis come from the page's
metadata when you leave them out, and it is fine if some are missing. [reference.md](reference.md) lists every
key and step.

Write a `pipe` only when the site is unusual. Each field has a sensible default, and a `pipe` **replaces** it.

## 5. Run it and read the result

```bash
uv run poe try specs/example.com.yaml https://example.com/novel/some-title
uv run poe read specs/example.com.yaml https://example.com/novel/some-title
```

`PASSED` only says that something was found. Compare the number of chapters, and the first and last titles, with
the site. Read how a chapter starts and ends.

While you are still changing the spec:

- `--pages pages.gz` keeps the pages, so the next run does not ask the site again. Both commands take it.
- `try --toc-pages 4` reads only the start of a long list.
- `try --sample 25` reads more chapters. Do this once at the end, since odd ones come in groups.

If the spec has a `search`, this is the only thing that tests it:

```bash
uv run poe search specs/example.com.yaml "a title the site has"
```

## 6. Record it, and run the checks

```bash
uv run poe record specs/example.com.yaml https://example.com/novel/some-title
uv run poe all
```

The recording lets CI notice when a later change breaks the spec. `poe all` is what CI runs.

## 7. Open the pull request

One host in each pull request, with the `try` output pasted in.

## When the site will not cooperate

- **It asks whether you are human:** see [troubleshooting](troubleshooting.md#the-site-asks-for-a-person).
- **It cannot be described in YAML,** because the text is encrypted, for example: it needs a hook, which is one
  Python function in `hooks/`. Check `hooks/shared/` first, then read
  [CONTRIBUTING.md](../CONTRIBUTING.md#before-you-write-a-hook).
