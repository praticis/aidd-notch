<!-- translation of docs/pieces.md, git blob 3a08da20b7862518162a98aa8d250724a5cbc19f -->

# Las piezas

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../pieces.md); donde los dos difieran, vale el inglés.

| Pieza | Dónde | Quién la escribe |
|---|---|---|
| **El ítem:** qué hacer, y cuándo está hecho | `roadmap/<family>.toml` | quien planifica |
| **La ficha de ejecución:** cómo hacerlo, paso a paso, cada paso con la prueba que deja | `cards/<ID>.toml` | se escribe antes de que empiece el ítem |
| **El estado:** los pasos marcados, y el cierre | `state/<ID>.toml` | solo la herramienta, mediante `step` y `close` |
| **Las páginas** | `pages/` | nadie: se generan |

Un ítem no guarda estado, y su ficha tampoco: el archivo de estado dice qué pasos están marcados y si el ítem está
cerrado. Las personas escriben los ítems y las fichas; solo la herramienta escribe el estado. Las carpetas son estas,
salvo que el `notch.toml` del proyecto dé otras (véase [El `notch.toml` de un proyecto](notch-toml.md)).
