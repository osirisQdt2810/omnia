"""The tools Omnia ships: ``ai`` (the provider-backed default), ``cloze`` and ``cloze_audio``.

Each module registers its tool with ``@register_tool`` when it is imported. They are imported by
:mod:`omnia.plugins.smart_notes.engine.tools`, in that order (the registry's order is pinned by
the architecture guard), so this package imports nothing itself.
"""
