"""The settings controls that need more than the page can do on its own.

A control the web page draws by itself lives in the page script. This package holds the pieces
that need the host or a Qt dialog (what a picker offers is in ``form/choices``):

* ``shortcut_capture`` — recording a shortcut with Qt (Qt glue);
* ``feature_models`` — an AI feature's model choices: one per kind of AI work it declares,
  placed beside the setting that uses it on its form, stored in ``[ai_presets]`` (pure until
  it reads);
* ``note_type_map`` — a setting kept per note type: the rows the page draws, and the merge of a
  save onto the stored table (pure).
* ``item_rules`` — a field's custom item rule checked on real notes before a save, and the
  skeleton a Python one starts from (pure).

Nothing is re-exported, because the Qt glue imports ``aqt`` at load. Import from each module.
"""
