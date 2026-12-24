# The pages' folder

[← Contents](../README.md#contents)

The pages' folder is the tool's. `render` deletes only the files that have the form of a page (`ROADMAP.md`,
`STANDING.md`, `roadmap/<file>.md`, `cards/<ID>.md`, in any case of letters, and their `.partial`) and that the data
does not generate now, then writes each page whole; any other file stays. `check` names each regular file there that
the data does not generate, and says which `render` deletes and which it keeps. An entry there that cannot be told a
file or not, a link that loops, one into a folder locked away, or one that resolves outside the project's root, whose
target is never read and does not change the answer, is a finding in its place, and `render`, `step` and `close`
refuse while one is in a folder `render` lists. A name that starts with a dot (a `.DS_Store`) stays and is not
named. **A file written by hand with a page's form is deleted:** a `pages/roadmap/README.md` is the page of a family
`readme`, and a `pages/cards/adr-0001.md` is that of an item `ADR-0001` ([an id's form](pieces.md)). Even with no
`notch.toml`, `render` no longer deletes a file that is no page, and `check` no longer names a hidden one.

`render`, `step` and `close` write nothing, the state included, and exit 2 naming the path, when something stands in
their way, which `check` says first: a symbolic link anywhere in the path of a page or of a state, from the root in; a
file where a folder of the pages should be; a folder where a page should be; a link or a folder where a write puts its
partial copy. A folder swapped for a link while a write runs is best effort. A folder where a state should be, or a
link on a state's way that leads out of the project's root, is first a state that does not read, a finding of shape:
`check` names it, and they refuse as for any.

A family's `file` is lowercase ASCII: on a disk that does not tell `Base.md` from `base.md` (macOS, Windows), git keeps
the old name of a file renamed only in case, and CI sees another page. A project that had an uppercase `file` renames
it once with `git mv`.
