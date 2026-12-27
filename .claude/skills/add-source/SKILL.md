---
name: add-source
description: Write a source definition for a host nobody has yet — letting `poe new` find the base, reading a page with explain when none fits, the fields that are actually required, verifying against the live site, and recording a fixture. Use when adding a host or writing in specs/. For a spec that exists and misbehaves, use fix-source.
---

# Adding a site

Do the steps in order. Each says when to stop. You need the address of **one novel**, best one with a few
dozen chapters. If you only have a front page, ask for a novel.

## 1. Look for an existing file

```bash
ls specs disabled | grep -i <host without www>
```

- In `specs/`: the site is already there. Use the `fix-source` skill.
- In `disabled/`: read its `disabled:` line. If the site works again, `git mv` the file to `specs/`, delete
  that line, and go to step 5. Do not write a new file.

## 2. Let the tool try

```bash
uv run poe new <novel-url>
```

- **It saved a spec:** go to step 5.
- **"No base reads this site":** go to step 3. If the output names a base that found the right number of chapters
  and could not read them, extend that base and fix `chapter.body` alone.
- **It names a challenge** (this takes about 90 seconds to appear): stop and tell the user. Give them this to run on
  their own computer, where a person can answer the check:
  `SOURCELIB_BROWSER=headed uv run poe new <novel-url>`

## 3. Read the two pages

```bash
uv run poe explain <novel-url>    # find the chapter rows
uv run poe text <chapter-url>     # find the element that holds the text, and what to strip from it
```

Do not open the raw HTML first. It is a hundred times longer.

| `explain` shows                                      | Do                                                                   |
| ---------------------------------------------------- | -------------------------------------------------------------------- |
| Rows that link to chapters, as many as the novel has | Use that selector for `toc.items`                                    |
| Fewer rows, and the novel has volumes                | It counts one volume. Use the selector: it often matches all of them |
| Fewer rows, and links to more pages of the list      | "The list is paged" in `docs/patterns.md`                            |
| No chapter rows, and a script that holds JSON        | "The page is an app shell" there                                     |
| No chapter rows, and no such script                  | "The chapter list is not on the novel page" there                    |

## 4. Write the smallest spec that could work

Only the title, the rows and the body are needed. Fields you leave out come from the page's metadata.

```yaml
spec: 1
base_url: https://example.com/

novel:
  title: { css: h1.entry-title }

toc:
  request: { page: novel }
  items:
    css: ul.chapter-list li a # the row is the link itself
    fields:
      title: {}
      url: { attr: href }

chapter:
  body: { css: "#chapter-content" }
```

Save it as `specs/<host>.yaml`: lowercase, without `www.`. Use only keys and steps from
`docs/reference.md`. When you extend a base instead, write only what differs, and remember:

- Keys merge. If the base has `url: { css: a, attr: href }` and your row is the link, write `css: null`.
- A `pipe` or `require` replaces the base's own. Add to the body with `pipe: [{ strip_css: [...] }, clean_body]`.
- `uv run poe resolve specs/<host>.yaml` shows what really runs.

Without a base there is no `clean_body`. When such a spec needs a body `pipe`, end it with the default steps:
`pipe: [{ strip_css: [...] }, { unwrap: [a, span] }, paragraphs]`.

Avoid class names that look generated, such as `css-1x2y3z` or `List_row__yAf4E`. They change with the next
update of the site. Prefer an `id`, a plain class, or an attribute: `a[href*='/chapter/']`.

## 5. Run it and read the result

```bash
uv run sourcelib spec check specs/<host>.yaml # catches mistakes that `try` lets through
uv run poe try specs/<host>.yaml <novel-url> --pages pages.gz
uv run poe read specs/<host>.yaml <novel-url> --pages pages.gz
```

`--pages` keeps the pages, so the next run does not ask the site again. Git ignores `pages.gz`. Delete it to start
over, and before you work on another site.

**Check every line below.** `PASSED` proves none of them.

- [ ] The title is the novel's name, not the site's, with nothing added.
- [ ] Every field that says `none` is really missing from the page.
- [ ] The number of chapters is what the site says. If you cannot tell, ask the user.
- [ ] The first and last rows are the first and last chapters, in order, with no menu links among them.
- [ ] A chapter starts and ends with the story: no adverts, share buttons, "next chapter" or comments.
- [ ] No chapter is empty or much shorter than the others.

| What is wrong                       | Fix                                                                          |
| ----------------------------------- | ---------------------------------------------------------------------------- |
| Too many rows                       | A narrower selector, or a `regex` in the `url` pipe that only chapters match |
| Too few, or short by one page       | Paging. Open the site's second page and see what number it has               |
| Newest first                        | `reverse: true`                                                              |
| Locked or paid chapters in the list | By a mark in the row: `li a:not(:has(.lock-icon))`. By words in the title: `reject`, with `require: [title]` |
| `none` for a field the page shows   | Add it. A label beside its value: `css: "dt:-soup-contains('Author') + dd"`  |
| Extra text in a chapter             | `strip_css`. If only its words give it away, `strip_matching`                |

Change one thing at a time and run the commands again. When three changes in a row do not help, stop and
tell the user what you tried and what you saw.

## 6. Finish

1. `uv run poe read` on **a second novel** of the site, since one spec serves all of them. Nothing in the spec may
   name one novel: no title, no author, no chapter words that only this novel uses.
2. `uv run poe try specs/<host>.yaml <novel-url> --sample 10`, since odd chapters come in groups.
3. If the spec or its base has a `search`: `uv run poe search specs/<host>.yaml "<the novel's title>"`.
4. `uv run poe record specs/<host>.yaml <novel-url>`. Skip it when the spec uses `render` and the list is long.
5. `uv run poe all`.
6. Show the user the `try` output, the first and last titles, and anything you could not check. Then wait. Do
   not commit.

If the site needs an `if`, arithmetic or decryption, read the `write-hook` skill before writing Python.
