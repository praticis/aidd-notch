# aidd-notch

A project's plan as data. The items of a roadmap, the execution card of each item and the state of the work live in
TOML files; the Markdown pages a person reads are generated from them; and one command says where the work stands.

It exists for work done across many sessions, by people and by AI agents: the order of the work, the state of each item
and the next step have to be in the repository, where whoever arrives reads them and goes on.

**Status: early.** The first two steps of the build order are done: the package runs, with one example and its tests,
and every value is a short line that the page shows as written. There is no release yet, and the formats may still
change. This project keeps its own roadmap with the tool, at the repository's root:
[`pages/STANDING.md`](pages/STANDING.md) says where the work stands and what comes next.

## The pieces

| Piece | Where | Who writes it |
|---|---|---|
| **The item:** what to do, and when it is done | `roadmap/<family>.toml` | whoever plans |
| **The execution card:** how to do it, step by step, each step with the proof it leaves | `cards/<ID>.toml` | written before the item starts |
| **The state:** the steps ticked, and the closing | `state/<ID>.toml` | the tool alone, through `step` and `close` |
| **The pages** | `pages/` | nobody: they are generated |

An item keeps no state, and neither does its card: the state file says which steps are ticked and whether the item is
closed. People write the items and the cards; only the tool writes the state.

## Try it

It needs Python 3.11 or later.

```bash
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

`examples/shelf` is a made-up project: eight items in two families, and three cards (one closed, one in progress, one
written and not started). Its `pages/` folder holds what `render` generates. In a checkout of this repository,
`./notch status` runs the checkout's tool on this project's own roadmap, with nothing installed.

| Command | What it does |
|---|---|
| `check` | the shape of the data, the rules, the cards and the pages; exit 1 with a finding |
| `status` | where the work stands: done, in progress with its next step, what can start, what waits |
| `render` | writes the pages again from the data |
| `watch` | writes the pages again whenever a TOML file is saved |
| `step ID N --by WHO` | ticks a step in `state/<ID>.toml`, and writes the pages again; `--again` ticks again a step of an open item edited after its tick |
| `close ID --by WHO --commit REPO@HASH` | closes an item; `close ID --again` records a correction made after closing |
| `marks` | the mark of each item and of each file a card tells to read |

## What `check` finds

- **The shape of the data:** a key the format does not know, one that is missing, a value of another kind, and a text or
  a list out of its limits (below).
- **The rules:** one way for an item to end; dependencies that exist and close no cycle; an open item's card up to date
  with its item and with what it tells to read; steps in order; each ticked step with its proof, the file there and
  holding what the step asks for.
- **The state:** a tick that no longer fits its step (edited, or moved by a step put before it or taken out); a closed
  item edited since it closed; a state file with no item or no card, a record of a step the card does not have, and a
  file not in the one form the tool writes.
- **The pages:** a page that is not what the data generates now, and a page that would not show what the data says. Each
  page is drawn by GitHub's renderer and must be the generator's text with each value in its place, and nothing else.

## The state

- `state/<ID>.toml` holds a line for each ticked step (`on`, `by`, the `mark` of what the step says) and, once the item
  is closed, the closing (`on`, `by`, the `item_mark`, the `commits`). Only `step` and `close` write it: a tick adds one
  line, and the first also the `[done]` line above it.
- A step edited after its tick is ticked again with `step ID N --again`, or, once the item is closed, with
  `close ID --again`. A step put before a ticked one, or a ticked step taken out, moves the ticks after it out of place:
  the card is put back, and `--again` is refused while a tick fits another step.
- Marks alone cannot tell some changes from an edit: a step moved and edited at once, and a ticked step taken out with
  no tick after it, whose place the next step takes. Read the step again before `--again`.
- `close ID --again` settles a correction: it keeps when and by whom the item was done, and its commits unless new
  ones are given; git records who settled it. Work done after closing is a new item.
- No command removes a record: delete a tick's line, or the closing's lines from `[closed]` down with the blank line
  above them, or the file when no record is left, or bring the file back from git; `check` holds the rest to the
  tool's form.

## What a value may hold

- Every text is one line: no line break, and no control or invisible character (the Unicode 15.0 categories Cc, Cf, Zl
  and Zp, as a fixed table: the same on every Python).
- A `title` holds at most 60 characters, and any other text at most 160, counted in code points of the value as
  written, Markdown included.
- A list holds at most 6 entries in `done_when` and in `sketch`, 12 steps, and 5 in `do_not` and in `stop_if`.
  `done_when`, `sketch`, `step` and a step's `proof` are never empty.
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

## License

MIT. See `LICENSE`.
