<!-- translation of docs/values.md, git blob ab2de9a664eb85fca3fffd53c3396d1876d15b7d -->

# Lo que puede contener un valor

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../values.md); donde los dos difieran, vale el inglés.

- Todo texto es una sola línea: sin salto de línea, y sin ningún carácter de control o invisible (las categorías Cc, Cf,
  Zl y Zp de Unicode 15.0, como una tabla fija: la misma en cualquier Python).
- Un `title` contiene como máximo 60 caracteres, y cualquier otro texto como máximo 160, contados en puntos de código
  del valor tal como está escrito, Markdown incluido.
- Una lista contiene como máximo 6 entradas en `done_when` y en `sketch`, 12 pasos, y 5 en `do_not` y en `stop_if`.
  `done_when`, `sketch`, `step` y la `proof` de un paso nunca están vacíos.
- `done_when` es siempre una lista, aunque sea de una sola condición: un texto ahí es un hallazgo de forma. Escribe
  `done_when = ["…"]`; un ítem cerrado convertido así lo registra con `close ID --again`. El `about` del mapa y de
  una familia es opcional, y una página sin él no dibuja ninguna línea para él.
- Un texto fuera de estos límites es un hallazgo de forma: `check` sale con 1 sin mirar las páginas, y `render`,
  `status`, `step` y `close` salen con 2 hasta que se corrija.
- En la página, un valor es texto en línea que muestra lo que dice: sin HTML ni comentario, sin texto tachado, sin
  imagen, sin título de enlace ni enlace sin texto, sin nota al pie, sin definición de enlace, y sin ningún carácter de
  control o invisible, ni siquiera uno escrito como referencia de carácter, por ejemplo `&#8203;`. Un término de
  `proof_has` se dibuja como código que contiene exactamente el término.
- Una `note` es parte de su ítem: editarla, como cualquier otra edición, deja desfasados la ficha de un ítem abierto y
  el cierre de uno cerrado.
- La huella de un ítem recoge lo que el ítem dice, no dónde está: su `slice` no forma parte de ella, y mover un ítem a
  otra franja no deja desfasada ninguna ficha.
- En un archivo de estado, quién (`by`) es una sola palabra en minúsculas, como `agent` o `author`; una fecha se
  escribe `YYYY-MM-DD` en dígitos ASCII; un paso es su número tal como lo cuenta la ficha (`1`, nunca `01`); una huella
  son 8 dígitos hexadecimales.
- El TOML lo lee el Python que ejecuta la herramienta, así que escribe tus archivos en TOML 1.0, que todas las versiones
  de Python leen. Python 3.15 también acepta TOML 1.1, como `\x41` en un texto o una tabla en línea escrita en varias
  líneas, y un Python anterior rechaza un archivo que use algo así y dice que no es TOML válido.
- Lo que se promete: las páginas se comprueban contra cmark-gfm 2025.10.22 con las extensiones y las notas al pie de
  GitHub. Lo ancha que se ve una línea en una pantalla va sin garantía. Las matemáticas de GitHub, que cmark-gfm no
  conoce, no se comprueban.
