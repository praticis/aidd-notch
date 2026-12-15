<!-- translation of docs/check.md, git blob 5072ebd5aa81b8935f5bdd2718c18912d946c6d5 -->

# Lo que encuentra `check`

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../check.md); donde los dos difieran, vale el inglés.

- **La forma de los datos:** una clave que el formato no conoce, una que falta, un valor de otro tipo, y un texto o una
  lista fuera de sus límites ([Lo que puede contener un valor](values.md)).
- **Las reglas:** una sola manera de que un ítem termine; dependencias que existen y no cierran ningún ciclo; la ficha
  de un ítem abierto al día con su ítem y con lo que manda leer; pasos en orden; cada paso marcado de un ítem abierto
  con su prueba, el archivo presente y que contiene lo que pide el paso.
- **El estado:** una marca que ya no corresponde a su paso (editado, o desplazado por un paso puesto antes de él o
  quitado); un ítem cerrado editado desde su cierre; un archivo de estado sin ítem o sin ficha, un registro de un paso
  que la ficha no tiene, una fecha que no es ningún día del calendario (`2026-02-30`), y un archivo que no está en la
  única forma que escribe la herramienta.
- **Las páginas:** una página que no es lo que los datos generan ahora, y una página que no mostraría lo que dicen los
  datos. Cada página la dibuja el renderizador de GitHub y debe ser el texto del generador con cada valor en su sitio, y
  nada más. El hallazgo de una página nombra el primer punto donde la página difiere, no quién la rompió: cuando cambia
  un solo valor, es el valor nombrado, o el vecino que el JSON da como `other`; un delimitador que quedó latente en otro
  valor puede hacer que sea un tercero.
- **Un archivo que no se puede leer** como texto, o que no es un archivo regular (una carpeta, un FIFO, un enlace a
  nada), es un hallazgo en su sitio, y también lo es una carpeta que no se puede listar.
- **Lo que impide una escritura:** [en la carpeta de las páginas](pages-folder.md).
- **Como datos:** `check --json` imprime `{"format": 1, "title", "items", "families", "cards", "pages", "findings"}`,
  cada hallazgo con un `code` estable, su `file`, su `place` y sus `params`, en el orden del texto, en ASCII. Cada valor
  de un `place` es un texto: el que escribe la frase del hallazgo, salvo en `read`, donde es el número del `[[read]]`
  contado desde 1, y en `closed`, donde está vacío; sin garantía cuando el valor en los datos no es un texto (un `id`
  dado como lista). Un código nunca se reutiliza; cada uno tiene un tipo (`shape`, `rule`, `page`, `commit`), dado en
  `src/aidd_notch/findings.py`. A partir de la primera versión publicada, los códigos y las claves de `[labels]`
  conservan sus nombres. Un código o un parámetro nuevo es una adición; `format` cambia solo cuando un campo cambia de
  significado o desaparece.
