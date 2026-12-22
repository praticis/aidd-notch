# The state

[← Contents](../README.md#contents)

- `state/<ID>.toml` holds a line for each ticked step (`on`, `by`, the `mark` of what the step says) and, once the item
  is closed, the closing (`on`, `by`, the `item_mark`, the `commits`). Only `step` and `close` write it: a tick adds one
  line, and the first also the `[done]` line above it.
- Every write holds a lock: `step`, `close`, `render` and `watch` create `.aidd-notch.lock` at the project's root and
  hold it from the write's first read to its last page. Another write waits for it 5 s at most, then exits 2 naming the
  file; `watch` names it, goes on, and tries again once the lock is free. `check`, `status` and `marks` never take it. A
  command killed mid-write leaves the file behind: when no write is running, delete it. Put `.aidd-notch.lock` in the
  project's `.gitignore`: a lock committed by mistake holds every clone.
- A write is judged before it is made. `step` and `close` build the new state in memory, and write nothing, exiting 2
  with one finding a line, when the item would be left with a finding: a tick without its proof, out of order, or on a
  stale card. A first `close` is also refused when the open item has a finding already.
- A step edited after its tick is ticked again with `step ID N --again`, one step at a time, since each answers only
  for its own step; or, once the item is closed, with `close ID --again`, which ticks again each edited step and opens
  its proof again. A step put before a ticked one, or a ticked step taken out, moves the ticks after it out of place:
  the card is put back, and `--again` is refused while a tick fits another step.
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
- `close` asks git, last, whether each commit given exists, and passes only an object that is a commit. It asks the
  git that holds the project's root, for a `REPO` the card names and a card of one repository. When git is missing or
  takes over 10 s, the root is outside git, the clone is shallow and the commit may be older, or the card names more
  than one repository, the commit's repository cannot be reached, and the closing is refused, never passed. `check`
  never runs git.
- `commits` names the commit whose tree holds the work the closing attests. When an item closes in its own pull
  request, that is the branch's last commit before the closing, which a merge commit keeps in the history; when it
  closes after the merge, that is the merge. A pull request squashed or rebased makes new commits, so its item closes
  after the merge.
- `by` is what whoever runs `step` or `close` declares, and nothing verifies it: a signature on the commit names a key,
  not who ran the command.
- A closed item's proof is not opened again: a closing with a proof missing is refused, and the files may move on
  after it.
- What is promised: the lock is checked on a local disk, and best effort on a network one; a date after today is best
  effort; the calendar and git's answer are checked; that a commit given holds the tree that was judged is not.
