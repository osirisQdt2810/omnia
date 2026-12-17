"""The building blocks every Omnia window shares: assets, the web dialog, widgets, the note type
picker, the embedded pages, and the shared scripts and sheets in ``web/``.

Modules:

- ``assets``: Tiny loader for GUI asset files that ship next to a module.
- ``deck_creator``: What a deck picker's Add deck… asks Python for: the deck made, or why not.
- ``note_type_picker``: A search-and-add picker for note types, shared by every settings dialog
  that scopes by them.
- ``note_type_selection``: Which note types a settings dialog has chosen, and which it can still
  offer — Qt-free.
- ``web_dialog``: A reusable webview-hosting dialog seam.
- ``widgets``: Small Qt helpers shared by more than one Omnia dialog.
"""
