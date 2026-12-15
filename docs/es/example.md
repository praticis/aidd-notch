<!-- translation of docs/example.md, git blob be5f17b863ccb668c8af3722a29a3f278aad5365 -->

# Cómo se ve

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../example.md); donde los dos difieran, vale el inglés.

Un ítem de una hoja de ruta, del proyecto inventado que está en `examples/shelf`: qué hacer, y cuándo está hecho.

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

Un paso de la ficha de ejecución de otro ítem: qué hacer, el archivo que deja, y un término que ese archivo debe
contener.

```toml
# examples/shelf/cards/B3.toml
[[step]]
do = "Ask the author which document identifies a reader, and write the answer down."
proof = ["docs/readers.md"]
proof_has = ["Accepted document"]
```
