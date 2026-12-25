# What `check` finds

[← Contents](../README.md#contents)

- **The shape of the data:** a key the format does not know, one that is missing, a value of another kind, and a text or
  a list out of its limits ([What a value may hold](values.md)).
- **The rules:** one way for an item to end; dependencies that exist and close no cycle; an open item's card up to date
  with its item and with what it tells to read; steps in order; each ticked step of an open item with its proof, the
  file there and holding what the step asks for; each proof in a repository the card names. A proof shows only that its
  files are there and hold its terms: what was there before the step proves nothing.
- **The state:** a tick that no longer fits its step (edited, or moved by a step put before it or taken out); a closed
  item edited since it closed; a closing with other than one commit of each repository of its card; a state file with no
  item, or with no card unless it closed with none; a record of a step the card does not have, a date that is no day of
  the calendar (`2026-02-30`), and a file not in the one form the tool writes.
- **The pages:** a page that is not what the data generates now, and a page that would not show what the data says. Each
  page is drawn by GitHub's renderer and must be the generator's text with each value in its place, and nothing else.
  A page's finding names where the page first differs, not who broke it: when one value changes, it is the value named,
  or the neighbour the JSON gives as `other`; a delimiter left dormant in another value may make it a third.
- **A file that cannot be read** as text, or that is not a regular file (a folder, a FIFO, a link to nothing), is a
  finding in its place, and so is a folder that cannot be listed.
- **Nothing outside the project's root:** a file or a folder that resolves outside the root, or into `.git`, through a
  link, is a finding in its place, its reason "it resolves outside the project's root" or "it resolves into git's own
  folder", and nothing of it is read or shown. In the pages' folder, it is an entry that cannot be told a file or not;
  but in the path of a page or of a folder of the pages, or where a write puts its partial copy, it is a link in a
  write's way, with neither reason, and each page through it is stale, as none is read. A path a card gives, to a proof
  or to a file to read, is out of form when it is absolute, goes up with `..`, or goes into `.git`. That much is
  checked; a folder swapped for a link while it is read, a name only the disk knows, and Windows are best effort; a hard
  link, a bind mount and a file of the project that git ignores look like any file, and are out of reach.
- **But a proof in another repository,** which is read in the folder that `notch.toml` gives that repository, and in no
  other: a proof that resolves outside that folder, through a link, is a finding, its reason "it resolves outside its
  repository". `check` says whether a file there holds a term, and shows nothing of it. With no clone in that folder,
  the finding is `proof-unreached`, since nobody read the proof, and `check` exits 1; a step not ticked and a closed
  item need no clone there. So have CI check out the repositories side by side, as `notch.toml` places them:

  ```yaml
  - uses: actions/checkout@v4
    with: {path: app}
  - uses: actions/checkout@v4
    with: {repository: owner/lib, path: lib}
  - run: aidd-notch --root app check
  ```

  The checkout takes the other repository's default branch: a proof in a pull request there is found once that one is
  merged.
- **What stands in a write's way:** [under the pages' folder](pages-folder.md).
- **As data:** `check --json` prints `{"format": 1, "title", "items", "families", "cards", "pages", "findings"}`, each
  finding a stable `code`, its `file`, its `place` and its `params`, in the order of the text, in ASCII. Each value of a
  `place` is a text: the one the finding's sentence writes, but for `read`, the number of the `[[read]]` from 1, and
  for `closed`, which is empty; best effort when the value in the data is no text (an `id` given as a list). A code is
  never reused; each has a kind (`shape`, `rule`, `page`, `commit`, `range`), given in `src/aidd_notch/findings.py`.
  From the first release on, the codes and the keys of `[labels]` keep their names. A new code or parameter is an
  addition; `format` changes only when a field changes its meaning or goes. `closings --json` prints
  `{"format": 1, "judged", "elsewhere", "findings"}`: the state file of each closing judged, that of each closing whose
  commits are all another repository's, and the findings, in the same form, of the kind `range`.
