# Adoption: the clients, hooks and the MCP

> What comes once a released version keeps this project's own roadmap.
>
> Page generated from `roadmap/adoption.toml`, the cards and the state. Do not edit it: change the TOML and run `render`.

- [ ] A1 The first client adopts the tool
  - **Done when:**
    1. its roadmap and its cards are converted, and the conversion loses no status, dependency or field
    2. `check` runs in its CI, with the tool pinned by hash
    3. one of its items goes from a card to closing
  - **Verified by:** the author (the proof is in the client's repository, outside this one)
  - **Depends on:** N9
  - **State:** waits for N9 (no card)
- [ ] A2 The second client adopts the tool
  - **Sketch:**
    - missing how its items are converted and proven equal one by one, and whether it takes cards from the start
  - **First step:** run a converter on its pages and compare each item with what its old reader gives
  - **Verified by:** the author (the proof is in the client's repository, outside this one)
  - **Depends on:** A1
  - **State:** a sketch: it has no end yet
- [ ] A3 Hooks that write the pages again on a save and a commit
  - **Sketch:**
    - missing which hooks a client installs, and how a hook is kept a convenience: `check` in CI is what guarantees
  - **First step:** write the commit hook for this repository and use it for a week
  - **Verified by:** anyone
  - **Depends on:** A1
  - **State:** a sketch: it has no end yet
- [ ] A4 An MCP server over `ops`: reads first, then writes
  - **Sketch:**
    - missing the list of tools and how `step` says who ticked; `close` stays off, the root is fixed, only ids come in
  - **First step:** the read tools over `ops` (the status, an item, a card), tried by an agent on this roadmap
  - **Verified by:** anyone
  - **Depends on:** A1
  - **State:** a sketch: it has no end yet
- [ ] A5 The agent under the author's account, or with its own
  - **Sketch:**
    - missing what each way changes (who signs, who approves a merge, what `by` may claim) and where a project chooses it
  - **First step:** give this repository's agent its own account and signing key, and run one item through it
  - **Verified by:** the author (the accounts and the keys are the author's, and the repository's settings the maintainers')
  - **Depends on:** P3
  - **State:** a sketch: it has no end yet
- [ ] A6 An action that runs the tool in a project's CI on GitHub
  - **Sketch:**
    - missing which commands it runs, how it pins the tool, and what history and permissions it asks for
    - missing how it stays a convenience: a project on another CI runs the same commands, and loses nothing
  - **First step:** run it, pinned by hash, from a throwaway repository's workflow, beside the same commands written out
  - **Verified by:** anyone
  - **Depends on:** N8
  - **State:** a sketch: it has no end yet
