"""Guide pictures as files: how they are encoded and the size budget they keep (pure, stdlib).

- ``png``: :class:`PngEncoder`, a screenshot as the smallest plain PNG, the same bytes for the
  same pixels.
- ``budget``: :class:`ImageBudget` (the per-picture and total ceilings) and :class:`PngHeader`.
"""

from __future__ import annotations

from scripts.dev.guide_shots.image.budget import PNG_SIGNATURE, ImageBudget, PngHeader
from scripts.dev.guide_shots.image.png import PngEncoder

__all__ = ["PNG_SIGNATURE", "ImageBudget", "PngEncoder", "PngHeader"]
