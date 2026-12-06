# Base: the catalog and the loan

> What must exist for a book to leave with a reader and come back.
>
> Page generated from `roadmap/base.toml`, the cards and the state. Do not edit it: change the TOML and run `render`.

- [x] B1 The repository with tests and continuous integration
  - **Done when:**
    1. `ci/pipeline.yml` runs the tests on every push
    2. an example test passes
  - **Verified by:** anyone
  - **Depends on:** nothing
  - **Output:** `ci/pipeline.yml` and the `src/` folder
  - **State:** done on 2026-11-18 ([card](../cards/B1.md))
- [ ] B2 The catalog of books: add, list and withdraw
  - **Done when:**
    1. a book is added with a title, an author and a shelf number, and the shelf number does not repeat
    2. the list of books says, for each one, whether it is on the shelf or on loan
    3. withdrawing a book takes it off the list without erasing its history
  - **Verified by:** anyone
  - **Depends on:** B1
  - **Not to do:** store the book's cover: images come later
  - **State:** in progress, 2 of 4 steps ([card](../cards/B2.md))
- [ ] B3 The register of readers, with one document per reader
  - **Done when:**
    1. a reader is added with a name and a document, and the same document does not enter twice
  - **Verified by:** the author (who may register is the library's rule, and only the author knows it)
  - **Depends on:** B1
  - **State:** can start ([card](../cards/B3.md))
- [ ] B4 Loan and return: a book leaves with a reader and comes back
  - **Done when:**
    1. a book that is on the shelf leaves with a registered reader, with the date it is due back
    2. a book on loan does not leave again before it comes back
    3. the return puts the book back on the shelf and closes the loan
  - **Verified by:** anyone
  - **Depends on:** B2, B3
  - **Not to do:** compute a fine or warn of a late return: that is E3's
  - **Note:** until this item is done, the desk lends on paper slips
  - **State:** waits for B2, B3 (no card)
- [ ] B5 Search by title and by author
  - **Sketch:**
    - it is not decided whether the search forgives a typing mistake, nor what measures that it found the right book
  - **First step:** ten real searches from the desk, each with the book it should find
  - **Verified by:** anyone
  - **Depends on:** B2
  - **State:** a sketch: it has no end yet
