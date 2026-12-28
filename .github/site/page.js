// The list is in the page already. This looks things up in it, and draws the shelf from it.
"use strict";

const REPO = "{{repo}}";
const FIRST = 50; // How many rows show before somebody asks for all of them.

const $ = (id) => document.getElementById(id);
const body = document.querySelector("#sites tbody");
const rows = [...body.rows];
// `#example.com` is answered at the top of the page. With the name still on its row, the browser would
// go there instead, which is what it should do without this script.
for (const row of rows) {
  row.host = row.id;
  row.removeAttribute("id");
}
const byHost = new Map(rows.map((row) => [row.host, row]));
const greeting = [...$("answer").childNodes];
const plural = (n, one = "site", many = "sites") => `${n.toLocaleString("en")} ${n === 1 ? one : many}`;

let kind = "";
let all = false;

// ---------------------------------------------------------------- the shelf

const spines = new Map();
for (const row of rows) {
  const spine = document.createElement("i");
  spine.className = row.dataset.k;
  spine.style.setProperty("--w", (2 + Math.sqrt(row.dataset.w) * 0.6).toFixed(1));
  spine.dataset.host = row.host;
  spines.set(row, spine);
}
$("shelf").append(...spines.values());

const tip = document.createElement("div");
tip.className = "tip";
tip.hidden = true;
$("shelf").after(tip);

let picked; // The spine of the site that the answer is about, which keeps its name on.

function name(spine) {
  tip.hidden = !spine;
  if (!spine) return;
  tip.textContent = spine.dataset.host;
  tip.classList.toggle("answer-tip", spine === picked);
  const half = tip.offsetWidth / 2;
  const middle = spine.offsetLeft + spine.offsetWidth / 2;
  tip.style.left = `${Math.min(Math.max(middle, half + 8), tip.offsetParent.clientWidth - half - 8)}px`;
  tip.style.top = `${spine.offsetTop - 12}px`;
}

$("shelf").addEventListener("pointerover", ({ target }) => name(target.dataset.host ? target : picked));
$("shelf").addEventListener("pointerleave", () => name(picked));
addEventListener("resize", () => name(picked));
$("shelf").addEventListener("click", ({ target }) => {
  if (target.dataset.host) ask(target.dataset.host);
});

// ---------------------------------------------------------------- the question

/** What was typed: the site it names, if it names one, and the words to look for. */
function read(typed) {
  const text = typed.trim().toLowerCase();
  let host = "";
  if (/^\S+\.\S+$/.test(text)) {
    try {
      host = new URL(text.includes("://") ? text : `https://${text}`).hostname.replace(/^www\./, "");
    } catch {
      // Not an address, so it is looked for as words.
    }
  }
  return { host, words: host || text, link: /\/./.test(text) ? typed.trim() : "" };
}

function find({ host, words }) {
  if (!words) return { found: [] };
  if (byHost.has(host)) return { exact: byHost.get(host), found: [byHost.get(host)] };
  const holding = (part) => rows.filter((row) => row.host.includes(part));
  const found = holding(words);
  // A whole address is only answered for that address: `book.example.com` is not `example.com`.
  if (found.length || !host) return { exact: found.length === 1 && !host ? found[0] : undefined, found };
  // Nothing by that name. The same site often lives on under another ending or without the `m.`.
  const label = host.split(".").at(-2) ?? "";
  const other = (row) => !`.${row.host}`.includes(`.${label}.`); // Not this name, only one with it inside.
  const near = label.length > 3 ? holding(label) : [];
  return { found: near.sort((a, b) => other(a) - other(b)), similar: true };
}

function element(tag, content, attributes = {}) {
  const made = Object.assign(document.createElement(tag), attributes);
  made.append(...[content].flat());
  return made;
}

const strong = (text) => element("strong", text);
const link = (text, href) => element("a", text, { href, rel: "nofollow noopener noreferrer" });
const form = (template, novel) =>
  `${REPO}/issues/new?template=${template}.yml${novel ? `&novel_url=${encodeURIComponent(novel)}` : ""}`;

function answer(asked, { exact, found, similar }) {
  if (!asked.words) return greeting;
  if (exact) return verdict(exact, asked.link);
  if (!similar && found.length)
    return [
      element("p", [
        `${plural(found.length, "site has", "sites have")} “${asked.words}” in the name`,
        ...(found.length > 3 ? [". ", element("a", "See them in the list", { href: "#sites" })] : [": ", ...listed(found)]),
      ]),
    ];

  const missing = asked.host ? `${asked.host} is not supported.` : `No site has “${asked.words}” in its name.`;
  const lines = [element("p", [strong("Not yet. "), missing])];
  if (found.length)
    lines[0].append(` ${plural(found.length, "site has", "sites have")} a similar name, in case it moved: `, ...listed(found));
  lines.push(element("p", link("Request this site", form("new-source", asked.link)), { className: "links" }));
  return lines;
}

function listed(found) {
  const names = found.slice(0, 3).flatMap((row, i) => [i ? ", " : "", element("a", row.host, { href: `#${row.host}` })]);
  return [...names, found.length > 3 ? " and more below." : "."];
}

function verdict(row, novel) {
  const { k, f } = row.dataset;
  const file = link("See its definition", row.querySelector("td:last-child a").href);
  if (k === "x")
    return [
      element("p", [strong("No. "), `${row.host} is switched off. `, ...row.cells[1].cloneNode(true).childNodes]),
      element("p", [link("It works for me, so report it", form("broken-source", novel)), file], { className: "links" }),
    ];

  const extras = [
    f.includes("login") && "You can sign in with your own account.",
    f.includes("comics") && "It has comics.",
    f.includes("mtl") && "Its text is machine translated.",
  ].filter(Boolean);
  const how =
    k === "s"
      ? `${row.host} is supported, and you can search it by title.`
      : `${row.host} is supported. Title search does not work there, so paste a novel's link into the app.`;
  return [
    element("p", [strong("Yes. "), [how, ...extras].join(" ")]),
    element(
      "p",
      [link("Open the site", row.querySelector("th a").href), link("Report a problem", form("broken-source", novel)), file],
      { className: "links" },
    ),
  ];
}

// ---------------------------------------------------------------- the list

function show() {
  const asked = read($("q").value);
  const result = find(asked);
  $("answer").replaceChildren(...answer(asked, result));

  const feature = $("feature").value;
  const language = $("language").value;
  const wanted = asked.words ? new Set(result.found) : undefined;
  const passes = (row) =>
    (!wanted || wanted.has(row)) &&
    (!kind || row.dataset.k === kind) &&
    (!feature || row.dataset.f.includes(feature)) &&
    (!language || row.dataset.g === language);

  const narrowed = wanted || kind || feature || language;
  let count = 0;
  for (const row of body.rows) {
    const passed = passes(row);
    count += passed;
    row.hidden = !passed || (!all && count > FIRST);
    spines.get(row).classList.toggle("other", Boolean(narrowed) && !passed);
    spines.get(row).classList.toggle("found", Boolean(wanted) && passed);
  }
  $("count").textContent = count ? plural(count) : "No site matches";
  $("more").hidden = all || count <= FIRST;
  $("more").textContent = `Show all ${plural(count)}`;
  for (const button of document.querySelectorAll("[data-kind]"))
    button.setAttribute("aria-pressed", String(button.dataset.kind === kind));

  picked = spines.get(result.exact);
  name(picked);

  // The address names the site, so that an answer can be sent to somebody.
  const anchor = result.exact ? `#${result.exact.host}` : location.pathname + location.search;
  history.replaceState(null, "", anchor);
}

/** Look one site up, wherever on the page it was picked. */
function ask(host) {
  $("q").value = host;
  kind = $("feature").value = $("language").value = "";
  show();
}

function order() {
  // Sites that changed at the same time stay in the order of their names.
  body.append(...($("order").value === "new" ? rows.toSorted((a, b) => b.dataset.u - a.dataset.u) : rows));
  show();
}

$("q").addEventListener("input", show);
$("feature").addEventListener("change", show);
$("language").addEventListener("change", show);
$("order").addEventListener("change", order);
$("more").addEventListener("click", () => {
  all = true;
  show();
});
document.querySelector(".ask").addEventListener("submit", (event) => {
  event.preventDefault();
  $("sites").scrollIntoView();
});
for (const button of document.querySelectorAll("[data-kind]"))
  button.addEventListener("click", () => {
    kind = kind === button.dataset.kind ? "" : button.dataset.kind;
    show();
  });

function arrive() {
  const host = location.hash.slice(1);
  if (!host.includes(".")) return false; // `#sites` is a place on the page.
  ask(host);
  scrollTo(0, 0);
  return true;
}
addEventListener("hashchange", arrive);
if (!arrive()) show();
