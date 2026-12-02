# AGENTS.md: the aidd-notch entry point

Read this first, whether you are a person joining the project or that person's AI.

## What it is

aidd-notch keeps, checks and shows a project's plan: its items, the execution card of each item, and the state of the
work. The data live in TOML, the Markdown pages are generated from them, and a command says where the work stands.

It is an independent project. Other projects use it as clients: each keeps its own data and pins a release. The first
two clients differ on purpose, one written in English and one in another language, and they are here to prove the idea.
**aidd-notch knows no client:** no client's name, vocabulary, folders or CI.

## Principles

- **A client's need enters as a capability with a neutral name and a case in an example project.** Never as a branch in
  the code for one client.
- **The format is closed.** No plugin, no page template per project, no field a user defines. A new need goes through a
  release. That is what keeps the tool from becoming the union of its clients' formats.
- **The machine reads data, never prose.** What a person wrote goes into a page as a value, and the page is checked as
  the generator's text with each value in its place.
- **An item keeps no state, and neither does its card.** It is done when its state file closes it. Working on an item
  does not change its text.
- **Only the tool writes the state** (`step`, `close`, in `state/<ID>.toml`), in one form, so that a tick is a one-line
  diff after the first, which also writes the file's `[done]`. Nothing writes a card but a person.
- **The tool reads files and runs nothing a card says.**
- **Who does what:** only `render` imports the renderer, only `ops` writes, only `cli` prints.
- **Rigor follows the damage of an error.** A stop criterion is a measure over real data (the examples with their expected
  output, the tests passing), never "until a review finds nothing".
- **What is promised has three kinds,** and a text says which: checked against a reference; best effort; unknown.

## Layout

| Path | What it holds |
|---|---|
| `src/aidd_notch/` | the package: `model` (the shape of the data), `store` (reading TOML, writing the state), `marks`, `rules`, `state`, `pages` (the generator), `render` and `page_check` (the page against GitHub's renderer), `ops` (what can be asked), `cli` |
| `examples/shelf/` | a made-up project, with the pages `render` generates from it |
| `roadmap/`, `cards/`, `state/`, `pages/` | this project's own roadmap, kept by the tool: its items, their cards, their state, and the pages generated from them |
| `notch` | runs this checkout's tool with nothing installed, and fills in who ticked a step and which merge closed a card |
| `tests/` | the example through the command line: as it is, with one mistake at a time, and through an ordinary change; this roadmap, which never names the private folder; the launcher |
| `.github/workflows/ci.yml` | installs the package, runs the tests against the installed copy, checks the example and this roadmap |

## How to run and test

```bash
pip install ".[test]"
pytest
aidd-notch --root examples/shelf check
aidd-notch check
```

The tests run against the installed package, which is what a client installs: after a change, install again. The
launcher's tests need git.

With nothing installed, from the root: `./notch status`; `./notch step ID N`, by `agent` (or `author` with `--author`),
and with `--again` after the step is edited; `./notch close ID` on `main` after the merge, which it finds, and
`./notch close ID --again` after a correction; `./notch check`, in a container when `cmarkgfm` is missing. It never
commits or pushes.

## Where we are

Where the work stands, and what comes next, is in [`pages/STANDING.md`](pages/STANDING.md), generated from this
project's own roadmap (`./notch status` says the same). Done before the roadmap came here:

1. **Done:** the package, with the example in English, its CI and the tests of seven mistakes.
2. **Done:** short values: every text is one line of at most 160 characters, and a title of at most 60, with a ceiling
   on how many lines a list holds and no control or invisible character; one optional `note` per item, and no prose. A
   value the page would hide or draw as something else is a finding.

What is known to be wrong or missing today:

- GitHub draws `$…$` as math, which the pinned renderer shows as text: a value can hide its text through math, and
  `check` finds nothing;
- no lock on a write, and `step` ticks a step out of order or on a stale card (`check` finds it afterwards);
- a date that is no day of the calendar (`2026-02-30`) passes the form of a date;
- a finding is still a sentence, not data, and the paths and the labels are fixed in the code;
- a closing commit's existence is not asked of git, and the renderer keeps memory at every call.

## For contributors (people or agents)

- **Everything is in English:** code, commits, pull requests and docs.
- **No real name** of a client, a company or a private project, in the examples too. An example is made up.
- **Commits:** a one-line conventional subject that names the capability, never an item's id, with no body and no
  attribution trailer; signed. A pull request's title follows the same rule.
- **One commit for each step of a card,** made when the step is ticked: that step's work and its tick in
  `state/<ID>.toml`, nothing else.
  A step that writes its tests first may leave them failing in its commit; a pull request is merged with a merge
  commit, so `git bisect start --first-parent` on `main` passes over them. If signing fails, stop and ask; never turn
  it off.
- **An agent pushes only when the suite passes and the author says so.**
- **A failing test counts only for the reason you predicted.** Before the first run, write down which tests fail and
  why; then read each failure's message against that list.
- **A plan comes before a branch,** with a section "Contracts, boundaries and proof", and the author approves it.
- **Code shape:** complexity at most 9 per function, and at most 370 lines in each file of code.
- **Comments say only why.** No reference to a plan, a decision or a step.
- **`.local/` is private and git-ignored.** Nothing in the repository, the roadmap or a card depends on its content, so
  any file in it can be deleted without breaking `check` or CI. Each file there has a known end, and what must last is
  promoted to the repository before it.
