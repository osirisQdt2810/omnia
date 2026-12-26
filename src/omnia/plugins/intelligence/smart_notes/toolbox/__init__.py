"""The tools Smart Notes runs, and the machinery around the user's own.

* :mod:`.ai` — ``ai``, the provider-backed default tool;
* :mod:`.cloze` and :mod:`.cloze_audio` — ``cloze`` and ``cloze_audio``;
* :mod:`.picture_text` — ``picture_text``, the words read off another field's pictures;
* :mod:`.contributed` — the tools another plugin publishes, run like Smart Notes' own;
* :mod:`.user` — the user's own tools: their store, loader, import guard and test harness.

Every tool is one subpackage here, its ``__init__`` exporting the class; the contract they
implement, the registry and the pipeline are :mod:`omnia.plugins.intelligence.smart_notes.engine.tools`.
Each shipped tool registers itself with ``@register_tool`` when its package is imported.
:mod:`omnia.plugins.intelligence.smart_notes.engine.tools` imports them, in that order (the
registry's order is pinned by the architecture guard), so this package imports nothing itself.
On the user-tool surface (ADR-078): a tool may import from here, as it could from the old
``engine.tools`` packages.
"""
