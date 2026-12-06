# An example file: the proof of step 2 of B2's card. Step 3 is not done yet.
from libros.modelo import Libro

LIBROS = {}


def agregar(titulo, autor, numero):
    if numero in LIBROS:
        raise ValueError(numero)
    LIBROS[numero] = Libro(titulo, autor, numero)


def listar_libros():
    return list(LIBROS.values())
