# AGENTS.md: the aidd-notch entry point

Read this first, whether you are a person joining the project or that person's AI.

## What it is

aidd-notch keeps a project's plan as data in TOML, checks it, generates its Markdown pages, and says where the work
stands; the [README](README.md) says how to start, and [`docs/`](docs/) holds the reference.

It is an independent project. Other projects use it as clients: each keeps its own data and pins a release. The first
two clients differ on purpose, one written in English and one in another language, and they are here to prove the idea.
**aidd-notch knows no client:** no client's name, vocabulary, folders or CI.

## Principles

- **A client's need enters as a capability with a neutral name and a case in an example project.** Never as a branch in
  the code for one client.
- **The format is closed.** No plugin, no page template per project, no field a user defines. A new need goes through a
  release. That is what keeps the tool from becoming the union of its clients' formats.
- **The machine reads data, never prose.** What a person wrote in the data goes into a page as a value, and the page is
  checked as the generator's text with each value in its place. A label of `notch.toml` is the generator's text: its
  form is checked when it is read, and a sweep in the tests proves that form, against the pinned renderer, in each
  place a label takes.
- **An item keeps no state, and neither does its card.** It is done when its state file closes it. Working on an item
  does not change its text.
- **Only the tool writes the state** (`step`, `close`, in `state/<ID>.toml`), in one form, so that a tick is a one-line
  diff after the first, which also writes the file's `[done]`; a person takes a closing out by hand, as
  [the state](docs/state.md) says, to reopen an item. Nothing writes a card but a person.
- **A closed card's proof is not opened again.** Its closing attests it, since a closing with a proof missing is
  refused, and today's files may move on.
- **The tool reads files and runs nothing a card says.**
- **Who does what:** only `render` imports the renderer, only `ops` writes, only `cli` prints.
- **Rigor follows the damage of an error.** A stop criterion is a measure over real data (the examples with their
  expected output, the tests passing), never "until a review finds nothing".
- **What is promised has three kinds,** and a text says which: checked against a reference; best effort; unknown.

## Layout

| Path | What it holds |
|---|---|
| `README.md`, `CONTRIBUTING.md`, `SECURITY.md` | the front door: what the tool is, an index, a quick start and how it works, and its translations, `README.<lang>.md`; where to start a contribution; how to report a vulnerability |
| `docs/` | the reference, a page per subject, each linked from the README's index: the example, the pieces, the commands, a project's `notch.toml`, what `check` finds, the state, the pages' folder and what a value may hold; and, in `docs/<lang>/`, each language's translation of it and of the guides, with the language's glossary |
| `src/aidd_notch/` | the package: `model` (the shape of the data), `store` (reading TOML and `notch.toml`, writing the state, the lock), `findings` (a finding as data, and its sentence), `labels` (the words of the pages, and their form), `marks`, `rules`, `state`, `repos` (what is asked of git), `pages` (the generator), `paths` (what stands in a write's way), `render` and `page_check` (the page against GitHub's renderer), `ops` (what can be asked), `cli` |
| `examples/shelf/`, `examples/estante/` | made-up projects, the second in Spanish with its own folders and labels, with the pages `render` generates from them |
| `roadmap/`, `cards/`, `state/`, `pages/` | this project's own roadmap, kept by the tool: its items, their cards, their state, and the pages generated from them |
| `notch` | runs this checkout's tool with nothing installed, and fills in who ticked a step and which commit a closing names |
| `tests/` | the example through the command line, one mistake at a time; the guarded writes; this roadmap, which never names the private folder; the launcher; the front door's index, its links and the example it shows (`test_front_door`), and the reader of its links against the pinned renderer (`test_doors`); the README's translations against the English (`test_translations`), and the rest of the documentation's (`test_doc_translations`) |
| `tools/` | scripts for checking code shape and CI results, and calibrating the renderer's memory |
| `.github/workflows/ci.yml` | installs the package, checks code shape, runs the tests against the installed copy, checks the examples and this roadmap, and verifies the renderer's calibration |
| `.github/ISSUE_TEMPLATE/`, `.github/pull_request_template.md` | the issue forms, for a defect and for a capability, and the pull request template |
| `.github/assets/logo/` | the logo, for a light theme and for a dark one |
| `.gitattributes` | this project's `pages/` marked as generated, for GitHub's diffs, and the READMEs, the guides and `docs/` kept in LF, for the git blob their translations name |

## How to run and test

```bash
pip install ".[test]"
pytest
aidd-notch --root examples/shelf check
aidd-notch --root examples/estante check
aidd-notch check
```

The tests run against the installed package, which is what a client installs: after a change, install again. The
launcher's tests, and those of a closing's commits, need git.

Linux CI checks an 8 MiB limit on resident memory growth after warm-up, both for 2,000 draws of a fixed roadmap
page and for 20,000 draws of an empty document. Memory release on macOS and Windows is best effort.
The calibration's offline verifier, which CI runs and which needs nothing installed, checks the recorded hashes of
`render.py`, the memory probe, its fixture and the memory test, that `pyproject.toml` pins in `dependencies` the
`cmarkgfm` the calibration measured, the recorded measurements against the bound, by more than their spread where a
side is expected, and the recorded report against the one it generates from them; it compares neither the rest of
`pyproject.toml` nor its own code. A change to one of those four files, or to the pin, fails it, and the tests, until
the calibration is measured again. Verifying the evidence files' provenance against the originating CI run's SHA-256
hashes is best effort, while those hashes remain available in the run.

With nothing installed, run any command as `./notch` from the root: `./notch step ID N` ticks by `agent` (`--author`
for `author`), `./notch close ID` as below, and `./notch check` runs in a container when `cmarkgfm` is missing. It
never fetches, commits or pushes; in a partial clone, git fetches the objects it reads.

## How an item closes

- **The agent closes an item when the author says the review is done** and the independent review (below) is done or
  waived by name, in the item's own pull request, with `by` set to `author`: the author's merge ratifies it. That `by`
  says who closed is a guarantee of this process, not of git: the signature does not tell the author from the agent,
  who works under the author's account. An item has one pull request open at a time.
- **To close,** on the item's own branch, never on one stacked on another branch: `git fetch`, merge `origin/main`,
  then `./notch close ID`, which names the branch's last commit. The closing is a commit of its own,
  `chore: close <the capability>`, with only `state/<ID>.toml` and `pages/`, pushed. A refusal says the route is wrong:
  `--commit` is given only on the author's word, and the author checks the commit it names.
- **After every merge of `main`,** run `./notch render` and commit `pages/` if it changed. A merge that conflicts is
  made locally: only in `pages/`, run `./notch render` and commit the merge; in `state/`, `cards/` or `roadmap/`, run
  `git merge --abort` and ask the author.
- **After the closing,** the branch takes only merges of `main` and commits that change only `pages/`, such as
  `./notch render` after a merge: anything else would come after the tree the closing attests. Never a rebase, "Update
  with rebase", an amend or a force-push, which would drop the commit the closing names.
- **A pull request that completes its item's card is merged only after the closing.** After an early merge the item
  stays open. If the work was right, it closes in a closing pull request: on an up-to-date local `main`,
  `./notch close ID` finds the merge; then `git switch -c close/<slug>`, the commit, and the pull request. If it needs
  fixes, each is a step the card grows by, in a second pull request of the item, which closes on its own branch.
- **An item done only after its merge** (a tag or a release, for example) takes its last tick in a pull request of its
  own, and closes on that branch.
- **A fix after the closing takes the closing out first:** on the item's branch before its merge; after it, in one pull
  request cut from `origin/main` after a fetch, with the reopening, the fix and the new closing. After the merge, never
  the reopening alone: `./notch close` then refuses the item. Reopening an item whose dependents have a step ticked
  leaves `check` with findings until it closes again: the pull request closes before its merge. Never `close --again` as
  a fix: it judges only the record it leaves, not the branch's tree.
  1. By hand, delete from `state/<ID>.toml` the closing's lines, from `[closed]` down, with the blank line above them;
     run `./notch render`, and commit `state/` and `pages/` as `chore: reopen <the capability>`. Not by a
     `git revert` of the closing, which conflicts after a `close --again`, nor of the item's merge, which takes its
     work out.
  2. Make the fix (below), and do what `check` asks of the reopened card.
  3. Close again with a first `close`, on the branch.
- **When a fix does not fit these steps,** because the card must change otherwise or its proof no longer holds in
  today's files, stop and ask the author: never put a term back only for the proof. After a merge that closed the
  item, a fix that grows the card, or changes what the item promises or what its card asks as proof, is a new item.
  If the fix's pull request was merged before its closing, the item closes in a closing pull request from `main`,
  whose `--commit` names that merge, which the author checks.
- **`main` takes no direct push.** A pull request merges only with a merge commit, once it is up to date with `main`,
  signed, and the check `tests` passes: a squash or a rebase makes new commits, and loses the one a closing names. The
  ruleset that enforces this is the author's, and no one bypasses it.

## Where we are

Where the work stands, and what comes next, is in [`pages/STANDING.md`](pages/STANDING.md), generated from this
project's own roadmap (`./notch status` says the same).

What is known to be wrong or missing today:

- GitHub draws `$…$` as math and `:ok:` as an emoji, which the pinned renderer shows as text: a value or a label can
  hide its text through them, and `check` finds nothing;
- a page's finding names where the page first differs, not the value that broke it;
- `status` speaks English whatever the project's language, and STANDING says it is what `status` prints, which is not
  word for word;
- a card that names two repositories cannot close through the tool yet;
- `./notch close` compares only a card's proofs on the disk with `HEAD`, and trusts what git stores: work outside them
  that git ignores, or a user's `clean` filter that drops a proof's term, is missing from the commit it names;
- after an early merge, a fix merged before its closing, with no step or by a step rewritten, is in no closing;
- the calibration cannot be measured again: today's `check` finds two findings in `examples/shelf` at its baseline
  commit, which a shallow clone does not have;
- in a partial clone, git fetches the objects `./notch close` reads, and offline it may close what it should refuse.

## For contributors (people or agents)

- **Everything is in English:** code, commits, pull requests and docs, but the documentation's translations,
  `README.<lang>.md` and `docs/<lang>/`, each in its language.
- **The translations follow the English.** Each English page, the README, a page of `docs/` or a guide, is the source
  of its translations: a change to it changes each in the same pull request, or asks the author to, who carries them
  for a change from outside. Each translation, and each change to one or to its mark but to its bar, is reviewed by an
  AI agent expert in its language who did not write it, in two passes, the translation alone and then against the
  English and the language's glossary, and names the git blob of the English it follows, which a test checks; a change
  only to the bar of languages re-marks them with no new review.
- **No real name** of a client, a company or a private project, in the examples too. An example is made up.
- **Commits:** a one-line conventional subject that names the capability, never an item's id, with no body and no
  attribution trailer; a merge keeps git's subject. A pull request's title follows the same rule. Every commit is
  signed: if signing fails, stop and ask, never turn it off.
- **One commit for each step of a card,** made when the step is ticked: that step's work and what the tick writes
  (`state/<ID>.toml` and `pages/`), nothing else. A step that writes its tests first may leave them failing:
  `git bisect start --first-parent` on `main` passes over them.
- **A fix that is not a step,** one a review asks for or one after a closing, is a commit of its own, made before the
  item closes, with a test when it changes what the code does.
- **A failing test counts only for the reason you predicted.** Before the first run, write down which tests fail and
  why; then read each failure's message against that list.
- **A plan comes before a branch,** with a section "Contracts, boundaries and proof", and the author approves it.
- **An agent pushes its branch and opens the pull request as a draft when the suite passes;** only the author marks it
  ready, once the independent review is done or waived by name and, if the item closes there, after the closing (best
  effort: the agent works under the author's account). The agent never merges, and never pushes to `main`.
- **An independent review** is by an agent or a person who is not the author and did not write the work: it contrasts
  the plan with the diff and tries its failure cases.
- **A pull request that changes only `state/` and `pages/`** needs no plan and no independent review, only the checks;
  one whose diff of a state file writes or rewrites a closing, or removes or rewrites a line, waits before its merge
  for the author to check what it names.
- **Code shape:** `python tools/check_code_shape.py` checks UTF-8 code, complexity at most 9 per function with
  Ruff 0.17.6 C901 and at most 370 lines per code file, over `src tests tools notch`.
- **Comments say only why.** No reference to a plan, a decision or a step.
- **`.local/` is private and git-ignored.** Nothing in the repository, the roadmap or a card depends on its content, so
  any file in it can be deleted without breaking `check` or CI. Each file there has a known end, and what must last is
  promoted to the repository before it.
