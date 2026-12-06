# Renderer memory

Calibration commit: `a16db716dc3dcb121946bb7a067cde11f7de3c87`
PR head: `a9eec68787bebf89afb2491adf49a864e9275aab`. Actions run 47562587604, attempt 1.
Linux-7.0.0-1020-azure-x86_64-with-glibc2.43, Python 3.12.16, cmarkgfm 2025.10.22.

## RSS margin

Bound: 8388608 bytes. Five processes per condition.

| Condition | Minimum bytes | Maximum bytes | Spread bytes | Margin bytes |
|---|---:|---:|---:|---:|
| intact/page | 8192 | 8192 | 0 | 8380416 |
| intact/empty | 0 | 0 | 0 | 8388608 |
| omit-tree/page | 239550464 | 239550464 | 0 | 231161856 |
| omit-html/page | 22503424 | 22503424 | 0 | 14114816 |
| omit-parser/page | 2301952 | 2301952 | 0 | observed only |
| omit-parser/empty | 22401024 | 22401024 | 0 | 14012416 |

## Check duration

Milliseconds over 20 paired runs, for information.

| Project | Base median | Current median | Base p90 | Current p90 | Median paired difference |
|---|---:|---:|---:|---:|---:|
| shelf | 64.147 | 66.257 | 65.143 | 66.726 | 1.997 |
| roadmap | 82.086 | 83.937 | 82.729 | 84.649 | 1.784 |
