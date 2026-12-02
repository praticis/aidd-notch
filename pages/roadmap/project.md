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
- [ ] P3 The closing in the item's own pull request
  - **Done when:**
    1. on the item's branch, `./notch close ID` cites `HEAD`, and refuses when the card was complete where the branch left `origin/main`
    2. on `main`, `./notch close ID` still takes the merge that completed the card, for an item done only after its merge
    3. `AGENTS.md` says who closes and when, what may follow a closing, and that a fix after it reverts it
    4. the README says, for any project, what `commits` names and that nothing verifies `by`
    5. `main` takes no direct push: a ruleset asks for a pull request, the check `tests`, signed commits and merge commits only
    6. this item closes in its own pull request
  - **Verified by:** the author (the ruleset is in the repository's settings, which are the author's)
  - **Depends on:** P2, N4
  - **Output:** `notch`, its tests, `AGENTS.md` and the README
  - **Not to do:** change `src/`, the format or the CI: the flow changes in the launcher, its tests and the docs
  - **State:** in progress, 1 of 4 steps ([card](../cards/P3.md))
