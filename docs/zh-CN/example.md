<!-- translation of docs/example.md, git blob be5f17b863ccb668c8af3722a29a3f278aad5365 -->

# 它的样子

[← 目录](../../README.zh-CN.md#目录)

> 本页译自[英文原文](../example.md)；两者不一致时，以英文为准。

路线图中的一个条目，取自 `examples/shelf` 中的虚构项目：要做什么，以及何时算完成。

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

另一个条目的执行卡中的一个步骤：要做什么、它留下的文件，以及该文件必须包含的一段字样。

```toml
# examples/shelf/cards/B3.toml
[[step]]
do = "Ask the author which document identifies a reader, and write the answer down."
proof = ["docs/readers.md"]
proof_has = ["Accepted document"]
```
