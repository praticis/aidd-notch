# A project's `notch.toml`

[← Contents](../README.md#contents)

Optional, at the project's root; without it, everything is as in [The pieces](pieces.md). While it has a finding, no folder is read: `check`
counts no item and says only what is wrong in it, and a command that reads the data refuses. Its keys are closed: a
project names no key, code, slot or page of its own.

- `[paths]`: `roadmap`, `cards`, `state` and `pages`, each a folder relative to the root, in ASCII, no part of it hidden
  by a dot, none the same as another or inside another. The map is `<roadmap>/map.toml`.
- `language`: a language tag such as `es` or `pt-BR`; `en` by default, and any tag whose first part is `en`, in any
  case, is English.
- `[labels]`: the words of the pages, by key: the catalogue is `src/aidd_notch/labels.py`, with the English and the
  slots of each (`{done} of {total} steps`). In English a project changes the labels it wants; in another language it
  gives every label. A label missing then is a finding that stops nothing, and the page draws the English until it
  comes: a release that adds a label names it. A slot is filled with a count, a date or ids, never with a text a person
  wrote. A label does not agree with its count: `{n} items` says `1 items`, and a label in another language is best
  worded so as not to need it (`ítems: {n}`).
- `slices`: the list of the parts a project cuts its roadmap into, each a name of letters, digits, `.`, `_` and `-`. An
  item says its own with `slice = "…"`, which its family's page shows; a slice not in the list is a finding.
- `[[repo]]`: each repository a card may name, with its `name` and its `path` from the root: `.`, which only one
  repository may have, for the root's own; `../lib` or `vendor/lib` for one beside the root or inside it; `..` for one
  around it. A path has one form: it neither starts with `./` nor ends with `/`. Each repository is a clone of its own:
  a folder of the root's repository is not declared, and its files are the root's. With any repository declared, a card
  naming another one is a finding.

A proof in the root's repository is a path, with no prefix; one in another repository is `repo:path`, the path from the
folder `notch.toml` gives it: `lib:src/api.py`. With any `[[repo]]` declared, the card names in `repos` the repository
of each proof, the root's too, which is then declared at `.`. In an open card, a proof in the folder of a repository
inside another takes the inner one's prefix: with `lib` at `vendor/lib`, `vendor/lib/a.py` is written `lib:a.py`. A file
to read is always inside the project's root.

A label is the generator's text, not a value: it is checked when it is read, against a form, and never drawn by
`check`.

- **The form:** letters of any script and their marks, digits and single spaces, never at the ends; of the ASCII
  punctuation only `,.;:'()?!-`, and any punctuation that is not ASCII; it starts with a letter, `(` or such
  punctuation; no `www`, in any case; none of the letters and marks that a page does not show (Unicode 15.0's
  `Default_Ignorable_Code_Point`, such as the variation selectors and the Hangul filler); at most 160 characters; read
  with its slots as digits, it does not open as a list would (`{n}. {done}`). The rule on a list is wider than the harm
  on purpose: it refuses `{n}.º` too.
- **What is promised:** a sweep in the tests puts each candidate of the form, in each place the generator puts a label,
  and finds no page changed, against the pinned cmark-gfm; the other letters, and the punctuation that is not ASCII
  beyond `¡ ¿ « » — … “ ”`, are best effort; GitHub's emoji shortcodes (`:ok:`) and math, which cmark-gfm does not
  draw, are not checked, in a label or in a value.
- **The language:** `status`, the findings and the refusals speak English, whatever the language: only the labels
  change, and `check --json` is what a machine reads.
