# Commands

[← Contents](../README.md#contents)

| Command | What it does |
|---|---|
| `check` | the shape of the data, the rules, the cards and the pages; exit 1 with a finding; `--json` gives the findings as data |
| `status` | where the work stands: done, in progress with its next step, what can start, what waits |
| `render` | writes the pages again from the data |
| `watch` | writes the pages again whenever a TOML file is saved |
| `step ID N --by WHO` | ticks a step in `state/<ID>.toml`, unless git ignores its proof, and writes the pages again; `--again` ticks again a step of an open item edited after its tick |
| `close ID --by WHO --commit REPO@HASH` | closes an item, once git has each commit given, one for each repository of its card, and they hold the card's proofs; `--no-card` closes an item that has no card; `close ID --again` records a correction made after closing |
| `closings A..B` | what a range adds after the commit named by a closing that the range writes: work, or a merge that git does not make alone; exit 1 with a finding; `--json` gives it as data |
| `marks` | the mark of each item and of each file a card tells to read |

Only `step`, `close` and `closings` ask git, and `check` never does. For the root's repository, the git they ask is the
one the project's folder is in: in a project with no git of its own, inside a folder that another git holds, that one
answers. When it ignores the project, run `git init` in the project's root.

Each command exits 0 with nothing to say, 1 with a finding, 2 when what was asked cannot be done (nothing is written),
and 3 when an unexpected failure stopped it: a write may have been left half done, and `check` says what stands. A
reader that closes its end of stdout (`check | head`), and a stream closed before the start, stop nothing. `watch`
writes the pages and says what `check` finds whenever the data or `notch.toml` changes, and exits 0 when it is
stopped. A write of `watch` refused because another write holds the lock is tried again once the lock is free, with no
change of the data; one refused for another cause waits for the next change.
