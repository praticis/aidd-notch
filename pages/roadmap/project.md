# Project: the repository

> What makes the project exist in public: the repository and its own roadmap.
>
> Page generated from `roadmap/project.toml`, the cards and the state. Do not edit it: change the TOML and run `render`.

- [x] P2 This project's roadmap in its repository
  - **Done when:**
    1. `roadmap/`, `cards/` and `pages/` are at the repository's root, every proof is written from it, and `aidd-notch check` there finds nothing
    2. CI runs that `check`, and a test fails when the roadmap, a card or a page names the private folder, or a proof leaves the root
    3. P1 is a row of what left the roadmap, N3 waits for this item, and N4 asks that today's files stop failing a closed card's proof
    4. N9 asks for the released tool in CI, and an item executed from its card and `AGENTS.md`
    5. `./notch` runs this checkout's tool; `step ID N` needs no `--by`, and `close ID` takes the merge that completed the card
    6. `AGENTS.md` and the README send to the pages for where the work stands, and `AGENTS.md` holds the rules on commits and red tests
  - **Verified by:** the author (what of this roadmap goes public is the author's call)
  - **Depends on:** N2
  - **Output:** `roadmap/`, `cards/`, `pages/`, `notch` and two tests
  - **Not to do:** change the tool's code or the format: what this roadmap lacks becomes an item
  - **State:** done on 2026-12-01 ([card](../cards/P2.md))
- [x] P3 The closing in the item's own pull request
  - **Done when:**
    1. on the item's branch, `./notch close ID` cites `HEAD` once it holds `origin/main`'s tip, and refuses a card complete, or an item closed, there, but for a fix
    2. on `main`, `./notch close ID` takes the merge that completed the card as `HEAD` has it; anywhere, it refuses an item closed at `HEAD`, or reopened on `main`
    3. `AGENTS.md` says who closes and when, what may follow a closing, that a fix after it takes it out, and when a pull request is ready
    4. the README says, for any project, what `commits` names and that nothing verifies `by`
    5. `main` takes no direct push: a ruleset asks for a pull request, the check `tests` on a branch up to date with `main`, signed commits and merge commits only
    6. this item closes in its own pull request
  - **Verified by:** the author (the ruleset is in the repository's settings, which are the author's)
  - **Depends on:** P2, N4
  - **Output:** `notch`, its tests, `AGENTS.md` and the README
  - **Not to do:** change `src/`, the format or the CI: the flow changes in the launcher, its tests and the docs
  - **State:** done on 2026-12-04 ([card](../cards/P3.md))
- [x] P5 CI checks the shape of the code
  - **Done when:**
    1. CI rejects a function with complexity 10, with Ruff 0.17.6 C901 and a limit of 9
    2. CI rejects a tracked Python file in src, tests or tools, or the `notch` launcher, above 370 lines
    3. tests plant each violation and confirm that the CI check fails for it
    4. CI accepts functions and files at their limits and the current code
  - **Verified by:** anyone
  - **Depends on:** P3
  - **State:** done on 2026-12-07 ([card](../cards/P5.md))
- [x] P7 The repository's front door
  - **Done when:**
    1. the README opens with the logo in each theme, the CI badge and the shelf example, and keeps every line of its reference
    2. a test holds the README's example and commands to what the tool prints, and each local link, image and anchor to the tree
    3. the contributing guide, the security policy, the issue forms and the pull request template send to `AGENTS.md` by links that each resolve to a heading
    4. `.gitattributes` holds one line, which marks this project's own `pages/` as generated
  - **Verified by:** the author (GitHub's private vulnerability reporting, which the policy names, and the logo in each theme are seen only in the author's settings and browser)
  - **Depends on:** P5
  - **Not to do:** write the contract in `docs/`, which is N8's, or change `pyproject.toml`, the tool's code or the format
  - **State:** done on 2026-12-10 ([card](../cards/P7.md))
- [x] P8 The calibration's verifier holds what the measure depends on
  - **Done when:**
    1. CI runs `python tools/calibrate_renderer.py --verify tests/evidence` last, it exits 0 with `tests/evidence/` unchanged, a test runs it with nothing installed
    2. a test changes `pyproject.toml` outside the `cmarkgfm` pin, or the tool, and the verifier still exits 0
    3. a test changes the pin, removes it, makes it a range or writes it twice, and the verifier exits 1 for each, naming the pin
    4. a test changes each of the four compared files, and each recorded measurement, and the verifier exits 1 for each
    5. `AGENTS.md` says what the verifier checks and what it leaves out, and that a change to what it checks fails it until a new measurement
  - **Verified by:** anyone
  - **Depends on:** N6
  - **Output:** `tools/calibrate_renderer.py`, `tests/test_calibration.py`, a step of `ci.yml` and `AGENTS.md`
  - **Not to do:** measure again, or change the evidence, the bound, the renderer or its pin
  - **State:** done on 2026-12-10 ([card](../cards/P8.md))
- [ ] P9 The calibration can be measured again
  - **Sketch:**
    - missing how the measure checks the baseline's `examples/shelf`, which today's `check` refuses
    - missing what the check duration compares across a format change, or whether it goes
    - missing where the measure runs with the history that a shallow clone lacks
  - **First step:** list what the measure runs on the baseline commit and what today's tool refuses there
  - **Verified by:** anyone
  - **Depends on:** P8
  - **State:** a sketch: it has no end yet
- [x] P10 The README as an index, with its reference in `docs/`
  - **Done when:**
    1. the README keeps today's opening and holds only an index, a quick start and how it works, in at most 100 lines
    2. each section of the reference, the pieces and the example is a page of `docs/` with today's lines, but its title, a link back and four place words made links
    3. the index links each page of `docs/` once, and a test refuses a page it does not link
    4. the example's TOML, the commands and the `status` shown stay held by the tests, in each page that shows them
    5. `AGENTS.md`, the contributing guide and the code's comments point to the page that holds what the README said
  - **Verified by:** anyone
  - **Depends on:** P7
  - **Not to do:** write the contract in `docs/`, which is N8's: these pages hold today's text, moved; or change `pyproject.toml`, `ci.yml`, the tool's code or the format
  - **State:** done on 2026-12-11 ([card](../cards/P10.md))
- [x] P12 The documentation in Portuguese, Spanish and Chinese
  - **Done when:**
    1. each translation names the git blob of the English page it follows, and a test fails when that page changes without it
    2. a test holds each translation to its English's code, block skeleton and centered blocks, and each link to the same page or its translation
    3. the README, `docs/`, the contributing guide and the security policy are offered in Brazilian Portuguese, Spanish and simplified Chinese
    4. a bar of the four languages, the same in each file, opens each README below the logo
    5. each translation says in one sentence that the English holds, names no one who wrote or reviewed it, and follows its glossary
    6. `AGENTS.md` says the documentation's translations are the exception to English, and that a change to a page carries its translations
  - **Verified by:** the author (a review by an agent expert in each language is in the pull request, not in the tree)
  - **Depends on:** P10
  - **Not to do:** translate `AGENTS.md`, the forms, the pull request template or the pages, or make the tool speak another language
  - **State:** done on 2026-12-15 ([card](../cards/P12.md))
- [x] P11 A pull request from outside, held by the checks
  - **Done when:**
    1. CI refuses a pull request whose commit or title lacks the form, names an item or lacks a signature, and says the form
    2. `tools/check_pull_request.py` runs as CI does and on a range, fails closed, and a test plants each refusal and each merge subject it takes
    3. `AGENTS.md` says what holds for every change, what a change made inside the project asks, and what one from outside may change
    4. `CONTRIBUTING.md` links the rules for every change and from outside in `AGENTS.md`, and says the way in and what to run before a push
    5. the pull request template has a part for every pull request and one for a change made inside the project
    6. each translation of the contributing guide says its new text, names the git blob of the new English, and was reviewed in its language
  - **Verified by:** the author (only a maintainer can say the split keeps each rule's sense and reach, and see the ruleset require `commits` and each translation's review)
  - **Depends on:** P7
  - **Not to do:** change `src/` or the format, or ask who opened the pull request
  - **State:** done on 2026-12-18 ([card](../cards/P11.md))
- [ ] P13 A pull request from outside that serves an item merges
  - **Sketch:**
    - missing how an item's steps are ticked, and the item closed, when its work came in a pull request from outside that merged as it is
    - missing who ticks and what the closing names when the commits are someone else's, and what the tool must learn for it
    - missing how someone from outside says which item they take, before the work, and what a maintainer answers
    - missing how a pull request from outside whose translations a maintainer carries in a branch of the project merges as it is, not closed
    - missing who is the author when an item's work came from outside, whom its card's stops tell, and which of the author's acts stay a maintainer's
  - **First step:** list what today's rules and the tool refuse when a pull request from outside that serves an item merges first
  - **Verified by:** anyone
  - **Depends on:** P11, P14
  - **State:** a sketch: it has no end yet
- [x] P14 A change's author and the maintainers, each in its place
  - **Done when:**
    1. `AGENTS.md` says who the author of a change made inside is, that the maintainers govern, and that `author` is the tool's word for the author
    2. `AGENTS.md` has the author told on a stop, asked on a conflict, approve the plan, say the review is done, give `--commit` and mark ready
    3. the maintainers still hold the rules, the roadmap's items, the ruleset, each merge and a pull request from outside, and an open item says so
    4. an act moves only from any maintainer to the author of a change, a maintainer; a word diff of `AGENTS.md` shows no change the pull request's table does not list
    5. each glossary says the author develops a change, not who opened a pull request, and the maintainers govern; each change reviewed in its language
    6. the labels, `notch`, `src/`, `CONTRIBUTING.md` and its translations, the template and the closed items and cards are unchanged
  - **Verified by:** the author (the author reads each sentence against the pull request's table of roles, and each glossary's review is in the pull request)
  - **Depends on:** P11
  - **Not to do:** give an act to anyone who is not a maintainer, change a label, the launcher, `src/` or the format, or translate `AGENTS.md`
  - **State:** done on 2026-12-20 ([card](../cards/P14.md))
- [x] P15 Each merge tested on every Python the README promises
  - **Done when:**
    1. CI runs the tests on each Python from the oldest `pyproject.toml` takes to the newest released, with none skipped
    2. the check `tests` is red when one version fails, is cancelled or does not run, seen on GitHub with a failure on the oldest alone
    3. a test fails when CI's versions disagree with `pyproject.toml`, the launcher, the check `commits` or a README
    4. each README says the versions tested and when a C compiler is needed, and `docs/values.md` says to write TOML 1.0, in each language
  - **Verified by:** the author (the run with the failure planted is in a pull request closed without a merge, and the author reads it there)
  - **Depends on:** P11
  - **Not to do:** change `src/`, the launcher, the pinned renderer or the ruleset, or run CI on another system, on a schedule or on a pre-release
  - **State:** done on 2026-12-22 ([card](../cards/P15.md))
- [x] P6 The routes and the words the rules for a change lack
  - **Done when:**
    1. `AGENTS.md` gives a merge of `main` that conflicts, in any file, a route before a closing and after it, and keeps what is pushed before a new closing in a draft
    2. a test takes the route of a conflict in code on an item's branch and on a fix's, and one that drops a proof's term is refused
    3. `AGENTS.md` reads a state file's diff against `main`, and has a pull request's description name what it removes or rewrites there
    4. `AGENTS.md` says whom an agent asks when signing fails, who waives a review, and that a conflict resolved after it is reviewed before the closing or the merge
    5. `AGENTS.md` says that those who judge the same work write before they read, that a finding holds by its evidence, and that a write is under the lock
    6. `docs/check.md`, in each language, says what a proof does not show, each translation reviewed in its language
  - **Verified by:** the author (only the author can say that each sentence keeps the rules' sense, and the reviews are in the pull request)
  - **Depends on:** P14
  - **Not to do:** change `src/`, the launcher, `tools/`, `.github/`, the format or the ruleset, or how `close` finds the commit it names
  - **State:** done on 2026-12-23 ([card](../cards/P6.md))
- [ ] P4 `./notch close` names the last commit wherever it runs
  - **Sketch:**
    - missing what naming `HEAD` on `main` too would let through, that today's launcher refuses by reading the history
    - missing what becomes of the merge that completed the card, which a closing on `main` names today, as a closed item promises
    - missing what it answers in a partial clone offline, where git cannot read the files of an old commit
  - **First step:** list, by the launcher's tests, each refusal the shorter rule would drop, and what each has caught
  - **Verified by:** anyone
  - **Depends on:** P3
  - **Note:** to be done after every other item, once it is weighed again whether it is worth doing
  - **State:** a sketch: it has no end yet
