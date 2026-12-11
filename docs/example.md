# What it looks like

[← Contents](../README.md#contents)

An item of a roadmap, from the made-up project in `examples/shelf`: what to do, and when it is done.

```toml
# examples/shelf/roadmap/delivery.toml
[[item]]
id = "E2"
title = "The first published version, `v0.1.0`"
done_when = [
  "the tag `v0.1.0` is on the commit the install was rehearsed on",
  "`CHANGELOG.md` says what the version brings and what it does not bring yet",
]
verified_by = "author"
verified_why = "the tag is the author's"
depends_on = ["E1"]
```

A step of another item's execution card: what to do, the file it leaves, and a term that file must hold.

```toml
# examples/shelf/cards/B3.toml
[[step]]
do = "Ask the author which document identifies a reader, and write the answer down."
proof = ["docs/readers.md"]
proof_has = ["Accepted document"]
```
