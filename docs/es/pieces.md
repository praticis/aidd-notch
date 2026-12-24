<!-- translation of docs/pieces.md, git blob 2d97da27dda775b57b7993b2b9305777aa69a94e -->

# Las piezas

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../pieces.md); donde los dos difieran, vale el inglés.

| Pieza | Dónde | Quién la escribe |
|---|---|---|
| **El ítem:** qué hacer, y cuándo está hecho | `roadmap/<family>.toml` | quien planifica |
| **La ficha de ejecución:** cómo hacerlo, paso a paso, cada paso con la prueba que deja | `cards/<ID>.toml` | se escribe antes de que empiece el ítem |
| **El estado:** los pasos marcados, y el cierre | `state/<ID>.toml` | solo la herramienta, mediante `step` y `close` |
| **Las páginas** | `pages/` | nadie: se generan |

El id de un ítem se forma con mayúsculas y dígitos ASCII, en partes unidas por `-`, `.` o `_`; empieza por una letra y
termina en un dígito: `B1`, `E4-2`, `FE_1`. Como da nombre a archivos, no puede ser un nombre que Windows reserve para
un dispositivo (`COM1`).

Un ítem no guarda estado, y su ficha tampoco: el archivo de estado dice qué pasos están marcados y si el ítem está
cerrado. Un ítem que no necesita ficha se cierra sin ella, con `close ID --no-card`: su estado es solo el cierre. Las
personas escriben los ítems y las fichas; solo la herramienta escribe el estado. Las carpetas son estas, salvo que el
`notch.toml` del proyecto dé otras (véase [El `notch.toml` de un proyecto](notch-toml.md)).
