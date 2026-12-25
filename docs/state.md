# The state

[← Contents](../README.md#contents)

- `state/<ID>.toml` holds a line for each ticked step (`on`, `by`, the `mark` of what the step says) and, once the item
  is closed, the closing (`on`, `by`, the `item_mark`, the `commits`, and `no_card = true` for one with no card). Only
  `step` and `close` write it: a tick adds one line, and the first also the `[done]` line above it.
- Every write holds a lock: `step`, `close`, `render` and `watch` create `.aidd-notch.lock` at the project's root and
  hold it from the write's first read to its last page. Another write waits for it 5 s at most, then exits 2 naming the
  file; `watch` names it, goes on, and tries again once the lock is free. `check`, `status` and `marks` never take it. A
  command killed mid-write leaves the file behind: when no write is running, delete it. Put `.aidd-notch.lock` in the
  project's `.gitignore`: a lock committed by mistake holds every clone. `step` and `close` ask git while they hold it,
  so a slow git makes the others wait.
- A write is judged before it is made. `step` and `close` build the new state in memory, and write nothing, exiting 2
  with one finding a line, when the item would be left with a finding: a tick without its proof, out of order, or on a
  stale card. A first `close` is also refused when the open item has a finding already.
- A step edited after its tick is ticked again with `step ID N --again`, one step at a time, since each answers only
  for its own step; or, once the item is closed, with `close ID --again`, which ticks again each edited step and reads
  its proof in the commits. A step put before a ticked one, or a ticked step taken out, moves the ticks after it out of
  place: the card is put back, and `--again` is refused while a tick fits another step.
- A tick past one missing step is mended by ticking that step. Past two, ticking either is refused: delete the tick's
  line, then tick the steps in order.
- Marks alone cannot tell some changes from an edit: a step moved and edited at once, and a ticked step taken out with
  no tick after it, whose place the next step takes. Read the step again before `--again`.
- `close ID --again` settles a correction: it keeps when and by whom the item was done, and its commits unless new
  ones are given; git records who settled it. Work done after closing is a new item; a fix to what a closing
  attested takes the closing out first, then closes again.
- No command removes a record: delete a tick's line, or the closing's lines from `[closed]` down with the blank line
  above them, or the file when no record is left, or bring the file back from git; `check` holds the rest to the
  tool's form.
- A date is a day of the calendar, and `step` and `close` refuse one after today by the machine's clock; `check` does
  not read the clock.
- An item that has no card closes with `close ID --no-card`, once each item it depends on is closed, and names one
  commit or, when `notch.toml` declares repositories, at most one of each of those: its file is the closing alone. A
  card written for it once it is closed is a finding, until the card or the file is taken out. To reopen the item,
  delete the file.
- `step` refuses a proof that git ignores, since no commit would hold it. A file generated and committed is a proof like
  any other, and a file that git already holds is not ignored. With no answer of git, the step is ticked: the closing
  looks for the file.
- `close` asks git, last, for each commit given, one for each repository of the card: it asks the git of the folder that
  `notch.toml` gives the repository, or, with none declared, the git that holds the project's root, and passes only a
  commit, by its hash, never a branch or a tag whose name is that hash. A card of more than one repository needs them
  declared. When git is missing or takes over 10 s, the folder is outside git, or, for another repository, is not the
  top of its clone, or the clone is shallow and the commit may be older, the closing is refused, never passed. `check`
  never runs git.
- Then `close` looks for each proof, and each term, in the commit of its repository, and refuses the closing when one is
  not there, naming the commit, the file and the step. A commit may hold less than the disk:
  - a file that git ignores is in no commit, and one that a filter keeps elsewhere, as git LFS does, is there as a
    pointer: commit the file itself, or give the step another proof;
  - a file in a submodule, or in a clone inside the root, is in that repository's commits: declare it as a `[[repo]]`;
  - a link is followed inside the folder of the proof's repository alone: one that gives an absolute path, or goes above
    that folder, even to come back, leads to no proof: write a relative one that stays inside;
  - a path is matched letter by letter, capitals too, though a disk may take others: write it as git lists it;
  - in a partial clone, git fetches the file; when it cannot, the closing is refused as not read.
- `close ID --again` reads each proof of the card in the commits the closing will have, so each repository with a proof,
  or whose commit is given again, is needed on the disk. When the closing had a single commit, of the root's repository,
  and keeps it, only the proofs of the steps ticked again are read. When the commits kept lack a proof, `--commit` gives
  the ones that hold it, one for each repository. When the card changes too, commit the card first, and give that
  commit: `closings` finds a change of the card that comes after the commit named. In the pull request that wrote the
  closing, do not give another commit: take the closing out and close again, since `closings` finds a closing written
  over another.
- A proof that an older card gives as `../lib/a.py` is out of form, in a closed card too: declare `lib` and the root's
  repository, name both in the card's `repos`, and write `lib:a.py`; a closed item then needs `close ID --again` with a
  `--commit` of each.
- `commits` names the commit whose tree holds the work the closing attests. When an item closes in its own pull
  request, that is the branch's last commit before the closing, which a merge commit keeps in the history; when it
  closes after the merge, that is the merge. A pull request squashed or rebased makes new commits, so its item closes
  after the merge.
- What comes after the commit a closing names is in no closing. `closings A..B` finds it: `B` is the head of the work,
  and `A` the branch it is to enter, as `origin/main..HEAD` after a `git fetch`, or `HEAD^1..HEAD^2` in a CI that checks
  out the merge of a pull request. It judges each closing that a commit of the range writes, and one of `A` that the
  range took out and a merge brought back, and finds:
  - a commit after the one named that changes more than states and pages (`work-after-closing`);
  - a merge after it that is not, outside the pages, the one git makes alone (`merge-after-closing`): a merge of `A`
    with no conflict is no finding;
  - a commit named that neither `A` nor `B` holds, as a rebase leaves it (`closing-commit-lost`);
  - a closing that took the place of another that the same range wrote (`closing-written-over`).
- The way out of each is to take the closing out, in a commit of its own, and close again. It is the same when a fix was
  given up after the item was opened again, or when `A` moved the folder of the states or of the pages after the
  closing. A closed item that takes another id closes again with `close ID --again`, which takes as `--commit` the
  commit that gives the item its new id; that commit must hold the item's proofs. The same holds for each closed item
  when the project's folder moves inside its repository: give the commit that moves it.
- `closings` does not find a fix that never took its item's closing out, one that a `close ID --again` records, or a
  closing that the range took out and did not write again: only someone who reads the change does.
- A closing of older work names a commit that `A` already has: a closing written after the merge of the work, or that of
  an item a project had closed before it adopted the tool. Such a closing comes in a pull request of its own, with
  nothing but states and pages, once the roadmap and the cards it needs are in `A`.
- `closings` names, but does not judge, a closing whose commits are all another repository's. It looks at the whole
  repository, not the project's folder alone, so a pull request should close the items of one project only, together,
  after all the work in the pull request; when one depends on another, commit the work of both, close the one it depends
  on, then tick the steps of the other and close it. `closings` needs the whole history and, for a merge, git 2.41 or
  newer, and it judges nothing when git does not answer. Run `check` beside it: `closings` does not look into the files
  of the pages' folder, and `check` finds one that is not a page.
- `by` is what whoever runs `step` or `close` declares, and nothing verifies it: a signature on the commit names a key,
  not who ran the command.
- `check` does not open a closed item's proof again: a closing with a proof missing is refused, and the files may move
  on after it. Only `close ID --again` reads it, in the commits.
- What is promised: the lock is checked on a local disk, and best effort on a network one; a date after today is best
  effort; the calendar, git's answer and the proofs in the commits are checked; a finding of `closings` about a commit
  is checked, and one about a merge that another version of git, other options or a merge program made, or that changes
  a submodule both sides changed, is best effort; that a commit holds the rest of the tree that was judged is not.
