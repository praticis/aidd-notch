<!-- translation of CONTRIBUTING.md, git blob ba0c7e62751ea6a17d6bbfdd823ec47ae9d85df3 -->

# Contribuir a aidd-notch

> Esta página es una traducción del [original en inglés](../../CONTRIBUTING.md); donde los dos difieran, vale el inglés.

Las reglas para el pull request de cualquier persona están en [`AGENTS.md`](../../AGENTS.md) (en inglés):

- Para todo pull request: [Todo cambio](../../AGENTS.md#every-change) (en inglés).
- Para un pull request de quien no es mantenedor: [Un pull request externo](../../AGENTS.md#a-pull-request-from-outside)
  (en inglés).

Lo que se pide de un cambio hecho dentro del proyecto también está allí. Esta página dice por dónde empezar.

## Lo que ayuda

- **Un defecto:** abre un issue con el comando que ejecutaste, lo que imprimió (`check --json` da los hallazgos como
  datos) y lo que esperabas. Lo que más ayuda es una copia de un proyecto de ejemplo reducida al caso.
- **Una necesidad que el formato no cubre:** abre un issue que la nombre como capacidad, con un caso en un proyecto de
  ejemplo, como piden los [principios](../../AGENTS.md#principles) (en inglés).
- **Una frase que induce a error,** en el README, en `docs/` o en una página: un pull request que la corrija. Un cambio
  en una página que tiene traducciones (el README, una página de `docs/`, esta guía o la política de seguridad) incluye
  sus traducciones, `README.<lang>.md` y las de `docs/<lang>/`, o pide a los mantenedores que se encarguen de ellas.

## Antes de un cambio

- Cómo instalar, ejecutar los tests y comprobar los ejemplos:
  [Cómo ejecutar y probar](../../AGENTS.md#how-to-run-and-test) (en inglés).
- Dónde vive cada parte del código: [Estructura](../../AGENTS.md#layout) (en inglés).
- Lo que debe ser un cambio y lo que se pide de uno hecho dentro del proyecto:
  [Para quienes contribuyen](../../AGENTS.md#for-contributors-people-or-agents) (en inglés).
- Cómo se cierra un ítem de la hoja de ruta de este proyecto: [Cómo se cierra un
  ítem](../../AGENTS.md#how-an-item-closes) (en inglés).
- En qué punto está el trabajo, y qué viene después: [`pages/STANDING.md`](../../pages/STANDING.md) (en inglés).

## Tu propio pull request

- Ejecuta lo que ejecuta el CI y, antes de hacer push,
  `python tools/check_pull_request.py --range upstream/main..HEAD --title "…"`, con `upstream` como el remote de este
  repositorio: el `main` de un fork puede estar atrasado. Lo que ejecuta el CI está en
  [Cómo ejecutar y probar](../../AGENTS.md#how-to-run-and-test) (en inglés).
- El editor web de GitHub firma el commit, pero el asunto que propone, `Update <file>`, debes cambiarlo tú por uno que
  siga la regla.
- Cada ejecución del CI en un pull request de un fork espera a que un mantenedor la apruebe, y un pull request con
  conflicto no ejecuta ninguna comprobación.
- En un cambio que incluye traducciones, cada una la revisa, en su idioma, un agente de IA que no la escribió, y la
  descripción del pull request dice quién revisó cada una y en qué commit. Sin ellas, un mantenedor las pide una sola
  vez; si dices que no puedes aportarlas, o no respondes en 14 días, un mantenedor puede añadirlas a la rama de tu pull
  request y, tras ese silencio, también marcarlo como listo. Deja habilitadas las ediciones de los mantenedores: es la
  casilla de GitHub que permite a quienes tienen acceso de escritura a este repositorio hacer push a la rama del pull
  request, y está disponible en un fork de tu cuenta personal.
