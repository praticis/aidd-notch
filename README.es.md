<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset=".github/assets/logo/signature-dark.svg">
    <img src=".github/assets/logo/signature-light.svg" alt="Logotipo de aidd-notch: la cabeza de un pájaro carpintero, de cresta roja con muescas y pico rojo" height="100">
  </picture>
  <br>
  <a href="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml"><img src="https://github.com/praticis/aidd-notch/actions/workflows/ci.yml/badge.svg?branch=main" alt="Estado del CI de la rama main"></a>
</p>

<p align="center">
  <a href="README.md">English</a> ·
  <a href="README.pt-BR.md">Português (Brasil)</a> ·
  <a href="README.es.md">Español</a> ·
  <a href="README.zh-CN.md">简体中文</a>
</p>

<!-- translation of README.md, git blob b151e6eb76f4acb000f97c1613f5dc3e80a62d4a -->

> Esta página es una traducción del [original en inglés](README.md); donde los dos difieran, vale el inglés.

**aidd-notch guarda el plan de un proyecto como datos.** Los ítems de una hoja de ruta, la ficha de ejecución de cada
ítem y el estado del trabajo viven en archivos TOML; las páginas Markdown que lee una persona se generan a partir de
ellos; y un comando dice en qué punto está el trabajo.

Existe para el trabajo hecho a lo largo de muchas sesiones, por personas y por agentes de IA: el orden del trabajo, el
estado de cada ítem y el siguiente paso tienen que estar en el repositorio, donde quien llega los lee y sigue adelante.

**Situación: fase temprana.** Todavía no hay ninguna versión publicada, y los formatos aún pueden cambiar. Este
proyecto lleva su propia hoja de ruta con la herramienta, en la raíz del repositorio: lo que está hecho, en qué punto
está el trabajo y lo que viene después están en [`pages/STANDING.md`](pages/STANDING.md) (en inglés).

## Contenido

**Referencia**

- [Cómo se ve](docs/es/example.md): un ítem y un paso de una ficha, del proyecto de ejemplo.
- [Las piezas](docs/es/pieces.md): el ítem, la ficha, el estado y las páginas, y quién escribe cada uno.
- [Comandos](docs/es/commands.md): qué hace cada comando, y qué dice su código de salida.
- [El `notch.toml` de un proyecto](docs/es/notch-toml.md): sus carpetas, su idioma, sus etiquetas, sus franjas y sus repositorios.
- [Lo que encuentra `check`](docs/es/check.md): cada tipo de hallazgo, desde la forma de los datos hasta lo que impide una escritura.
- [El estado](docs/es/state.md): lo que escriben `step` y `close`, el bloqueo, y lo que se promete.
- [La carpeta de las páginas](docs/es/pages-folder.md): lo que `render` borra, lo que conserva, y lo que impide una escritura.
- [Lo que puede contener un valor](docs/es/values.md): los límites de un texto, y cómo lo muestra una página.

**Este proyecto**

- La hoja de ruta de este proyecto, llevada por la herramienta, y lo que viene después: [En qué punto está el trabajo](pages/STANDING.md) (en inglés).
- [Contribuir](docs/es/CONTRIBUTING.md): cómo ejecutar los tests, y cómo se incorpora un cambio.
- [Seguridad](docs/es/SECURITY.md): cómo informar de una vulnerabilidad, en privado; nunca en un issue público.
- MIT, para el código y el logotipo: [Licencia](LICENSE) (en inglés).

## Inicio rápido

Requiere Python 3.11 o posterior, y se prueba en Linux con 3.11, 3.12, 3.13, 3.14 y 3.15. Donde `cmarkgfm`, del que
depende, no tiene un paquete ya compilado, como hoy en Python 3.15, `pip` lo compila y necesita un compilador de C.
Todavía no hay ninguna versión publicada, así que instálalo desde un clon (en un Python gestionado externamente, PEP
668, crea y activa un entorno virtual antes de `pip install .`):

```bash
git clone https://github.com/praticis/aidd-notch.git
cd aidd-notch
pip install .
aidd-notch --root examples/shelf status
aidd-notch --root examples/shelf check
```

Y en qué punto está el trabajo:

```console
$ aidd-notch --root examples/shelf status
Done: B1
In progress:
  B2 (2 of 4 steps); next step: 3. Withdraw a book without erasing its history.
Can start: B3 (has a card)
Waiting: B4 ← B2, B3; E1 ← B4; E2 ← E1
Sketches (no `done_when`): B5, E3
No card: B4, E1, E2
```

`examples/shelf` es un proyecto inventado: ocho ítems en dos familias, y tres fichas (una cerrada, una en curso y una
escrita y sin empezar). Su carpeta `pages/` guarda lo que genera `render`. `examples/estante` es su gemelo en español,
con carpetas de otros nombres y sus propias etiquetas, dadas en su `notch.toml`, que además enumera sus franjas y
declara un segundo repositorio; uno de sus ítems se cerró sin ficha, y otro, con un commit de cada repositorio. En un
checkout de este repositorio, `./notch status` ejecuta la herramienta del checkout sobre la hoja de ruta de este
proyecto, sin nada instalado.

## Cómo funciona

1. Un ítem de la hoja de ruta dice qué hacer y cuándo está hecho, o, como boceto, qué le falta para tener un final, en
   `roadmap/<family>.toml`.
2. Su ficha de ejecución dice cómo, paso a paso, cada paso con la prueba que deja, en `cards/<ID>.toml`.
3. `step` marca un paso y `close` cierra el ítem, en `state/<ID>.toml`: solo la herramienta escribe el estado, y una
   persona no hace más que borrar un registro a mano.
4. `render` escribe las páginas Markdown a partir de los datos, y `check` dice lo que no se cumple, desde la forma de los
   datos hasta las páginas.
5. `status` dice qué está hecho, qué está en curso y su siguiente paso, qué puede empezar y qué espera.
