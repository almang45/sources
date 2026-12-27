---
name: fix-source
description: Repair a source definition that already exists — reproducing the report, telling a changed site from a moved, blocked or dead one, deciding whether the fault is in the spec or its base, fixing it without losing what worked, re-recording the fixture, and moving specs into or out of disabled/. Use when a source is broken, reads the wrong chapters, has junk in the text, moved to a new domain, or came back to life.
---

# Fixing a site

The spec worked once. Find out what changed before you change it: most bad repairs are a selector written
against a page that was never the site's.

## 1. Reproduce it

```bash
uv run poe try specs/<host>.yaml <novel-url> --pages pages.gz
uv run poe read specs/<host>.yaml <novel-url> --pages pages.gz
```

Use the address from the report. Without one, take the address that was recorded, if there is a recording:

```bash
python3 -c "import gzip,json,sys; print(json.load(gzip.open(sys.argv[1]))['url'])" fixtures/<host>/recording.json.gz
```

`uv run poe fix <novel-url>` does the bot's work: it says what is wrong, and changes the spec if the pages
show how. Read `git diff`, and check it like your own work: it can pick a list that is only close to the right one.

If both look right, try one more novel. A fault on a single novel is usually a second layout.

## 2. Decide what kind of fault it is

| What you see                                                  | It is             | Go to |
| ------------------------------------------------------------- | ----------------- | ----- |
| The address lands on another domain that has the same novels  | Moved             | 3     |
| A challenge, a `403`, no answer, or a page of a few kilobytes | Blocked or dead   | 4     |
| The real page, and a field finds nothing                      | Redesigned        | 5     |
| It passes, and the result is wrong                            | A loose selector  | 6     |
| Only search is wrong                                          | The search stage  | 7     |

`uv run poe explain <novel-url>` prints the size of the page first, which often settles it. To see whether the
site or this repository changed, replay the recording: `uv run sourcelib run replay <host>`. If it still
passes, the site changed. If it fails, look at the spec, its base, its hook or the interpreter.

## 3. The site moved

```bash
git mv specs/old.example.yaml specs/new.example.yaml
git mv fixtures/old.example fixtures/new.example
grep -rl "specs/old.example" specs # these extend it, and need the new name
```

Change `base_url`, then go to step 8. If the old domain still serves the novels, it is a mirror and keeps its
file. If the new domain has *different* novels, somebody else bought the name, and it is not a move. When the
lists still link to the old domain, use `replace` in the `url` pipe.

## 4. The site does not answer

**Do not move the spec to `disabled/` yourself.** A site that refuses this network or an unattended browser
often works for people at home.

1. Try three times, a few minutes apart, and no more. Repeated tries make a site answer worse.
2. Tell the user what you saw, and ask them to run it on their own computer and answer the check there:
   `SOURCELIB_BROWSER=headed uv run poe try specs/<host>.yaml <novel-url>`
3. If only this network is refused, leave the spec alone.

When the user confirms that the site is dead, `git mv` the spec to `disabled/` and add what was seen:
`disabled: "Parked. Redirects to /lander on every path."` Its recording can stay. If other specs extend it, the
build fails on purpose, so decide about those first.

**To bring a site back**, `git mv` it to `specs/`, delete the `disabled:` line, and go to step 5. The reason
written there may never have been right.

## 5. The site was redesigned

1. **Is it the base?** `grep -l "extends: base/<name>.yaml" specs/*.yaml` lists its other sites. Try two. If
   they broke the same way, fix the base and read the `add-base` skill. If they work, fix only this host.
2. **Did the site change its platform?** `uv run poe new --dry-run <novel-url>` tries every base and saves
   nothing. If another base reads it, change `extends` and delete the old overrides.
3. **Otherwise change only the field that broke.** Put the new selector first and keep the old one:

   ```yaml
   title:
     css: h1.new-title
     fallback:
       - { css: h1.old-title }
   ```

Do not widen a selector until something matches. `div p` always matches.

## 6. It passes, and the result is wrong

| What is wrong                         | Look at                                                                  |
| ------------------------------------- | ------------------------------------------------------------------------ |
| Too many chapters                     | A "latest chapters" box or a menu. Narrow the `url` field with a `regex` |
| Short by a round number or by a page  | Paging: `first`, `step`, and how many rows a page has now                |
| Empty chapters at the end             | Locked chapters or adverts. `reject` in a field that `require` names     |
| Wrong order                           | `sort_by` a number in the row, or `reverse`                              |
| The title is the site's name          | The selector missed, or matched the site's own heading                   |
| Adverts, credits or links in the text | `strip_css`, then `strip_matching` for what only its words give away     |
| The middle of a chapter is missing    | The chapter has several pages. `paginate` in `chapter.request`           |
| The same text in every chapter        | A notice about a login or a password. Leave those chapters out           |

Three traps when the spec extends a base:

- A `pipe` replaces the base's own. Add to it by name: `pipe: [{ strip_css: [...] }, clean_body]`.
- A `require` replaces it too. Repeat what the base named, or locked chapters come back.
- Mappings merge. Delete a key with `null`, and check with `uv run poe resolve specs/<host>.yaml`.

`docs/reference.md` lists every key and step. Do not use one that is not there.

## 7. Only search is broken

```bash
uv run poe search specs/<host>.yaml "<a title from the site's front page>"
```

If the site's own search fails in a browser too, set `can_search: false` and leave the rest alone.

## 8. Prove it

1. Run `try` and `read` on the reported novel **and** on the recorded one. If one works and the other
   breaks, the site has two layouts: use `fallback`. If they are the same novel, take another one from the site.
   One spec serves every novel, so nothing in it may name this one.
2. Run `try` with `--sample 10`, since odd chapters come in groups. Then run
   `uv run sourcelib spec check specs/<host>.yaml`, which catches mistakes that `try` lets through.
3. **Compare with the recording before you replace it.** The titles should be the same, and the number of
   chapters the same or higher. If it is lower, name the missing chapters and say why.
4. `uv run poe record specs/<host>.yaml <novel-url>`, with the recorded novel if it still exists.
5. `uv run poe all`. If you changed a base, also run `try` on its other sites that answer.
6. Tell the user what changed on the site, and show both `try` outputs. Then wait. Do not commit.

When three changes in a row do not help, stop and say what you tried and what you saw.
