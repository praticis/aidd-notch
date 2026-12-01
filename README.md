# aidd-notch

A project's plan as data. The items of a roadmap, the execution card of each item and the state of the work live in
TOML files; the Markdown pages a person reads are generated from them; and one command says where the work stands.

It exists for work done across many sessions, by people and by AI agents: the order of the work, the state of each item
and the next step have to be in the repository, where whoever arrives reads them and goes on.

**Status: early.** The first step of the build order is done: the package runs, with one example and its tests. There
is no release yet, and the formats may still change. `AGENTS.md` says what comes next.

## The pieces

| Piece | Where | Who writes it |
|---|---|---|
| **The item:** what to do, and when it is done | `roadmap/<family>.toml` | whoever plans |
| **The execution card:** how to do it, step by step, each step with the proof it leaves | `cards/<ID>.toml` | written before the item starts |
| **The state:** the steps ticked, and the closing | inside the card | the tool, through `step` and `close` |
| **The pages** | `pages/` | nobody: they are generated |

An item keeps no state. It is done when its card is closed, and in progress when a step of its card is ticked.

## Try it

It needs Python 3.11 or later.

```bash
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

`examples/shelf` is a made-up project: eight items in two families, and three cards (one closed, one in progress, one
written and not started). Its `pages/` folder holds what `render` generates.

| Command | What it does |
|---|---|
| `check` | the shape of the data, the rules, the cards and the pages; exit 1 with a finding |
| `status` | where the work stands: done, in progress with its next step, what can start, what waits |
| `render` | writes the pages again from the data |
| `watch` | writes the pages again whenever a TOML file is saved |
| `step ID N --by WHO` | ticks a step of a card, and writes the pages again |
| `close ID --by WHO --commit REPO@HASH` | closes a card |
| `marks` | the mark of each item and of each file a card tells to read |
| `fmt` | writes each card in the form the tool writes one |

## What `check` finds

- **The shape of the data:** a key the format does not know, one that is missing, a value of another kind.
- **The rules:** one way for an item to end; dependencies that exist and close no cycle; a card up to date with its item
  and with what it tells to read; steps in order; each ticked step with its proof, the file there and holding what the
  step asks for.
- **The pages:** a page that is not what the data generates now, and a page that would not show what the data says. Each
  page is drawn by GitHub's renderer and must be the generator's text with each value in its place, and nothing else.

## License

MIT. See `LICENSE`.
