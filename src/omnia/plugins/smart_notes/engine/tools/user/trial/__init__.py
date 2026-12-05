"""The Try-it harness the authoring dialog runs a candidate tool through, before it is saved.

- ``tester``: the Try-it form's inputs (:func:`declared_inputs`), :class:`UserToolTester` and
  :class:`ReviewGate`, which only lets through the exact source that was run.
- ``media_sample``: the media file a run uses, staged outside the collection.

Pure: no ``aqt``/``anki`` import. :mod:`omnia.plugins.smart_notes.engine.tools` re-exports what
callers use from here.
"""
