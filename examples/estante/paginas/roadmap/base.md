# Base: el catálogo y el préstamo

> Lo que debe existir para que un libro salga con un lector y vuelva.
>
> Página generada a partir de `hoja-de-ruta/base.toml`, las fichas y el estado. No la edites: cambia el TOML y ejecuta `render`.

- [x] B1 El repositorio con pruebas e integración continua
  - **Hecho cuando:**
    1. `ci/pipeline.yml` corre las pruebas en cada push
    2. una prueba de ejemplo pasa
  - **Verificado por:** cualquiera
  - **Depende de:** nada
  - **Resultado:** `ci/pipeline.yml` y la carpeta `src/`
  - **Estado:** hecho el 2026-11-18 ([ficha](../cards/B1.md))
- [ ] B2 El catálogo de libros: agregar, listar y retirar
  - **Hecho cuando:**
    1. un libro se agrega con un título, un autor y un número de estante, y el número no se repite
    2. la lista de libros dice, de cada uno, si está en el estante o prestado
    3. retirar un libro lo saca de la lista sin borrar su historia
  - **Verificado por:** cualquiera
  - **Depende de:** B1
  - **Qué no hacer:** guardar la portada del libro: las imágenes vienen después
  - **Estado:** en curso, pasos: 2 de 4 ([ficha](../cards/B2.md))
- [ ] B3 El registro de lectores, con un documento por lector
  - **Hecho cuando:**
    1. un lector se agrega con un nombre y un documento, y el mismo documento no entra dos veces
  - **Verificado por:** el autor (quién puede registrarse es una regla de la biblioteca, y solo el autor la conoce)
  - **Depende de:** B1
  - **Estado:** en curso, pasos: 3 de 3 ([ficha](../cards/B3.md))
- [ ] B4 Préstamo y devolución: un libro sale con un lector y vuelve
  - **Hecho cuando:**
    1. un libro que está en el estante sale con un lector registrado, con la fecha en que debe volver
    2. un libro prestado no sale de nuevo antes de volver
    3. la devolución pone el libro en el estante y cierra el préstamo
  - **Verificado por:** cualquiera
  - **Depende de:** B2, B3
  - **Qué no hacer:** calcular una multa o avisar de un atraso: eso es de E3
  - **Nota:** hasta que este ítem esté hecho, el mostrador presta con papeletas
  - **Estado:** espera a B2, B3 (sin ficha)
- [ ] B5 Buscar por título y por autor
  - **Boceto:**
    - no está decidido si la búsqueda perdona un error de tipeo, ni qué mide que encontró el libro correcto
  - **Primer paso:** diez búsquedas reales desde el mostrador, cada una con el libro que debería encontrar
  - **Verificado por:** cualquiera
  - **Depende de:** B2
  - **Estado:** un boceto: aún no tiene fin
- [ ] B6 Las etiquetas de los estantes, impresas
  - **Hecho cuando:**
    1. cada estante tiene una etiqueta con su número y su tema
  - **Verificado por:** cualquiera
  - **Depende de:** B1
  - **Estado:** puede empezar ([ficha](../cards/B6.md))
- [ ] B7 El horario de la biblioteca en el sitio
  - **Hecho cuando:**
    1. el sitio muestra el horario de la semana
  - **Verificado por:** cualquiera
  - **Depende de:** B1
  - **Estado:** puede empezar (sin ficha)
- [x] C-1 El cartel de la entrada, con el horario
  - **Hecho cuando:**
    1. el cartel está en la puerta
  - **Verificado por:** cualquiera
  - **Depende de:** B1
  - **Franja:** `mostrador`
  - **Estado:** hecho el 2026-11-20 (sin ficha; commits: `estante@5b1e7d0`)
- [x] E4-2 El catálogo en el sitio
  - **Hecho cuando:**
    1. el sitio muestra la lista de libros
  - **Verificado por:** cualquiera
  - **Depende de:** B1
  - **Franja:** `sitio`
  - **Estado:** hecho el 2026-11-22 ([ficha](../cards/E4-2.md))
