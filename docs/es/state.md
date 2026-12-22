<!-- translation of docs/state.md, git blob 6c89058d26f46364b453888464fefbeb0106001f -->

# El estado

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../state.md); donde los dos difieran, vale el inglés.

- `state/<ID>.toml` guarda una línea por cada paso marcado (`on`, `by`, la `mark` de lo que dice el paso) y, una vez
  cerrado el ítem, el cierre (`on`, `by`, el `item_mark`, los `commits`). Solo `step` y `close` lo escriben: una marca
  añade una línea, y la primera también la línea `[done]` que va encima.
- Toda escritura toma un bloqueo: `step`, `close`, `render` y `watch` crean `.aidd-notch.lock` en la raíz del proyecto y
  lo mantienen desde la primera lectura de la escritura hasta su última página. Otra escritura lo espera 5 s como
  máximo, y luego sale con 2 nombrando el archivo; `watch` lo nombra, sigue en marcha y vuelve a intentarlo en cuanto el
  bloqueo queda libre. `check`, `status` y `marks` nunca lo toman. Un comando matado en mitad de una escritura deja el
  archivo atrás: cuando no haya ninguna escritura en curso, bórralo. Pon `.aidd-notch.lock` en el `.gitignore` del
  proyecto: un bloqueo incluido en un commit por error bloquea todos los clones.
- Una escritura se juzga antes de hacerse. `step` y `close` construyen el nuevo estado en memoria y, cuando el ítem
  quedaría con un hallazgo (una marca sin su prueba, fuera de orden o sobre una ficha desfasada), no escriben nada y
  salen con 2, con un hallazgo por línea. Un primer `close` también se rechaza cuando el ítem abierto ya tiene un
  hallazgo.
- Un paso editado después de su marca se vuelve a marcar con `step ID N --again`, un paso a la vez, ya que cada marca
  responde solo por su propio paso; o, una vez cerrado el ítem, con `close ID --again`, que vuelve a marcar cada paso
  editado y vuelve a abrir su prueba. Un paso puesto antes de uno marcado, o un paso marcado quitado, saca de su sitio
  las marcas que le siguen: se restaura la ficha, y `--again` se rechaza mientras una marca corresponda a otro paso.
- Una marca que salta un paso que falta se arregla marcando ese paso. Si salta dos, se rechaza marcar cualquiera de
  ellos: borra la línea de la marca, y luego marca los pasos en orden.
- Las huellas por sí solas no distinguen algunos cambios de una edición: un paso movido y editado a la vez, y un paso
  marcado quitado sin ninguna marca después, cuyo lugar ocupa el paso siguiente. Vuelve a leer el paso antes de
  `--again`.
- `close ID --again` asienta una corrección: conserva cuándo y por quién se hizo el ítem, y sus commits salvo que se den
  otros nuevos; git registra quién la asentó. El trabajo hecho después del cierre es un ítem nuevo; una corrección de lo
  que un cierre atestiguó quita primero el cierre, y luego cierra de nuevo.
- Ningún comando quita un registro; para quitarlo, borra la línea de una marca, o las líneas del cierre desde
  `[closed]` hacia abajo con la línea en blanco que tienen encima, o el archivo cuando no quede ningún registro, o
  recupera el archivo de git; `check` exige que el resto tenga la forma de la herramienta.
- Una fecha es un día del calendario, y `step` y `close` rechazan una posterior a hoy según el reloj de la máquina;
  `check` no lee el reloj.
- `close` pregunta a git, al final, si existe cada commit dado, y solo acepta un objeto que sea un commit. Pregunta al
  git que contiene la raíz del proyecto, tanto para un `REPO` que la ficha nombra como para una ficha de un solo
  repositorio. No se puede llegar al repositorio del commit, y el cierre se rechaza, nunca se acepta, cuando falta git
  o tarda más de 10 s, cuando la raíz está fuera de git, cuando el clon es superficial y el commit puede ser más
  antiguo, o cuando la ficha nombra más de un repositorio. `check` nunca ejecuta git.
- `commits` nombra el commit cuyo árbol contiene el trabajo que el cierre atestigua. Cuando un ítem se cierra en su
  propio pull request, es el último commit de la rama antes del cierre, que un merge commit conserva en el historial;
  cuando se cierra después del merge, es el merge. Un pull request con squash o rebase crea commits nuevos, así que su
  ítem se cierra después del merge.
- `by` es lo que declara quien ejecuta `step` o `close`, y nada lo verifica: una firma en el commit nombra una clave, no
  a quien ejecutó el comando.
- La prueba de un ítem cerrado no se vuelve a abrir: un cierre al que le falta una prueba se rechaza, y los archivos
  pueden cambiar después de él.
- Lo que se promete: el bloqueo se comprueba en un disco local, y sin garantía en uno de red; una fecha posterior a hoy,
  sin garantía; el calendario y la respuesta de git se comprueban; que un commit dado contenga el árbol que se juzgó,
  no.
