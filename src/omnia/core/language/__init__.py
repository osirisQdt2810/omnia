"""The words Omnia reads and shows (a group of packages, no module of its own).

- ``i18n``: the one interface language and the English/Vietnamese pairs every UI string
  carries;
- ``notes``: the text of notes: field markup and plain words, card templates, which language
  a short text is in, and word forms (on the user-tool surface, ADR-078);
- ``spelling``: which written words are one word: British or American, short or long;
- ``names``: the languages Omnia offers by name, with their codes and labels;
- ``guides``: the guides shipped with the add-on, read without Anki.

The ``__init__`` holds this docstring only: an import here would run on every import below it.
"""
