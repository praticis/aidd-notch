# What a value may hold

[← Contents](../README.md#contents)

- Every text is one line: no line break, and no control or invisible character (the Unicode 15.0 categories Cc, Cf, Zl
  and Zp, as a fixed table: the same on every Python).
- A `title` holds at most 60 characters, and any other text at most 160, counted in code points of the value as
  written, Markdown included.
- A list holds at most 6 entries in `done_when` and in `sketch`, 12 steps, and 5 in `do_not` and in `stop_if`.
  `done_when`, `sketch`, `step` and a step's `proof` are never empty.
- `done_when` is always a list, even of one condition: a text there is a finding of shape. Write `done_when = ["…"]`;
  a closed item so converted records it with `close ID --again`. The `about` of the map and of a family is optional, and
  a page without one draws no line for it.
- A text out of these limits is a finding of shape: `check` exits 1 without looking at the pages, and `render`,
  `status`, `step` and `close` exit 2 until it is fixed.
- On the page, a value is inline text that shows what it says: no HTML or comment, no struck text, no image, no link
  title or link with no text, no footnote, no link definition, and no control or invisible character, even one written
  as a reference such as `&#8203;`. A `proof_has` term is drawn as code that holds exactly the term.
- A `note` is part of its item: editing it makes an open item's card stale, and a closed item's closing, as any other
  edit does.
- The mark of an item is what the item says, not where it stands: its `slice` is no part of it, and moving an item to
  another slice makes no card stale.
- In a state file, who (`by`) is one lowercase word, such as `agent` or `author`; a date is written `YYYY-MM-DD` in
  ASCII digits; a step is its number as the card counts it (`1`, never `01`); a mark is 8 hex digits.
- The Python that runs the tool reads the TOML, so write TOML 1.0, which every Python reads. Python 3.15 also takes TOML
  1.1, such as `\x41` in a text or an inline table over several lines, and an older one refuses a file that uses it as
  not valid TOML.
- What is promised: the pages are checked against cmark-gfm 2025.10.22 with GitHub's extensions and footnotes. How wide
  a line looks on a screen is best effort. GitHub's math, which cmark-gfm does not know, is not checked.
