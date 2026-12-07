"""Anki and the machine underneath (a group of packages, no module of its own).

- ``anki_compat``: the shims over Anki's API, one place for every version difference;
- ``concurrency``: batch dispatch, its pool, and named job progress;
- ``network``: HTTP (``transport``), WebSocket, pinned downloads and the provider bound;
- ``native_runtimes``: software Omnia installs and runs outside Anki's Python.

The lowest layer: it knows nothing of what a card means or which model answers. The
``__init__`` holds this docstring only: an import here would run on every import below it.
"""
