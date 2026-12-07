"""The tools Smart Notes runs, and the machinery around the user's own.

* :mod:`.ai` — ``ai``, the provider-backed default tool;
* :mod:`.cloze` and :mod:`.cloze_audio` — ``cloze`` and ``cloze_audio``;
* :mod:`.user` — the user's own tools: their store, loader, import guard and test harness;
* :mod:`.imports` — rewriting user tools written against the old module paths (ADR-078).

Each shipped tool registers itself with ``@register_tool`` when its module is imported.
:mod:`omnia.plugins.intelligence.smart_notes.engine.tools` imports them, in that order (the
registry's order is pinned by the architecture guard), so this package imports nothing itself.
On the user-tool surface (ADR-078): a tool may import from here, as it could from the old
``engine.tools`` packages.
"""
