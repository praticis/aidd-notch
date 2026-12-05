# Entrega: instalar y publicar

> Página generada a partir de `hoja-de-ruta/entrega.toml`, las fichas y el estado. No la edites: cambia el TOML y ejecuta `render`.

- [ ] E1 Instalar Estante con un solo comando
  - **Hecho cuando:**
    1. en una máquina limpia, `./instalar.sh` deja a Estante respondiendo en `localhost:8080`, y otra vez no borra datos
  - **Verificado por:** el autor (la prueba corre en una máquina del autor, que ningún job de CI tiene)
  - **Depende de:** B4
  - **Qué no hacer:** pedir la contraseña de un administrador: Estante corre bajo la cuenta de quien lo instala
  - **Estado:** espera a B4 (sin ficha)
- [ ] E2 La primera versión publicada, `v0.1.0`
  - **Hecho cuando:**
    1. la etiqueta `v0.1.0` está en el commit donde se ensayó la instalación
    2. `CHANGELOG.md` dice lo que la versión trae y lo que todavía no trae
  - **Verificado por:** el autor (la etiqueta es del autor)
  - **Depende de:** E1
  - **Estado:** espera a E1 (sin ficha)
- [ ] E3 Un aviso de atraso, por correo
  - **Boceto:**
    - no se sabe si la biblioteca tiene el correo de los lectores
    - ni quién responde cuando un lector se queja del aviso
  - **Primer paso:** preguntar en el mostrador cuántos lectores dejaron un correo en el registro de papel
  - **Verificado por:** el autor (la respuesta depende de una charla con la biblioteca)
  - **Depende de:** B4
  - **Estado:** un boceto: aún no tiene fin
