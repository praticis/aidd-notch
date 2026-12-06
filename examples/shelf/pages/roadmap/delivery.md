# Delivery: install and publish

> How Shelf reaches a library's desk.
>
> Page generated from `roadmap/delivery.toml`, the cards and the state. Do not edit it: change the TOML and run `render`.

- [ ] E1 Install Shelf with one command
  - **Done when:**
    1. on a clean machine, `./install.sh` leaves Shelf answering at `localhost:8080`, and running the command again erases no data
  - **Verified by:** the author (the test runs on a machine of the author's, which no CI job has)
  - **Depends on:** B4
  - **Not to do:** ask for an administrator's password: Shelf runs under the account of whoever installs it
  - **State:** waits for B4 (no card)
- [ ] E2 The first published version, `v0.1.0`
  - **Done when:**
    1. the tag `v0.1.0` is on the commit the install was rehearsed on
    2. `CHANGELOG.md` says what the version brings and what it does not bring yet
  - **Verified by:** the author (the tag is the author's)
  - **Depends on:** E1
  - **State:** waits for E1 (no card)
- [ ] E3 A warning of a late return, by e-mail
  - **Sketch:**
    - it is not known whether the library has the readers' e-mail addresses
    - nor who answers when a reader complains of the warning
  - **First step:** ask at the desk how many readers left an e-mail address on the paper register
  - **Verified by:** the author (the answer depends on a talk with the library)
  - **Depends on:** B4
  - **State:** a sketch: it has no end yet
