"""The settings controls that need more than the page can do on its own.

A control the web page draws by itself lives in the page script. This package holds the pieces
that need the host or a Qt dialog:

* ``shortcut_capture`` — recording a shortcut with Qt (Qt glue);
* ``collection_choices`` — the collection's decks and note types for the pickers (pure until it
  reads);
* ``field_choices`` — what a note-field dropdown offers, a lost field kept and marked (pure);
* ``model_choices`` — this computer's endpoints and Omnia's defaults, for the model fields (pure
  until it reads);
* ``feature_models`` — an AI feature's model choices: one per kind of AI work it declares,
  placed beside the setting that uses it on its form, stored in ``[ai_presets]`` (pure until
  it reads);
* ``note_type_map`` — a setting kept per note type: the rows the page draws, and the merge of a
  save onto the stored table (pure).

Nothing is re-exported, because the Qt glue imports ``aqt`` at load. Import from each module.
"""
