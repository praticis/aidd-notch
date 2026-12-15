<!-- translation of docs/notch-toml.md, git blob c35de773079a0a68ce95e29c2bb4a8f546f667b2 -->

# El `notch.toml` de un proyecto

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../notch-toml.md); donde los dos difieran, vale el inglés.

Opcional, en la raíz del proyecto; sin él, todo es como en [Las piezas](pieces.md). Mientras tenga un hallazgo, no se
lee ninguna carpeta: `check` no cuenta ningún ítem y solo dice lo que está mal en el archivo, y un comando que lee los
datos se niega. Sus claves forman un conjunto cerrado: un proyecto no nombra ninguna clave, código, hueco ni página
propios.

- `[paths]`: `roadmap`, `cards`, `state` y `pages`, cada una, una carpeta relativa a la raíz, en ASCII, sin ninguna
  parte oculta (que empiece por un punto), ninguna igual a otra ni dentro de otra. El mapa es `<roadmap>/map.toml`.
- `language`: un código de idioma como `es` o `pt-BR`; `en` por omisión, y cualquier código cuya primera parte sea
  `en`, en mayúsculas o minúsculas, es inglés.
- `[labels]`: las palabras de las páginas, por clave: el catálogo es `src/aidd_notch/labels.py`, con el inglés y los
  huecos de cada una (`{done} of {total} steps`). En inglés un proyecto cambia las etiquetas que quiere; en otro idioma
  da todas las etiquetas. Una etiqueta que entonces falte es un hallazgo que no detiene nada, y la página dibuja el
  inglés hasta que llegue: una versión publicada que añade una etiqueta la nombra. Un hueco se llena con un recuento,
  una fecha o ids, nunca con un texto que escribió una persona. Una etiqueta no concuerda con su recuento: `{n} items`
  dice `1 items`, y conviene redactar una etiqueta en otro idioma de modo que no necesite concordar (`ítems: {n}`).
- `[[repo]]`: cada repositorio que una ficha puede nombrar, con su `name` y su `path` desde la raíz (`.` para el de la
  propia raíz). Una vez declarados, una ficha que nombre otro es un hallazgo, y `close` rechaza un commit de uno cuya
  ruta no sea `.`, hasta que una versión publicada posterior lo cubra.

Una etiqueta es texto del generador, no un valor: se comprueba al leerla, contra una forma, y `check` nunca la dibuja.

- **La forma:** letras de cualquier sistema de escritura y sus diacríticos, dígitos y espacios simples, nunca en los
  extremos; de la puntuación ASCII solo `,.;:'()?!-`, y cualquier puntuación que no sea ASCII; empieza con una letra,
  con `(` o con esa puntuación; sin `www`, en mayúsculas o minúsculas; ninguna de las letras y los diacríticos que una
  página no muestra (el `Default_Ignorable_Code_Point` de Unicode 15.0, como los selectores de variante y el relleno de
  Hangul); 160 caracteres como máximo; leída con sus huecos como dígitos, no empieza como lo haría una lista
  (`{n}. {done}`). La regla sobre las listas es más amplia que el daño, a propósito: también rechaza `{n}.º`.
- **Lo que se promete:** un barrido en los tests pone cada candidato de la forma en cada lugar donde el generador pone
  una etiqueta, y no encuentra ninguna página cambiada, contra el cmark-gfm fijado; las demás letras, y la puntuación
  no ASCII más allá de `¡ ¿ « » — … “ ”`, van sin garantía; los atajos de emoji de GitHub (`:ok:`) y las matemáticas,
  que cmark-gfm no dibuja, no se comprueban, ni en una etiqueta ni en un valor.
- **El idioma:** `status`, los hallazgos y los rechazos hablan inglés, sea cual sea el idioma: solo cambian las
  etiquetas, y `check --json` es lo que lee una máquina.
