"""The models Smart Notes' fields pin, read and cleared without the collection (pure).

* :mod:`.pins` — :class:`ModelPins`, every field that pins a provider's model, and the
  settings with one such pin cleared (a model removed from its endpoint).
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.engine.models.pins import ModelPins

__all__ = ["ModelPins"]
