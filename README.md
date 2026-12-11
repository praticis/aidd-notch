<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo/signature-dark.svg">
    <img src=".github/assets/logo/signature-light.svg" alt="aidd-notch logo: a woodpecker head with a notched red crest and a red beak" height="100">
  </picture>
  <br>
  <a href="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml"><img src="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status of the main branch"></a>
</p>

**aidd-notch keeps a project's plan as data.** The items of a roadmap, the execution card of each item and the state of
the work live in TOML files; the Markdown pages a person reads are generated from them; and one command says where the
work stands.

It exists for work done across many sessions, by people and by AI agents: the order of the work, the state of each item
and the next step have to be in the repository, where whoever arrives reads them and goes on.

**Status: early.** There is no release yet, and the formats may still change. This project keeps its own roadmap with
the tool, at the repository's root: [`pages/STANDING.md`](pages/STANDING.md) says what is done, where the work stands
and what comes next.

## What it looks like

An item of a roadmap, from the made-up project in `examples/shelf`: what to do, and when it is done.

```toml
# examples/shelf/roadmap/delivery.toml
[[item]]
id = "E2"
title = "The first published version, `v0.1.0`"
done_when = [
  "the tag `v0.1.0` is on the commit the install was rehearsed on",
  "`CHANGELOG.md` says what the version brings and what it does not bring yet",
]
verified_by = "author"
verified_why = "the tag is the author's"
depends_on = ["E1"]
```

A step of another item's execution card: what to do, the file it leaves, and a term that file must hold.

```toml
# examples/shelf/cards/B3.toml
[[step]]
do = "Ask the author which document identifies a reader, and write the answer down."
proof = ["docs/readers.md"]
proof_has = ["Accepted document"]
```

And where the work stands:

```console
$ aidd-notch --root examples/shelf status
Done: B1
In progress:
  B2 (2 of 4 steps); next step: 3. Withdraw a book without erasing its history.
Can start: B3 (has a card)
Waiting: B4 ← B2, B3; E1 ← B4; E2 ← E1
Sketches (no `done_when`): B5, E3
No card: B4, E1, E2
```

## The pieces

| Piece | Where | Who writes it |
|---|---|---|
| **The item:** what to do, and when it is done | `roadmap/<family>.toml` | whoever plans |
| **The execution card:** how to do it, step by step, each step with the proof it leaves | `cards/<ID>.toml` | written before the item starts |
| **The state:** the steps ticked, and the closing | `state/<ID>.toml` | the tool alone, through `step` and `close` |
| **The pages** | `pages/` | nobody: they are generated |

An item keeps no state, and neither does its card: the state file says which steps are ticked and whether the item is
closed. People write the items and the cards; only the tool writes the state. The folders are these unless the project's
`notch.toml` gives others (below).

## Try it

It needs Python 3.11 or later.

```bash
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

`examples/shelf` is a made-up project: eight items in two families, and three cards (one closed, one in progress, one
written and not started). Its `pages/` folder holds what `render` generates. `examples/estante` is its twin in Spanish,
with folders of other names and its own labels, given in its `notch.toml`. In a checkout of this repository,
`./notch status` runs the checkout's tool on this project's own roadmap, with nothing installed.

| Command | What it does |
|---|---|
| `check` | the shape of the data, the rules, the cards and the pages; exit 1 with a finding; `--json` gives the findings as data |
| `status` | where the work stands: done, in progress with its next step, what can start, what waits |
| `render` | writes the pages again from the data |
| `watch` | writes the pages again whenever a TOML file is saved |
| `step ID N --by WHO` | ticks a step in `state/<ID>.toml`, and writes the pages again; `--again` ticks again a step of an open item edited after its tick |
| `close ID --by WHO --commit REPO@HASH` | closes an item, once git has each commit given; `close ID --again` records a correction made after closing |
| `marks` | the mark of each item and of each file a card tells to read |

Each command exits 0 with nothing to say, 1 with a finding, 2 when what was asked cannot be done (nothing is written),
and 3 when an unexpected failure stopped it: a write may have been left half done, and `check` says what stands. A
reader that closes its end of stdout (`check | head`), and a stream closed before the start, stop nothing. `watch`
writes the pages and says what `check` finds whenever the data or `notch.toml` changes, and exits 0 when it is
stopped.

## A project's `notch.toml`

Optional, at the project's root; without it, everything is as above. While it has a finding, no folder is read: `check`
counts no item and says only what is wrong in it, and a command that reads the data refuses. Its keys are closed: a
project names no key, code, slot or page of its own.

- `[paths]`: `roadmap`, `cards`, `state` and `pages`, each a folder relative to the root, in ASCII, no part of it hidden
  by a dot, none the same as another or inside another. The map is `<roadmap>/map.toml`.
- `language`: a language tag such as `es` or `pt-BR`; `en` by default, and any tag whose first part is `en`, in any
  case, is English.
- `[labels]`: the words of the pages, by key: the catalogue is `src/aidd_notch/labels.py`, with the English and the
  slots of each (`{done} of {total} steps`). In English a project changes the labels it wants; in another language it
  gives every label. A label missing then is a finding that stops nothing, and the page draws the English until it
  comes: a release that adds a label names it. A slot is filled with a count, a date or ids, never with a text a person
  wrote. A label does not agree with its count: `{n} items` says `1 items`, and a label in another language is best
  worded so as not to need it (`ítems: {n}`).
- `[[repo]]`: each repository a card may name, with its `name` and its `path` from the root (`.` for the root's own).
  With them declared, a card naming another one is a finding, and `close` refuses a commit of one whose path is not
  `.`, until a later release reaches it.

A label is the generator's text, not a value: it is checked when it is read, against a form, and never drawn by
`check`.

- **The form:** letters of any script and their marks, digits and single spaces, never at the ends; of the ASCII
  punctuation only `,.;:'()?!-`, and any punctuation that is not ASCII; it starts with a letter, `(` or such
  punctuation; no `www`, in any case; none of the letters and marks that a page does not show (Unicode 15.0's
  `Default_Ignorable_Code_Point`, such as the variation selectors and the Hangul filler); at most 160 characters; read
  with its slots as digits, it does not open as a list would (`{n}. {done}`). The rule on a list is wider than the harm
  on purpose: it refuses `{n}.º` too.
- **What is promised:** a sweep in the tests puts each candidate of the form, in each place the generator puts a label,
  and finds no page changed, against the pinned cmark-gfm; the other letters, and the punctuation that is not ASCII
  beyond `¡ ¿ « » — … “ ”`, are best effort; GitHub's emoji shortcodes (`:ok:`) and math, which cmark-gfm does not
  draw, are not checked, in a label or in a value.
- **The language:** `status`, the findings and the refusals speak English, whatever the language: only the labels
  change, and `check --json` is what a machine reads.

## What `check` finds

- **The shape of the data:** a key the format does not know, one that is missing, a value of another kind, and a text or
  a list out of its limits (below).
- **The rules:** one way for an item to end; dependencies that exist and close no cycle; an open item's card up to date
  with its item and with what it tells to read; steps in order; each ticked step of an open item with its proof, the
  file there and holding what the step asks for.
- **The state:** a tick that no longer fits its step (edited, or moved by a step put before it or taken out); a closed
  item edited since it closed; a state file with no item or no card, a record of a step the card does not have, a date
  that is no day of the calendar (`2026-02-30`), and a file not in the one form the tool writes.
- **The pages:** a page that is not what the data generates now, and a page that would not show what the data says. Each
  page is drawn by GitHub's renderer and must be the generator's text with each value in its place, and nothing else.
  A page's finding names where the page first differs, not who broke it: when one value changes, it is the value named,
  or the neighbour the JSON gives as `other`; a delimiter left dormant in another value may make it a third.
- **A file that cannot be read** as text, or that is not a regular file (a folder, a FIFO, a link to nothing), is a
  finding in its place, and so is a folder that cannot be listed.
- **What stands in a write's way:** below, under the pages' folder.
- **As data:** `check --json` prints `{"format": 1, "title", "items", "families", "cards", "pages", "findings"}`, each
  finding a stable `code`, its `file`, its `place` and its `params`, in the order of the text, in ASCII. Each value of a
  `place` is a text: the one the finding's sentence writes, but for `read`, the number of the `[[read]]` from 1, and
  for `closed`, which is empty; best effort when the value in the data is no text (an `id` given as a list). A code is
  never reused; each has a kind (`shape`, `rule`, `page`, `commit`), given in `src/aidd_notch/findings.py`. From the
  first release on, the codes and the keys of `[labels]` keep their names. A new code or parameter is an addition;
  `format` changes only when a field changes its meaning or goes.

## The state

- `state/<ID>.toml` holds a line for each ticked step (`on`, `by`, the `mark` of what the step says) and, once the item
  is closed, the closing (`on`, `by`, the `item_mark`, the `commits`). Only `step` and `close` write it: a tick adds one
  line, and the first also the `[done]` line above it.
- Every write holds a lock: `step`, `close`, `render` and `watch` create `.aidd-notch.lock` at the project's root and
  hold it from the write's first read to its last page. Another write waits for it 5 s at most, then exits 2 naming the
  file; `check`, `status` and `marks` never take it. A command killed mid-write leaves the file behind: when no write is
  running, delete it. Put `.aidd-notch.lock` in the project's `.gitignore`: a lock committed by mistake holds every
  clone.
- A write is judged before it is made. `step` and `close` build the new state in memory, and write nothing, exiting 2
  with one finding a line, when the item would be left with a finding: a tick without its proof, out of order, or on a
  stale card. A first `close` is also refused when the open item has a finding already.
- A step edited after its tick is ticked again with `step ID N --again`, one step at a time, since each answers only
  for its own step; or, once the item is closed, with `close ID --again`, which ticks again each edited step and opens
  its proof again. A step put before a ticked one, or a ticked step taken out, moves the ticks after it out of place:
  the card is put back, and `--again` is refused while a tick fits another step.
- A tick past one missing step is mended by ticking that step. Past two, ticking either is refused: delete the tick's
  line, then tick the steps in order.
- Marks alone cannot tell some changes from an edit: a step moved and edited at once, and a ticked step taken out with
  no tick after it, whose place the next step takes. Read the step again before `--again`.
- `close ID --again` settles a correction: it keeps when and by whom the item was done, and its commits unless new
  ones are given; git records who settled it. Work done after closing is a new item; a fix to what a closing
  attested takes the closing out first, then closes again.
- No command removes a record: delete a tick's line, or the closing's lines from `[closed]` down with the blank line
  above them, or the file when no record is left, or bring the file back from git; `check` holds the rest to the
  tool's form.
- A date is a day of the calendar, and `step` and `close` refuse one after today by the machine's clock; `check` does
  not read the clock.
- `close` asks git, last, whether each commit given exists, and passes only an object that is a commit. It asks the
  git that holds the project's root, for a `REPO` the card names and a card of one repository. When git is missing or
  takes over 10 s, the root is outside git, the clone is shallow and the commit may be older, or the card names more
  than one repository, the commit's repository cannot be reached, and the closing is refused, never passed. `check`
  never runs git.
- `commits` names the commit whose tree holds the work the closing attests. When an item closes in its own pull
  request, that is the branch's last commit before the closing, which a merge commit keeps in the history; when it
  closes after the merge, that is the merge. A pull request squashed or rebased makes new commits, so its item closes
  after the merge.
- `by` is what whoever runs `step` or `close` declares, and nothing verifies it: a signature on the commit names a key,
  not who ran the command.
- A closed item's proof is not opened again: a closing with a proof missing is refused, and the files may move on
  after it.
- What is promised: the lock is checked on a local disk, and best effort on a network one; a date after today is best
  effort; the calendar and git's answer are checked; that a commit given holds the tree that was judged is not.

## The pages' folder

The pages' folder is the tool's. `render` deletes only the files that have the form of a page (`ROADMAP.md`,
`STANDING.md`, `roadmap/<file>.md`, `cards/<ID>.md`, in any case of letters, and their `.partial`) and that the data
does not generate now, then writes each page whole; any other file stays. `check` names each regular file there that
the data does not generate, and says which `render` deletes and which it keeps. An entry there that cannot be told a
file or not, a link that loops or one into a folder locked away, is a finding in its place, and `render`, `step` and
`close` refuse while one is in a folder `render` lists. A name that starts with a dot (a `.DS_Store`) stays and is not
named. **A file written by hand with a page's form is deleted:** a `pages/roadmap/README.md` is the page of a family
`readme`. Even with no `notch.toml`, `render` no longer deletes a file that is no page, and `check` no longer names a
hidden one.

`render`, `step` and `close` write nothing, the state included, and exit 2 naming the path, when something stands in
their way, which `check` says first: a symbolic link anywhere in the path of a page or of a state, from the root in; a
file where a folder of the pages should be; a folder where a page should be; a link or a folder where a write puts its
partial copy. A folder swapped for a link while a write runs is best effort. A folder where a state should be is first
a state that does not read, a finding of shape: `check` names it, and they refuse as for any.

A family's `file` is lowercase ASCII: on a disk that does not tell `Base.md` from `base.md` (macOS, Windows), git keeps
the old name of a file renamed only in case, and CI sees another page. A project that had an uppercase `file` renames
it once with `git mv`.

## What a value may hold

- Every text is one line: no line break, and no control or invisible character (the Unicode 15.0 categories Cc, Cf, Zl
  and Zp, as a fixed table: the same on every Python).
- A `title` holds at most 60 characters, and any other text at most 160, counted in code points of the value as
  written, Markdown included.
- A list holds at most 6 entries in `done_when` and in `sketch`, 12 steps, and 5 in `do_not` and in `stop_if`.
  `done_when`, `sketch`, `step` and a step's `proof` are never empty.
- `done_when` is always a list, even of one condition: a text there is a finding of shape. Write `done_when = ["…"]`;
  a closed item so converted records it with `close ID --again`. The `about` of the map and of a family is optional, and
  a page without one draws no line for it.
- A text out of these limits is a finding of shape: `check` exits 1 without looking at the pages, and `render`,
  `status`, `step` and `close` exit 2 until it is fixed.
- On the page, a value is inline text that shows what it says: no HTML or comment, no struck text, no image, no link
  title or link with no text, no footnote, no link definition, and no control or invisible character, even one written
  as a reference such as `&#8203;`. A `proof_has` term is drawn as code that holds exactly the term.
- A `note` is part of its item: editing it makes an open item's card stale, and a closed item's closing, as any other
  edit does.
- In a state file, who (`by`) is one lowercase word, such as `agent` or `author`; a date is written `YYYY-MM-DD` in
  ASCII digits; a step is its number as the card counts it (`1`, never `01`); a mark is 8 hex digits.
- What is promised: the pages are checked against cmark-gfm 2025.10.22 with GitHub's extensions and footnotes. How wide
  a line looks on a screen is best effort. GitHub's math, which cmark-gfm does not know, is not checked.

## Contributing

How to run the tests, and how a change comes in, are in [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Security

To report a vulnerability, follow [`SECURITY.md`](SECURITY.md); do not open a public issue.

## License

MIT, the code and the logo. See [`LICENSE`](LICENSE).
