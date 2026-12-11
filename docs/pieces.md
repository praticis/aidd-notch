# The pieces

[← Contents](../README.md#contents)

| Piece | Where | Who writes it |
|---|---|---|
| **The item:** what to do, and when it is done | `roadmap/<family>.toml` | whoever plans |
| **The execution card:** how to do it, step by step, each step with the proof it leaves | `cards/<ID>.toml` | written before the item starts |
| **The state:** the steps ticked, and the closing | `state/<ID>.toml` | the tool alone, through `step` and `close` |
| **The pages** | `pages/` | nobody: they are generated |

An item keeps no state, and neither does its card: the state file says which steps are ticked and whether the item is
closed. People write the items and the cards; only the tool writes the state. The folders are these unless the project's
`notch.toml` gives others (see [A project's `notch.toml`](notch-toml.md)).
