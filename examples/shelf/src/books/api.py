# An example file: the proof of step 2 of B2's card. Step 3 is not done yet.
from books.model import Book

BOOKS = {}


def add(title, author, number):
    if number in BOOKS:
        raise ValueError("a repeated shelf number")
    BOOKS[number] = Book(title, author, number)
    return BOOKS[number]


def list_books():
    return list(BOOKS.values())
