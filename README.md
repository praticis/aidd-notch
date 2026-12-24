<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo/signature-dark.svg">
    <img src=".github/assets/logo/signature-light.svg" alt="aidd-notch logo: a woodpecker head with a notched red crest and a red beak" height="100">
  </picture>
  <br>
  <a href="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml"><img src="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml/badge.svg?branch=main" alt="CI status of the main branch"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

**aidd-notch keeps a project's plan as data.** The items of a roadmap, the execution card of each item and the state of
the work live in TOML files; the Markdown pages a person reads are generated from them; and one command says where the
work stands.

It exists for work done across many sessions, by people and by AI agents: the order of the work, the state of each item
and the next step have to be in the repository, where whoever arrives reads them and goes on.

**Status: early.** There is no release yet, and the formats may still change. This project keeps its own roadmap with
the tool, at the repository's root: [`pages/STANDING.md`](pages/STANDING.md) says what is done, where the work stands
and what comes next.

## Contents

**Reference**

- [What it looks like](docs/example.md): an item and a step of a card, from the example project.
- [The pieces](docs/pieces.md): the item, the card, the state and the pages, and who writes each.
- [Commands](docs/commands.md): what each command does, and what its exit code says.
- [A project's `notch.toml`](docs/notch-toml.md): its folders, language, labels, slices and repositories.
- [What `check` finds](docs/check.md): each kind of finding, from the shape of the data to what stands in a write's way.
- [The state](docs/state.md): what `step` and `close` write, the lock, and what is promised.
- [The pages' folder](docs/pages-folder.md): what `render` deletes, what it keeps, and what stands in a write's way.
- [What a value may hold](docs/values.md): the limits of a text, and how a page shows it.

**This project**

- [Where the work stands](pages/STANDING.md): this project's own roadmap, kept by the tool, and what comes next.
- [Contributing](CONTRIBUTING.md): how to run the tests, and how a change comes in.
- [Security](SECURITY.md): how to report a vulnerability, in private; never in a public issue.
- [License](LICENSE): MIT, the code and the logo.

## Quick start

It needs Python 3.11 or later, and is tested on Linux with 3.11, 3.12, 3.13, 3.14 and 3.15. Where `cmarkgfm`, which it
depends on, has no ready-made package, as on Python 3.15 today, `pip` compiles it, and needs a C compiler. There is no
release yet, so install from a clone (on an externally managed Python, PEP 668, make and activate a virtual environment
before `pip install .`):

```bash
git clone https://github.com/praticis/aidd-notch.git
cd aidd-notch
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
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

`examples/shelf` is a made-up project: eight items in two families, and three cards (one closed, one in progress, one
written and not started). Its `pages/` folder holds what `render` generates. `examples/estante` is its twin in Spanish,
with folders of other names and its own labels, given in its `notch.toml`, which also lists its slices and declares a
second repository; one of its items closed with no card, and one with a commit of each repository. In a checkout of this
repository, `./notch status` runs the checkout's tool on this project's own roadmap, with nothing installed.

## How it works

1. An item of the roadmap says what to do and when it is done, or, as a sketch, what it lacks to have an end, in
   `roadmap/<family>.toml`.
2. Its execution card says how, step by step, each step with the proof it leaves, in `cards/<ID>.toml`.
3. `step` ticks a step and `close` closes the item, in `state/<ID>.toml`: only the tool writes the state, and a
   person only deletes a record by hand.
4. `render` writes the Markdown pages from the data, and `check` says what does not hold, from the shape of the data
   to the pages.
5. `status` says what is done, what is in progress and its next step, what can start and what waits.
