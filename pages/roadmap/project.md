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
- [ ] P8 The calibration's verifier holds what the measure depends on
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
  - **State:** in progress, 3 of 3 steps ([card](../cards/P8.md))
- [ ] P9 The calibration can be measured again
  - **Sketch:**
    - missing how the measure checks the baseline's `examples/shelf`, which today's `check` refuses
    - missing what the check duration compares across a format change, or whether it goes
    - missing where the measure runs with the history that a shallow clone lacks
  - **First step:** list what the measure runs on the baseline commit and what today's tool refuses there
  - **Verified by:** anyone
  - **Depends on:** P8
  - **State:** a sketch: it has no end yet
