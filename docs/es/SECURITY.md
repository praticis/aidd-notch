<!-- translation of SECURITY.md, git blob 39cbc93efe33479caaff66cd4d315780b00d35b7 -->

# Política de seguridad

> Esta página es una traducción del [original en inglés](../../SECURITY.md); donde los dos difieran, vale el inglés.

## Versiones con soporte

Todavía no hay ninguna versión publicada: solo tiene soporte el último commit de `main`.

## Informar de una vulnerabilidad

Infórmala en privado, mediante el
[informe privado de vulnerabilidades](https://github.com/praticis/aidd-notch/security/advisories/new) de GitHub. No
abras ningún issue, discusión ni pull request público sobre ella.

Di qué ejecutaste, en qué commit, qué pasó y qué esperabas. Lo que más ayuda es un proyecto mínimo que lo muestre.

## Qué cuenta como vulnerabilidad

La herramienta lee los archivos de un proyecto, escribe solo su estado y sus páginas (con su bloqueo y el archivo
temporal de cada escritura), y no ejecuta nada de lo que diga una ficha, según los
[principios](../../AGENTS.md#principles) (en inglés). Lee git, y nunca hace commit, push ni fetch por sí misma; en un
clon parcial, git trae los objetos que la herramienta lee, como dice [Cómo ejecutar y
probar](../../AGENTS.md#how-to-run-and-test) (en inglés). Un informe es bienvenido cuando la herramienta:

- lee fuera de la raíz del proyecto y de los repositorios que declara su `notch.toml`, escribe fuera de la raíz, o
  escribe a través de un enlace;
- ejecuta algo que nombran los datos de un proyecto;
- deja que una página muestre lo que sus datos no dicen.

Lo que hoy se sabe que está mal o que falta se enumera en [Dónde estamos](../../AGENTS.md#where-we-are) (en inglés). Un
informe de uno de esos sigue siendo bienvenido cuando muestra un efecto peor que el que dice la lista.

## Respuesta

En la medida de lo posible: el proyecto tiene un solo mantenedor, y ningún plazo fijo para responder.
