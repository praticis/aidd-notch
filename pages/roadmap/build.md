# Build: the tool, step by step

> Each item ends in something that runs. The order is the one decided on 2026-11-30.
>
> Page generated from `roadmap/build.toml`, the cards and the state. Do not edit it: change the TOML and run `render`.

- [x] N1 The prototype ported to a package, with tests
  - **Done when:**
    1. `check` on the example finds nothing, and `render` twice changes no page
    2. each of the seven mistakes of the simulation is a test in which `check` finds it
    3. the tests pass against the installed package, in a container
  - **Verified by:** anyone
  - **Depends on:** nothing
  - **Output:** `src/aidd_notch/`, `examples/shelf/` and `tests/test_example.py`
  - **State:** done on 2026-11-30 ([card](../cards/N1.md))
- [x] N2 Short values: one line, a ceiling, no prose
  - **Done when:**
    1. a text of more than one line, or one that holds or draws a control or an invisible character, is a finding
    2. a title over 60 characters is a finding, and so is any other text over 160
    3. a list over its ceiling is a finding: 6 in `done_when` and in `sketch`, 12 steps, 5 in `do_not` and in `stop_if`
    4. an item takes one optional `note`, `sketch` is a list of short lines, and no `done_when`, `sketch`, `step` or `proof` is empty
    5. a value the page hides is a test in which `check` finds it: a link definition, a comment, an image, a footnote, a link with no text, a backtick in a proof term
    6. the example and its pages hold to the limits
  - **Verified by:** anyone
  - **Depends on:** N1
  - **Not to do:** add a field that takes prose, or a limit that a project may raise
  - **State:** done on 2026-12-01 ([card](../cards/N2.md))
- [x] N3 The state of the steps in a file of its own
  - **Done when:**
    1. `step` and `close` write `state/<ID>.toml`, and nothing rewrites a card
    2. the state holds no free text: a date, who, the step's mark; at closing, the item's mark and the commits
    3. a step edited after its tick is a finding, and `step ID N --again` writes its record anew
    4. an item edited after it closed is a finding, and `close ID --again` settles it
    5. a state file with no item is a finding, and `step` on a closed item is refused
    6. `fmt` and the rule on a card's form are gone, and what the tool writes reads back the same
  - **Verified by:** anyone
  - **Depends on:** N2, P2
  - **Output:** `state/<ID>.toml` in the example, and the tests of the state
  - **Not to do:** keep a history in the state file: git is the history
  - **State:** done on 2026-12-02 ([card](../cards/N3.md))
- [x] N4 Guarded writes: a lock, and no write that leaves a finding
  - **Done when:**
    1. of two writes at once, neither is lost: the second waits for the lock or is refused
    2. a write is refused when it would leave the item with any finding: no proof, a stale card, a step out of order
    3. a date in the future is refused
    4. `close` asks git whether each commit exists; a repository it cannot reach is a finding, never a pass
    5. a change to a file no longer fails a closed card's proof: it is taken as it held when the card closed
  - **Verified by:** anyone
  - **Depends on:** N3
  - **State:** done on 2026-12-02 ([card](../cards/N4.md))
- [x] N5 A finding as data, and the project's `notch.toml`
  - **Done when:**
    1. a finding is a stable code, the file, the place and its parameters; its sentence is made at the edge
    2. `notch.toml` gives the paths, the language, the labels and the repositories
    3. a second example, in another language, passes `check` with its own labels
    4. `check --json` prints the findings as data
    5. the `about` of the map and of a family is optional, and a page without one draws no line for it
    6. `done_when` is always a list, even of one condition: a text there is a finding of shape, and the example's two texts become lists
  - **Verified by:** anyone
  - **Depends on:** N4, P3
  - **Not to do:** let a project choose the form of a page: there is one format, and only its labels change
  - **State:** done on 2026-12-06 ([card](../cards/N5.md))
- [x] N6 The renderer frees the memory it is given
  - **Done when:**
    1. drawing a page 2,000 times in one process keeps its memory within a bound the test names
    2. the document's tree and the HTML text are both freed, through `ctypes`
    3. only `render.py` imports `cmarkgfm`
  - **Verified by:** anyone
  - **Depends on:** N1
  - **Not to do:** change the renderer or its version: the pinned one is what the pages are compared with
  - **State:** done on 2026-12-06 ([card](../cards/N6.md))
- [x] N7 What the first client cannot do without
  - **Done when:**
    1. a proof and a commit may be in a second repository, declared in `notch.toml`
    2. an item closes with no card: a state file with only `closed`, and its commits
    3. an id may be `C-1` or `E4-2`
    4. an item takes a `slice` from a closed list in `notch.toml`
  - **Verified by:** anyone
  - **Depends on:** N5
  - **Not to do:** add a field that a project names: a new field enters the core, in a release
  - **State:** done on 2026-12-23 ([card](../cards/N7.md))
- [ ] N8 A release pinned by hash, and the contract written
  - **Done when:**
    1. a throwaway repository installs the wheel with `--require-hashes` and runs `check` in its CI
    2. the wheel builds the same twice, and the release carries its `SHA256SUMS`
    3. the lock a client copies holds the hashes of every dependency, for x86_64 and for aarch64
    4. the tag is signed
    5. `docs/` states the contract from what ran: the formats, the mark's algorithm, the finding codes, the commands
    6. the package index draws the README's logo and links by absolute URL, and the README and `SECURITY.md` name the release that is supported
  - **Verified by:** the author (the tag and the release are the maintainers')
  - **Depends on:** N6, N7, N16
  - **State:** waits for N16 (no card)
- [ ] N9 One item executed from its card and `AGENTS.md`
  - **Done when:**
    1. `check` of the released tool, pinned by hash, passes on this roadmap in CI
    2. one item is executed from its card and `AGENTS.md`, by an agent with no other context
    3. what that agent lacked is written down, and the format or the card changes for it
  - **Verified by:** the author (the author judges whether the card was enough)
  - **Depends on:** N8
  - **State:** waits for N8 (no card)
- [ ] N11 Status in the project's language
  - **Sketch:**
    - missing the status labels and slots, and how STANDING and status agree
  - **First step:** list the status lines and the labels and slots they need
  - **Verified by:** anyone
  - **Depends on:** N5
  - **State:** a sketch: it has no end yet
- [x] N12 The lock read safely, and never left behind by mistake
  - **Done when:**
    1. a lock that is a link, a FIFO, a folder or a device is never read through, and reading it never hangs: the refusal gives a reason
    2. a refusal shows the line a lock holds only when it has the form the tool writes; otherwise it gives a reason
    3. a take whose line cannot be written refuses, one stopped while it writes its line stops, and neither leaves a lock behind
    4. a write whose release is refused tries again for 1 s, and no two takes write the same line
  - **Verified by:** anyone
  - **Depends on:** N4
  - **State:** done on 2026-12-21 ([card](../cards/N12.md))
- [x] N13 Nothing read outside the project's root
  - **Done when:**
    1. a proof or a file to read is a path in the project: one that is absolute, goes up with `..` or into `.git`, is out of form
    2. no file or folder that resolves outside the project's root or into `.git` is read or listed: a finding says so, and shows nothing of it
    3. a link that stays in the project's root, as a `notch.toml` in a submodule, reads as today
    4. a loop of links, a FIFO or a device reached by a link never hangs a read nor raises
  - **Verified by:** anyone
  - **Depends on:** N5
  - **State:** done on 2026-12-22 ([card](../cards/N13.md))
- [x] N14 `watch` writes once the lock that refused it is free
  - **Done when:**
    1. a write of `watch` refused because another write holds the lock is made once the lock is free, with no change of the data
    2. while the lock is held, `watch` says so once for each change of the data, and that it tries again once the lock is free
    3. a write refused for another cause, as a lock that cannot be made, is said once and waits for a change of the data, as before
    4. `docs/` says what `watch` does with a write that the lock refused, in each language
  - **Verified by:** anyone
  - **Depends on:** N12
  - **Not to do:** break a lock that is held, change the 5 s wait, or try again a write that something else refused
  - **State:** done on 2026-12-22 ([card](../cards/N14.md))
- [ ] N15 A letter is the same on every Python
  - **Sketch:**
    - missing which version of Unicode the tool fixes, and how a table of its letters, marks, digits and punctuation is kept
    - missing what becomes of a label, a repository's name or a path that a newer Python takes today
  - **First step:** list what a label, a repository's name and a path take on each Python that CI runs, and where they differ
  - **Verified by:** anyone
  - **Depends on:** P15
  - **State:** a sketch: it has no end yet
- [ ] N16 A command finds work that came after a closing
  - **Done when:**
    1. `closings A..B` finds, after the commit that a closing of the range names, each commit that changes more than states and pages
    2. it finds there each merge that git does not make alone outside the pages, and lets by a merge of `main` that git does
    3. it finds a closing whose commit neither end of the range holds, and one that took the place of another the range wrote
    4. it judges each closing a range writes, one of older work too, which comes in a pull request of its own; it says one of another repository alone
    5. it refuses, and judges nothing, when git does not answer; it writes nothing in the project or its git, and runs no program their settings name
    6. the check `commits` runs it on each pull request; `AGENTS.md` and, in each language, `docs/` say what it finds and what it leaves to a reader
  - **Verified by:** anyone
  - **Depends on:** N7
  - **State:** in progress, 11 of 11 steps ([card](../cards/N16.md))
- [ ] N10 A finding for an open item whose steps are all ticked
  - **Sketch:**
    - missing what it adds to `status`, which already says that every step is done and that the author has yet to close it
    - missing where it is judged: among a card's rules, it refuses the last tick itself
    - missing how `check` passes in a pull request between its last tick and its closing, where the review happens
  - **First step:** count, in this project's history, the items left open with every step ticked, and what each one cost
  - **Verified by:** anyone
  - **Depends on:** N5
  - **Note:** to be done after every other item, once it is weighed again whether it is worth doing
  - **State:** a sketch: it has no end yet
