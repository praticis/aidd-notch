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
- **A closed card's proof is not opened again.** Its closing attests it, since a closing whose commits lack a proof is
  refused, and today's files may move on; only `close --again` reads it, in those commits.
- **The tool reads files and runs nothing a card says.**
- **Who does what:** only `render` imports the renderer, only `ops` writes (each write under the project's lock), only
  `cli` prints.
- **Rigor follows the damage of an error.** A stop criterion is a measure over real data (the examples with their
  expected output, the tests passing), never "until a review finds nothing". Those who judge the same work each write
  what they find before they read another's, and a finding holds by what reproduces it or the text it cites, never by
  how many share it (best effort).
- **What is promised has three kinds,** and a text says which: checked against a reference; best effort; unknown.

## Layout

| Path | What it holds |
|---|---|
| `README.md`, `CONTRIBUTING.md`, `SECURITY.md` | the front door: what the tool is, an index, a quick start and how it works, and its translations, `README.<lang>.md`; where to start a contribution, which points to the rules for a pull request; how to report a vulnerability |
| `docs/` | the reference, a page per subject, each linked from the README's index: the example, the pieces, the commands, a project's `notch.toml`, what `check` finds, the state, the pages' folder and what a value may hold; and, in `docs/<lang>/`, each language's translation of it and of the guides, with the language's glossary |
| `src/aidd_notch/` | the package: `model` (the shape of the data), `store` (reading TOML and `notch.toml`, writing the state), `inside` (where a path resolves, and whether that is in the project's root), `lock` (the lock a write holds, which only `ops` takes: it makes and deletes `.aidd-notch.lock`), `findings` (a finding as data, and its sentence), `labels` (the words of the pages, and their form), `marks`, `rules`, `state`, `reach` (which repository a proof is in, and its text there), `repos` (what is asked of git), `closings` (what a range adds after the commit a closing names), `pages` (the generator), `paths` (what stands in a write's way), `render` and `page_check` (the page against GitHub's renderer), `ops` (what can be asked), `cli` |
| `examples/shelf/`, `examples/estante/` | made-up projects, the second in Spanish with its own folders and labels, with the pages `render` generates from them |
| `roadmap/`, `cards/`, `state/`, `pages/` | this project's own roadmap, kept by the tool: its items, their cards, their state, and the pages generated from them |
| `notch` | runs this checkout's tool with nothing installed, and fills in who ticked a step and which commit a closing names |
| `tests/` | the example through the command line, one mistake at a time; the guarded writes; this roadmap, which never names the private folder; the launcher; the versions of Python that CI runs (`test_ci`); the front door's index, its links and the example it shows (`test_front_door`); the README's translations against the English (`test_translations`), and the rest of the documentation's (`test_doc_translations`) |
| `tools/` | scripts for checking code shape, a pull request's commits and title, and CI results, and calibrating the renderer's memory |
| `.github/workflows/ci.yml` | on each version of Python it names, installs the package, checks code shape, runs the tests against the installed copy, checks the examples and this roadmap, and verifies the renderer's calibration, on a full clone; the check `tests` passes only when every version did |
| `.github/workflows/commits.yml` | checks each commit of a pull request, and its title, against the rule on commits, and what the pull request adds after the commit a closing of its own names: the check `commits` |
| `.github/CODEOWNERS` | the maintainers, who own every file |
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
launcher's tests, and those of what `step`, `close` and `closings` ask of git, need git; those of `closings`, 2.41 or
newer.

CI runs the suite on each Python from the oldest the package takes to the newest released; while working, one is enough.
The check `commits` and the launcher's container use 3.12: the container has no C compiler, so its version is one with a
ready-made `cmarkgfm`. A test holds that no version is skipped, that these two are among them, and that the READMEs name
them all. The oldest leaves only after its end of life, and a new one comes in when the suite passes on it: both best
effort.

Linux CI checks an 8 MiB limit on resident memory growth after warm-up, both for 2,000 draws of a fixed roadmap
page and for 20,000 draws of an empty document. Memory release on macOS and Windows is best effort.
The calibration's offline verifier, which CI runs and which needs nothing installed, checks the recorded hashes of
`render.py`, the memory probe, its fixture and the memory test, that `pyproject.toml` pins in `dependencies` the
`cmarkgfm` the calibration measured, the recorded measurements against the bound, by more than their spread where a
side is expected, and the recorded report against the one it generates from them; it compares neither the rest of
`pyproject.toml` nor its own code. A change to one of those four files, or to the pin, fails it, and the tests, until
the calibration is measured again. Verifying the evidence files' provenance against the originating CI run's SHA-256
hashes is best effort, while those hashes remain available in the run.

With nothing installed, run any command as `./notch` from the root: `./notch step ID N` ticks by `agent` (`--author` for
`author`, the tool's word, in the state, the roadmap and the pages it writes, for the author of a change, whom
[For contributors](#for-contributors-people-or-agents) names), `./notch close ID` as below, and `./notch check` runs in
a container when `cmarkgfm` is missing. It never fetches, commits or pushes; in a partial clone, git fetches the objects
it reads, but for `closings`, which refuses one that lacks them.

## How an item closes

- **The agent closes an item when the author says the review is done** and the independent review (below) is done or
  waived by name, in the item's own pull request, with `by` set to `author`: a maintainer's merge ratifies it. That `by`
  says who closed is a guarantee of this process, not of git: the signature does not tell the author from the agent, who
  works under the account of the author it works for. An item has one pull request open at a time.
- **To close,** on the item's own branch, never on one stacked on another branch: `git fetch`, merge `origin/main`, then
  `./notch close ID`, which names the branch's last commit. The closing is a commit of its own,
  `chore: close <the capability>`, with only `state/<ID>.toml` and `pages/`, pushed. A refusal that names no finding
  says the route is wrong: `--commit` is given only on the author's word, and the author checks the commit it names.
- **An item with no card closes only on the author's word,** as above, but by
  `./notch close ID --no-card --commit aidd-notch@HASH`, with the branch's last commit. Deleting its state file reopens
  it.
- **After every merge of `main`,** run `./notch render` and commit `pages/` if it changed. A merge that conflicts is
  made locally, by the first of these that fits:
  1. In `state/`, `cards/` or `roadmap/`, or where one side's change would have to go, as in a file one side deleted,
     run `git merge --abort` and ask the author how to resolve it; then make it so, by 3 or 4. What is made from other
     files, as `pages/` or a translation's mark, is no such change: it is made again.
  2. Only in `pages/`, run `./notch render` and commit the merge.
  3. Elsewhere, on a branch whose item is closed, abort the merge, take its own closing out as a fix does (below), merge
     again by 4, and close again, on the author's word, once the resolution is reviewed, or that review waived. One
     already resolved over the closing has the closing taken out at once, and then closes again in the same way; if its
     pull request is merged already, ask the author instead.
  4. Elsewhere, resolve it, run `./notch render` and the tests, and commit the merge.
- **After the closing,** the branch takes only merges of `main` with no conflict outside `pages/`, commits that change
  only `pages/`, such as `./notch render` after a merge, and the one that takes the closing out: anything else would
  come after the tree the closing attests. Never a rebase, "Update with rebase", an amend or a force-push, which would
  drop the commit the closing names. `./notch closings origin/main..HEAD`, which the check `commits` runs, finds
  anything else but a change to a state, or a rewrite that loses neither that commit nor work.
- **A pull request that completes its item's card is merged only after the closing.** After an early merge the item
  stays open. If the work was right, it closes in a closing pull request: on an up-to-date local `main`,
  `./notch close ID` finds the merge; then `git switch -c close/<slug>`, the commit, and the pull request, with nothing
  but `state/` and `pages/`. If it needs fixes, each is a step the card grows by, in a second pull request of the item,
  which closes on its own branch.
- **An item done only after its merge** (a tag or a release, for example) takes its last tick in a pull request of its
  own, and closes on that branch.
- **A fix after the closing takes the closing out first:** on the item's branch before its merge; after it, in one
  pull request cut from `origin/main` after a fetch, with the reopening, the fix and the new closing. Until the item
  closes again, a push goes only to a draft. After the merge, never the reopening alone: `./notch close` then refuses
  the item. Reopening an item whose dependents have a step ticked leaves `check` with findings until it closes again.
  Never `close --again` as a fix: it judges only the record it leaves, not the branch's tree.
  1. By hand, delete from `state/<ID>.toml` the closing's lines, from `[closed]` down, with the blank line above them;
     run `./notch render`, and commit `state/` and `pages/` as `chore: reopen <the capability>`. Not by a
     `git revert` of the closing, which conflicts after a `close --again`, nor of the item's merge, which takes its
     work out.
  2. Make the fix (below), and do what `check` asks of the reopened card.
  3. Close again with a first `close`, on the branch.
- **When a fix, or a merge of `main` on the branch of an open or reopened item, does not fit its steps,** because the
  card must change in a way `check` does not ask for, or its proof no longer holds in today's files, stop and ask the
  author: never put a term back only for the proof. After a merge that closed the item, a fix that grows the card, or
  changes what the item promises or what its card asks as proof, is a new item. If the fix's pull request was merged
  before its closing, the item closes in a closing pull request from `main`, whose `--commit` names that merge, which
  the author checks.
- **`main` takes no direct push.** A pull request merges only with a merge commit, once it is up to date with `main`,
  signed, and the checks `tests` and `commits` pass: a squash or a rebase makes new commits, and loses the one a closing
  names. The ruleset that enforces this is the maintainers', and no one bypasses it.

## Where we are

Where the work stands, and what comes next, is in [`pages/STANDING.md`](pages/STANDING.md), generated from this
project's own roadmap (`./notch status` says the same).

What is known to be wrong or missing today:

- GitHub draws `$…$` as math and `:ok:` as an emoji, which the pinned renderer shows as text: a value or a label can
  hide its text through them, and `check` finds nothing;
- a page's finding names where the page first differs, not the value that broke it;
- `status` speaks English whatever the project's language, and STANDING says it is what `status` prints, which is not
  word for word;
- with no change of the data, `watch` tries again only a write refused because another write held the lock: not one
  refused because the lock cannot be made or something is in the way of the pages, nor data unreadable for a moment;
- a page that cannot be written, as in a folder closed to writes, stops `watch` with exit 3;
- a proof or a file to read may be any file inside the root but one in `.git`, and a proof also one inside a repository
  `notch.toml` declares: `check` says whether a proof holds a term the card names, and shows, as `marks` does, the mark
  of a file to read;
- `step` and `close` refuse a proof that git ignores, but `step` ticks one that is a link to a file git ignores, which
  only the closing refuses; and `check`, which asks git nothing, says nothing of one ticked before, nor of a file to
  read;
- `./notch close` compares only a card's proofs on the disk with `HEAD`, and a closing reads only them in its commits:
  work outside them that git ignores, or that a user's `clean` filter drops, is missing from the commit it names;
- `./notch close` runs the `clean` or `process` filter that a repository's settings name, to compare its tree and its
  proofs with `HEAD`;
- a `[[repo]]` that changes folder under a closed item, and a closing written by hand whose commits lack a proof, are
  found only by the next `close --again`, and by none when the one commit is the root's and stays;
- `./notch check` in a container sees no repository beside the root: a proof there is said not checked;
- the examples' commits are made up, so `close --again` refuses an edited step of a closed card there, and its mark is
  changed by hand;
- after an early merge, a fix merged before its closing, with no step or by a step rewritten, is in no closing;
- `closings`, which the check `commits` runs, finds work committed after a closing, or a conflict resolved over it, but
  not a fix that never took its item's closing out, or that a `close --again` records; and a merge that another git, its
  options or a program its settings name made can be refused, until the item closes again;
- the calibration cannot be measured again: today's `check` finds two findings in `examples/shelf` at its baseline
  commit, which a shallow clone does not have; until it can, the pin of `cmarkgfm` cannot move;
- a character newer than Unicode 14.0, in a label, a repository's name or a path, can be taken by one version of Python
  and refused by another;
- in a partial clone, git fetches the objects a closing reads; offline, a proof not there is refused, but `./notch
  close` may misread the history, and close what it should refuse;
- in a repository of git's SHA-256 format, a commit's whole hash, of 64 digits, is refused, and `./notch close` with it:
  `close` takes its first 40;
- a closing's `by` is what was declared: a pull request can write one, and only a maintainer's reading finds it.

## For contributors (people or agents)

The maintainers own this project: its rules, its roadmap, its ruleset and its merges. They are the people the one line
of [`.github/CODEOWNERS`](.github/CODEOWNERS) names on `main`; write access alone makes no one a maintainer. Every
change follows the first part. A change made inside the project, by a maintainer or by an agent working for one, also
follows the second; a pull request from anyone else comes from outside, whatever access they have, and follows the
third. The author of a change made inside the project, an item's or not, is the maintainer who develops it, or for whom
an agent does, and an item's author is the author of the change under way for it: the maintainers govern the project,
and the author develops the change and decides on it up to its merge. Opening a pull request,
which GitHub calls being its author, makes no one the author here, nor does being a commit's git author.
[CONTRIBUTING.md](CONTRIBUTING.md) says how a change comes in.

### Every change

- **Everything is in English:** code, commits, pull requests and docs, but the documentation's translations,
  `README.<lang>.md` and `docs/<lang>/`, each in its language.
- **The translations follow the English.** Each English page, the README, a page of `docs/` or a guide, is the source of
  its translations: a change to it changes each in the same pull request, or asks a maintainer to; for a change from
  outside, [A pull request from outside](#a-pull-request-from-outside) says how. Each translation, and each change to
  one or to its mark but to its bar, is reviewed by an AI agent expert in its language who did not write it, in two
  passes, the translation alone and then against the English and the language's glossary, and names the git blob of the
  English it follows, which a test checks; a change only to the bar of languages re-marks them with no new review.
- **No real name** of a client, a company or a private project, in the examples too. An example is made up.
- **Commits:** a one-line subject `type: words` that names the capability, with a type of `feat`, `fix`, `docs`,
  `test`, `chore`, `ci` or `refactor` and no scope; never an item's id; no body and no trailer (`Co-Authored-By` and
  `Signed-off-by` are trailers); a merge keeps git's subject. A pull request's title follows the same rule. Every
  commit is signed: if signing fails, stop, never turn it off; an agent asks whoever it works for.
- **A change to what the code does comes with a test,** in the same pull request.
- **Code shape:** `python tools/check_code_shape.py` checks UTF-8 code, complexity at most 9 per function with
  Ruff 0.17.6 C901 and at most 370 lines per code file, over `src tests tools notch`.
- **Comments say only why.** No reference to a plan, a decision or a step.
- **Nothing in the repository depends on a file that git ignores:** a fresh clone runs every check.
- **A pull request whose diff of a state file against `main` writes or rewrites a closing, or removes or rewrites a
  line, or that adds, changes or removes this project's `notch.toml`,** waits before its merge for a maintainer to check
  what it names; its description names what it removes or rewrites there, and why.

How each is held:

| What | Held by | Kind |
|---|---|---|
| the form of each commit and of the title, no item's id, a signature present | `tools/check_pull_request.py`, in the check `commits`, a workflow of its own | checked, unless the pull request changes `.github/`, the tool or the roadmap; one that removes the workflow, and adds no other job of that name, leaves a required check missing, and GitHub holds it |
| what a pull request adds after the commit a closing of its own names | `./notch closings`, in the check `commits` | checked for a commit, best effort for a merge, unless the pull request changes `.github/`, `.gitattributes`, `notch`, `src/` or `tools/` |
| a valid signature, a merge commit, the checks `tests` and `commits` | the maintainers' ruleset | checked, by GitHub |
| code shape, the tests, the examples, this roadmap and its pages; the roadmap, its pages and the front door do not name the private folder; each translation names the git blob of the English it follows, and keeps its code, links and shape | CI | checked, unless the pull request changes what CI runs |
| English, no real name, comments that say why, a test with a change to the code, nothing that depends on a file git ignores, what the change is worth | a maintainer's reading | best effort |
| that each translation says what its English says | a review in its language by an AI agent that did not write it, named in the pull request with the commit it saw; a maintainer's reading, that it took place over the text at the head | best effort |
| that what CI runs was not weakened, that a pull request from outside leaves `roadmap/`, `cards/`, `state/`, `.github/CODEOWNERS` and `notch.toml` alone, that one which must wait for a maintainer did, with its description naming what it removes or rewrites, and whether the agent or the author ticked or closed it | a maintainer's reading | best effort |

A merge's subject is held to the forms git and GitHub write, save a pull from a path with a space, or with no branch
from a path or a host with no `/`, which are refused. A subject forged in one of those forms, with names or words of its
choice, passes; no merge's subject is checked for an item's id. A merge's body is not checked: a trailer or an item's id
there passes.

### A change made inside the project

- **One commit for each step of a card,** made when the step is ticked: that step's work and what the tick writes
  (`state/<ID>.toml` and `pages/`), nothing else. A step that writes its tests first may leave them failing:
  `git bisect start --first-parent` on `main` passes over them.
- **A `stop_if` that fires stops the work until the author decides.**
- **A fix that is not a step,** one a review asks for or one after a closing, is a commit of its own, made before the
  item closes, with a test when it changes what the code does.
- **A failing test counts only for the reason you predicted.** Before the first run, write down which tests fail and
  why; then read each failure's message against that list.
- **A plan comes before a branch,** with a section "Contracts, boundaries and proof"; the author approves it, and, when
  it changes `AGENTS.md`, `.github/`, `tools/`, `roadmap/`, `notch.toml` or the ruleset, a maintainer too, who may be
  the author.
- **An agent pushes its branch and opens the pull request as a draft when the suite passes;** only the author marks it
  ready, once the independent review is done or waived by name and, if the item closes there, after the closing (best
  effort: the agent works under the author's account). Before a push that goes only to a draft, the agent turns a ready
  pull request back into one. The agent never merges, and never pushes to `main`.
- **An independent review** is by an agent or a person who did not write the work and is not the author it is done
  for: it contrasts the plan with the diff and tries its failure cases. A conflict resolved outside `pages/` once it is
  done or waived is reviewed too, that resolution alone (`git show --remerge-diff <merge>`), before the item closes or
  the pull request merges; until that review, a push goes only to a draft. Only the author waives this review, or that
  of a resolution, by name, and the pull request says so.
- **`.local/` is private and git-ignored.** Nothing in the repository, the roadmap or a card depends on its content, so
  any file in it can be deleted without breaking `check` or CI. Each file there has a known end, and what must last is
  promoted to the repository before it.
- **A change to `.github/CODEOWNERS`** merges only on the word of each maintainer it names on `main`.
- **A pull request that changes only `state/` and `pages/`** needs no plan and no independent review, only the checks.
- **To take work from outside into an item's pull request:** `git fetch origin pull/N/head:pr-N`; then, once a
  maintainer has read `pr-N`, whose code `./notch step` runs, for each step, `git cherry-pick -n` the commits that do
  it, `./notch step ID N`, `git add state/ pages/`, and `git commit --author "<who wrote it>"` with the step's one-line
  subject. The commit is then signed under the account of the maintainer who takes the work in, or for whom an agent
  does, and its git author is who wrote it; others who wrote the step are named in the pull request's description.

### A pull request from outside

- **A pull request from anyone but a maintainer, or an agent working for one, comes from outside,** whatever access they
  have. **It needs no plan, no item, and no failure written down before a run.** Its description says what it changes,
  the defect or capability it serves, and the case that shows it. It may follow the route of a change made inside, with
  a plan in its description and one commit for each step of that plan, with no tick; one done another way is as welcome,
  if it keeps **Every change** and its checks pass. A need the format does not meet comes first as an issue.
- **A change to a page that has translations brings them,** each reviewed in its language by an AI agent that did not
  write it, as **Every change** says, and its description names who reviewed each, and at which commit. Without them,
  its checks on the translations stay red, and a maintainer asks once for all that its checks refuse. If whoever opened
  it says they cannot bring the translations, or gives no answer in 14 days, and the rest of its checks pass, a
  maintainer's agent adds them to its branch, when the maintainer can push to it, and a comment names who reviewed each,
  and at which commit, so that it can merge as it is. That commit follows this pull request's route, not that of a
  change made inside: its review in each language is its review. Otherwise a maintainer takes it into a branch of the
  project, as below, or closes it with the reason.
- **It changes nothing in `roadmap/`, `cards/`, `state/`, `.github/CODEOWNERS` or this project's `notch.toml`.** The
  roadmap is the maintainers', and only the tool writes the state, on a maintainer's word. Work that serves an item is
  taken into the item's own pull request, as [a change made inside the project](#a-change-made-inside-the-project) says.
- **Outside CI and the machine of whoever opened it, code of it that no maintainer has read runs only in a container,**
  and a review checks its commits with `main`'s copy of `tools/check_pull_request.py`.
- **Its independent review** is by an agent or a person that did not write what it reviews and is not the maintainer who
  evaluates it, at that maintainer's request: it contrasts the description with the diff and tries its failure cases,
  and its outcome is a comment on the pull request. Or the maintainer waives it by name. Before it merges, a maintainer
  checks that nothing came after what the reviews saw but merges of `main` that add nothing of their own.
- **A maintainer reads it before it merges,** first the files that hold the checks, the rules and what the tests compare
  (`.github/`, `tools/`, `tests/`, `examples/`, `pyproject.toml`, `.gitattributes`, `.gitignore`, `notch`, `notch.toml`,
  `AGENTS.md`, `docs/<lang>/glossary.toml`), since CI runs the pull request's own copy of them; its description says why
  it changes any of them. A green check says the form and the tests hold, not that the change belongs. A maintainer
  merges it, asks for changes, takes it into a branch of the project with each commit's git author kept, or closes it
  with the reason; best effort, with no fixed time. Whoever opened it marks it ready; after 14 days with no answer to a
  maintainer's request, a maintainer may.
