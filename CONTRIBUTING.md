# Contributing to aidd-notch

The rules for a pull request, from anyone, are in [`AGENTS.md`](AGENTS.md):

- [Every change](AGENTS.md#every-change), for every pull request.
- [A pull request from outside](AGENTS.md#a-pull-request-from-outside), for one from anyone but the maintainers.

What a change made inside the project asks is there too. This page says where to start.

## What helps

- **A defect:** open an issue with the command you ran, what it printed (`check --json` gives the findings as data) and
  what you expected. A copy of an example project cut down to the case helps most.
- **A need the format does not meet:** open an issue that names it as a capability, as the
  [principles](AGENTS.md#principles) ask, with a case in an example project.
- **A sentence that misleads,** in the README, in `docs/` or in a page: a pull request that mends it. A change to a page
  that has translations (the README, a page of `docs/`, this guide or the security policy) carries its translations,
  `README.<lang>.md` and those in `docs/<lang>/`, or asks the maintainers to carry them.

## Before a change

- How to install, run the tests and check the examples: [How to run and test](AGENTS.md#how-to-run-and-test).
- Where each part of the code lives: [Layout](AGENTS.md#layout).
- What a change must be, and what one made inside the project asks:
  [For contributors](AGENTS.md#for-contributors-people-or-agents).
- How an item of this project's roadmap closes: [How an item closes](AGENTS.md#how-an-item-closes).
- Where the work stands, and what comes next: [`pages/STANDING.md`](pages/STANDING.md).

## A pull request of your own

- Run what CI runs, as [How to run and test](AGENTS.md#how-to-run-and-test) says, and, before you push,
  `python tools/check_pull_request.py --range upstream/main..HEAD --title "…"`, with `upstream` the remote of this
  repository: the `main` of a fork may be behind.
- GitHub's web editor signs a commit, but change the subject it proposes, `Update <file>`, for one of the rule.
- Each run of CI on a pull request from a fork waits for a maintainer to approve it, and one with a conflict runs no
  checks.
- A change that carries translations has each reviewed in its language by an AI agent that did not write it, and its
  description says who reviewed each, and at which commit. Without them, a maintainer asks for them once; if you say you
  cannot bring them, or give no answer in 14 days, a maintainer may add them to your branch, and after such a silence
  may also mark your pull request ready. Leave it open to edits by maintainers, GitHub's box that lets those with write
  access to this repository push to its branch, which a fork of your personal account has.
