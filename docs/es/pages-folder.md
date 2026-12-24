<!-- translation of docs/pages-folder.md, git blob 1f647499cb1819523331ce2c6e523887202475c3 -->

# La carpeta de las páginas

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../pages-folder.md); donde los dos difieran, vale el inglés.

La carpeta de las páginas es de la herramienta. `render` borra solo los archivos que tienen la forma de una página
(`ROADMAP.md`, `STANDING.md`, `roadmap/<file>.md`, `cards/<ID>.md`, en mayúsculas o minúsculas, y sus `.partial`) y que
los datos no generan ahora, y luego escribe cada página entera; cualquier otro archivo se queda. `check` nombra cada
archivo regular de allí que los datos no generan, y dice cuáles borra `render` y cuáles conserva. Una entrada de esa
carpeta de la que no se puede saber si es un archivo o no (un enlace en bucle, uno a una carpeta sin acceso o uno que
apunta fuera de la raíz del proyecto, cuyo destino nunca se lee y no cambia la respuesta) es un
hallazgo en su sitio, y `render`, `step` y `close` se niegan mientras haya una en una carpeta que `render` lista. Un
nombre que empieza con un punto (un `.DS_Store`) se queda y no se nombra. **Un archivo escrito a mano con la forma de
una página se borra:** un `pages/roadmap/README.md` es la página de una familia `readme`, y un `pages/cards/adr-0001.md`
es la de un ítem `ADR-0001` ([la forma de un id](pieces.md)). Incluso sin `notch.toml`, `render` ya no borra un archivo
que no es una página, y `check` ya no nombra uno oculto.

`render`, `step` y `close` no escriben nada, ni siquiera el estado, y salen con 2 nombrando la ruta, cuando algo impide
su escritura, algo que `check` dice antes: un enlace simbólico en cualquier punto de la ruta de una página o de un
estado, desde la raíz hacia dentro; un archivo donde debería estar una carpeta de las páginas; una carpeta donde
debería estar una página; un enlace o una carpeta donde una escritura pone su copia parcial. Una carpeta cambiada por
un enlace mientras se ejecuta una escritura queda sin garantía. Una carpeta donde debería estar un estado, o un enlace
que, en la ruta de un estado, lleva fuera de la raíz del proyecto, es, ante
todo, un estado que no se puede leer, un hallazgo de forma: `check` lo nombra, y esos tres comandos se niegan como ante
cualquier otro.

El `file` de una familia es ASCII en minúsculas: en un disco que no distingue `Base.md` de `base.md` (macOS, Windows),
git conserva el nombre antiguo de un archivo renombrado cambiando solo mayúsculas y minúsculas, y el CI ve otra página.
Un proyecto que tenía un `file` con mayúsculas lo renombra una vez con `git mv`.
