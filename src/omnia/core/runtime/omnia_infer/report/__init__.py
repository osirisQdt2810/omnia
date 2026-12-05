"""What an omnia-infer server reports about itself, read tolerantly (pure, no I/O).

* :mod:`.capabilities` — :class:`ServerCapabilities`, the machine's CPU/GPU modes, the models
  of each kind per mode, and whether the asking key may change them (``GET /capabilities``);

Every reading ignores a key a newer omnia-infer adds and reads a missing one as absent, so an
unexpected report never breaks a row. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_infer.report.capabilities import (
    MODES,
    ModeSupport,
    RecommendedModel,
    ServerCapabilities,
)

__all__ = ["MODES", "ModeSupport", "RecommendedModel", "ServerCapabilities"]
