# The architecture of Shelf

This file is written by hand: it is a document of the project, which the cards tell to read.
A card keeps the mark of the text it told to read; when the text changes, the card is flagged as stale.

- The code lives in `src/`, one folder per subject: `src/books/`, `src/readers/`, `src/loans/`.
- Each subject has a `model.py` (the data), an `api.py` (what can be asked) and its tests beside them.
- Nothing is deleted from the database: what leaves the shelf gets a date of withdrawal.
