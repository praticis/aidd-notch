<!-- translation of docs/state.md, git blob a0ba833e44bcca104c96942fe447b6c6867d0733 -->

# El estado

[← Contenido](../../README.es.md#contenido)

> Esta página es una traducción del [original en inglés](../state.md); donde los dos difieran, vale el inglés.

- `state/<ID>.toml` guarda una línea por cada paso marcado (`on`, `by`, la `mark` de lo que dice el paso) y, una vez
  cerrado el ítem, el cierre (`on`, `by`, el `item_mark`, los `commits`, y `no_card = true` si el ítem no tiene ficha).
  Solo `step` y `close` lo escriben: una marca añade una línea, y la primera también la línea `[done]` que va encima.
- Toda escritura toma un bloqueo: `step`, `close`, `render` y `watch` crean `.aidd-notch.lock` en la raíz del proyecto y
  lo mantienen desde la primera lectura de la escritura hasta su última página. Otra escritura lo espera 5 s como
  máximo, y luego sale con 2 nombrando el archivo; `watch` lo nombra, sigue en marcha y vuelve a intentarlo en cuanto el
  bloqueo queda libre. `check`, `status` y `marks` nunca lo toman. Un comando matado en mitad de una escritura deja el
  archivo atrás: cuando no haya ninguna escritura en curso, bórralo. Pon `.aidd-notch.lock` en el `.gitignore` del
  proyecto: un bloqueo incluido en un commit por error bloquea todos los clones. `step` y `close` preguntan a git
  mientras tienen el bloqueo, así que un git lento hace esperar a las demás escrituras.
- Una escritura se juzga antes de hacerse. `step` y `close` construyen el nuevo estado en memoria y, cuando el ítem
  quedaría con un hallazgo (una marca sin su prueba, fuera de orden o sobre una ficha desfasada), no escriben nada y
  salen con 2, con un hallazgo por línea. Un primer `close` también se rechaza cuando el ítem abierto ya tiene un
  hallazgo.
- Un paso editado después de su marca se vuelve a marcar con `step ID N --again`, un paso a la vez, ya que cada marca
  responde solo por su propio paso; o, una vez cerrado el ítem, con `close ID --again`, que vuelve a marcar cada paso
  editado y lee su prueba en los commits. Un paso puesto antes de uno marcado, o un paso marcado quitado, saca de su
  sitio las marcas que le siguen: se restaura la ficha, y `--again` se rechaza mientras una marca corresponda a otro
  paso.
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
- Un ítem que no tiene ficha se cierra con `close ID --no-card`, una vez cerrados todos los ítems de los que depende, y
  su cierre nombra un commit o, cuando `notch.toml` declara repositorios, como máximo uno de cada uno de ellos: su
  archivo es solo el cierre. Una ficha que se escriba para el ítem una vez cerrado es un hallazgo, hasta que se quite la
  ficha o el archivo. Para reabrir el ítem, borra el archivo.
- `step` rechaza una prueba que git ignora, ya que ningún commit la contendría. Un archivo generado e incluido en un
  commit es una prueba como cualquier otra, y un archivo que git ya tiene no está ignorado. Si git no responde, el paso
  se marca: el cierre buscará el archivo.
- `close` pregunta a git, al final, por cada commit dado, uno por cada repositorio de la ficha: pregunta al git de la
  carpeta que `notch.toml` le da al repositorio o, si no hay ninguno declarado, al git que contiene la raíz del
  proyecto, y solo acepta un commit, buscado por su hash, nunca una rama ni un tag cuyo nombre sea ese hash. Una ficha
  de más de un repositorio necesita que estén declarados. Cuando falta git o tarda más de 10 s, cuando la carpeta está
  fuera de git o, si es la de otro repositorio, no es el nivel superior de su clon, o cuando el clon es superficial y el
  commit puede ser más antiguo, el cierre se rechaza, nunca se acepta. `check` nunca ejecuta git.
- Después, `close` busca cada prueba, y cada término, en el commit de su repositorio, y rechaza el cierre cuando alguno
  no está allí, nombrando el commit, el archivo y el paso. Un commit puede contener menos que el disco:
  - un archivo que git ignora no está en ningún commit, y el que un filtro guarda en otro sitio, como hace git LFS, está
    en el commit en forma de puntero: tienes que incluir el propio archivo en un commit, o dar al paso otra prueba;
  - un archivo de un submódulo, o de un clon situado dentro de la raíz, está en los commits de ese repositorio: declara
    ese repositorio como un `[[repo]]`;
  - un enlace solo se sigue dentro de la carpeta del repositorio de la prueba: uno que da una ruta absoluta, o que sube
    por encima de esa carpeta, aunque sea para volver, no lleva a ninguna prueba; escríbelo con una ruta relativa que no
    salga de esa carpeta;
  - una ruta se compara letra por letra, mayúsculas incluidas, aunque un disco pueda aceptar otra grafía: escríbela tal
    como la muestra git;
  - en un clon parcial, git trae el archivo; cuando no puede, el cierre se rechaza porque el archivo no se ha leído.
- `close ID --again` lee cada prueba de la ficha en los commits que tendrá el cierre, así que en el disco tiene que
  estar cada repositorio que tenga alguna prueba o cuyo commit se vuelva a dar. Cuando el cierre tenía un solo commit,
  del repositorio de la raíz, y lo conserva, solo se leen las pruebas de los pasos que se vuelven a marcar. Cuando en
  los commits conservados falta una prueba, con `--commit` se dan los que la contienen, uno por cada repositorio.
- Una prueba que una ficha antigua da como `../lib/a.py` no tiene una forma válida, tampoco en una ficha cerrada:
  declara `lib` y el repositorio de la raíz, nombra ambos en el `repos` de la ficha y escribe `lib:a.py`; un ítem
  cerrado requiere después `close ID --again` con un `--commit` de cada uno.
- `commits` nombra el commit cuyo árbol contiene el trabajo que el cierre atestigua. Cuando un ítem se cierra en su
  propio pull request, es el último commit de la rama antes del cierre, que un merge commit conserva en el historial;
  cuando se cierra después del merge, es el merge. Un pull request con squash o rebase crea commits nuevos, así que su
  ítem se cierra después del merge.
- `by` es lo que declara quien ejecuta `step` o `close`, y nada lo verifica: una firma en el commit nombra una clave, no
  a quien ejecutó el comando.
- `check` no vuelve a abrir la prueba de un ítem cerrado: un cierre al que le falta una prueba se rechaza, y los
  archivos pueden cambiar después de él. Solo `close ID --again` la lee, en los commits.
- Lo que se promete: el bloqueo se comprueba en un disco local, y sin garantía en uno de red; una fecha posterior a hoy,
  sin garantía; el calendario, la respuesta de git y las pruebas en los commits se comprueban; que un commit contenga el
  resto del árbol que se juzgó, no.
