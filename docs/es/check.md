<!-- translation of docs/check.md, git blob da392eabba5af791cdbcad87b136b25667d0ed79 -->

# Lo que encuentra `check`

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../check.md); donde los dos difieran, vale el inglés.

- **La forma de los datos:** una clave que el formato no conoce, una que falta, un valor de otro tipo, y un texto o una
  lista fuera de sus límites ([Lo que puede contener un valor](values.md)).
- **Las reglas:** una sola manera de que un ítem termine; dependencias que existen y no cierran ningún ciclo; la ficha
  de un ítem abierto al día con su ítem y con lo que manda leer; pasos en orden; cada paso marcado de un ítem abierto
  con su prueba, el archivo presente y que contiene lo que pide el paso; cada prueba, en un repositorio que la ficha
  nombra. Una prueba solo muestra que sus archivos están presentes y contienen sus términos: lo que ya estaba allí antes
  del paso no prueba nada.
- **El estado:** una marca que ya no corresponde a su paso (editado, o desplazado por un paso puesto antes de él o
  quitado); un ítem cerrado editado desde su cierre; un cierre cuyos commits no son exactamente uno de cada repositorio
  de su ficha; un archivo de estado sin ítem, o sin ficha salvo que el ítem se haya cerrado sin ella; un registro de un
  paso que la ficha no tiene, una fecha que no es ningún día del calendario (`2026-02-30`), y un archivo que no está en
  la única forma que escribe la herramienta.
- **Las páginas:** una página que no es lo que los datos generan ahora, y una página que no mostraría lo que dicen los
  datos. Cada página la dibuja el renderizador de GitHub y debe ser el texto del generador con cada valor en su sitio, y
  nada más. El hallazgo de una página nombra el primer punto donde la página difiere, no quién la rompió: cuando cambia
  un solo valor, es el valor nombrado, o el vecino que el JSON da como `other`; un delimitador que quedó latente en otro
  valor puede hacer que sea un tercero.
- **Un archivo que no se puede leer** como texto, o que no es un archivo regular (una carpeta, un FIFO, un enlace a
  nada), es un hallazgo en su sitio, y también lo es una carpeta que no se puede listar.
- **Nada fuera de la raíz del proyecto:** un archivo o una carpeta que, a través de un enlace, acaba fuera de la raíz o
  dentro de `.git` es un hallazgo en su sitio, con la razón "it resolves outside the project's root" o "it resolves into
  git's own folder", y no se lee ni se muestra nada de él. En la carpeta de las páginas, es una entrada de la que no se
  puede saber si es un archivo o no; pero en la ruta de una página o de una carpeta de las páginas, o donde una
  escritura pone su copia parcial, es un enlace que impide una escritura, sin ninguna de esas razones, y cada página a
  la que se llega a través de él queda desfasada, porque no se lee ninguna de ellas. Una ruta que una ficha indica, sea
  de una prueba o de un archivo que leer, no tiene una forma válida cuando es absoluta, sube con `..` o entra en `.git`.
  Eso es lo que se comprueba; Windows, una carpeta cambiada por un enlace mientras se lee y un nombre que solo conoce el
  disco quedan sin garantía; un enlace duro, un bind mount y un archivo del proyecto que git ignora parecen un archivo
  cualquiera y quedan fuera de alcance.
- **Salvo una prueba en otro repositorio,** que se lee en la carpeta que `notch.toml` da a ese repositorio, y en ninguna
  otra: una prueba que, a través de un enlace, acaba fuera de esa carpeta es un hallazgo, con la razón
  "it resolves outside its repository". `check` dice si un archivo de allí contiene un término, y no muestra nada de él.
  Si en esa carpeta no hay ningún clon, el hallazgo es `proof-unreached`, porque nadie leyó la prueba, y `check` sale
  con 1; un paso sin marcar y un ítem cerrado no necesitan ningún clon allí. Por eso, en el CI, haz checkout de los
  repositorios uno junto a otro, tal como los sitúa `notch.toml`:

  ```yaml
  - uses: actions/checkout@v4
    with: {path: app}
  - uses: actions/checkout@v4
    with: {repository: owner/lib, path: lib}
  - run: aidd-notch --root app check
  ```

  El checkout toma la rama por omisión del otro repositorio: una prueba que está en un pull request de ese repositorio
  se encuentra una vez hecho el merge del pull request.
- **Lo que impide una escritura:** [en la carpeta de las páginas](pages-folder.md).
- **Como datos:** `check --json` imprime `{"format": 1, "title", "items", "families", "cards", "pages", "findings"}`,
  cada hallazgo con un `code` estable, su `file`, su `place` y sus `params`, en el orden del texto, en ASCII. Cada valor
  de un `place` es un texto: el que escribe la frase del hallazgo, salvo en `read`, donde es el número del `[[read]]`
  contado desde 1, y en `closed`, donde está vacío; sin garantía cuando el valor en los datos no es un texto (un `id`
  dado como lista). Un código nunca se reutiliza; cada uno tiene un tipo (`shape`, `rule`, `page`, `commit`, `range`),
  dado en `src/aidd_notch/findings.py`. A partir de la primera versión publicada, los códigos y las claves de `[labels]`
  conservan sus nombres. Un código o un parámetro nuevo es una adición; `format` cambia solo cuando un campo cambia de
  significado o desaparece. `closings --json` imprime `{"format": 1, "judged", "elsewhere", "findings"}`: el archivo de
  estado de cada cierre juzgado, el de cada cierre cuyos commits son todos de otro repositorio, y los hallazgos, en la
  misma forma, del tipo `range`.
