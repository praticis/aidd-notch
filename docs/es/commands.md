<!-- translation of docs/commands.md, git blob e809833cd14925845ce9dbc53615221d6624d8b0 -->

# Comandos

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../commands.md); donde los dos difieran, vale el inglés.

| Comando | Qué hace |
|---|---|
| `check` | la forma de los datos, las reglas, las fichas y las páginas; sale con 1 ante un hallazgo; `--json` da los hallazgos como datos |
| `status` | en qué punto está el trabajo: lo hecho, lo que está en curso con su siguiente paso, lo que puede empezar, lo que espera |
| `render` | vuelve a escribir las páginas a partir de los datos |
| `watch` | vuelve a escribir las páginas cada vez que se guarda un archivo TOML |
| `step ID N --by WHO` | marca un paso en `state/<ID>.toml`, salvo que git ignore su prueba, y vuelve a escribir las páginas; `--again` vuelve a marcar, en un ítem abierto, un paso editado después de su marca |
| `close ID --by WHO --commit REPO@HASH` | cierra un ítem, una vez que git tiene cada commit dado, uno por cada repositorio de su ficha, y esos commits contienen las pruebas de la ficha; `--no-card` cierra un ítem que no tiene ficha; `close ID --again` registra una corrección hecha después del cierre |
| `closings A..B` | lo que un rango añade después del commit nombrado por un cierre que el rango escribe: trabajo, o un merge que git no hace por sí solo; sale con 1 ante un hallazgo; `--json` da el resultado como datos |
| `marks` | la huella de cada ítem y de cada archivo que una ficha manda leer |

Solo `step`, `close` y `closings` preguntan a git; `check`, nunca. Para el repositorio de la raíz, el git al que
preguntan es aquel en el que está la carpeta del proyecto: si el proyecto no tiene git propio y está dentro de una
carpeta de otro git, responde ese otro. Si ese git ignora el proyecto, tienes que ejecutar `git init` en la raíz del
proyecto.

Cada comando sale con 0 cuando no tiene nada que decir, con 1 ante un hallazgo, con 2 cuando lo pedido no se puede hacer
(no se escribe nada), y con 3 cuando lo detuvo un fallo inesperado: puede haber quedado una escritura a medias, y
`check` dice qué quedó en pie. Un lector que cierra su extremo de stdout (`check | head`), y un flujo cerrado antes del
inicio, no detienen nada. `watch` escribe las páginas y dice lo que encuentra `check` cada vez que cambian los datos o
`notch.toml`, y sale con 0 cuando lo detienen. Una escritura de `watch` rechazada porque otra escritura mantiene el
bloqueo se vuelve a intentar en cuanto el bloqueo queda libre, sin necesidad de que cambien los datos; una rechazada por
otra causa espera al siguiente cambio.
