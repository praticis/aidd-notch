<!-- translation of docs/example.md, git blob be5f17b863ccb668c8af3722a29a3f278aad5365 -->

# Como é

[← Conteúdo](../../README.pt-BR.md#conteúdo)

> Esta página é uma tradução do [original em inglês](../example.md); onde os dois divergirem, vale o inglês.

Um item de um roadmap, do projeto fictício em `examples/shelf`: o que fazer, e quando está feito.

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

Um passo da ficha de execução de outro item: o que fazer, o arquivo que ele deixa e um termo que esse arquivo tem de
conter.

```toml
# examples/shelf/cards/B3.toml
[[step]]
do = "Ask the author which document identifies a reader, and write the answer down."
proof = ["docs/readers.md"]
proof_has = ["Accepted document"]
```
