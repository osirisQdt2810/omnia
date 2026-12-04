"""The settings controls that need more than the page can do on its own.

A control the web page draws by itself lives in the page script. This package holds the pieces
that need the host: recording a shortcut with Qt (``shortcut_capture``), and the collection's
decks and note types for the pickers (``collection_choices``, pure until it reads).

Nothing is re-exported: the Qt glue imports ``aqt`` at load. Import from each module.
"""
