"""What an omnia-infer server reports about itself, read tolerantly (pure, no I/O).

* :mod:`.capabilities` — :class:`ServerCapabilities`, the machine's CPU/GPU modes, the models
  of each kind per mode, and whether the asking key may change them (``GET /capabilities``);
* :mod:`.setup_job` — :class:`SetupJobStatus`, a setup job as the Keys card polls it
  (``GET /setup``), and :func:`setup_error_text`, the words for every setup error code;
* :mod:`.selection` — :class:`ServedSelection`, what the server serves now, each model with the
  mode it runs in (one mode for all before 0.5).

Every reading ignores a key a newer omnia-infer adds and reads a missing one as absent, so an
unexpected report never breaks a row. Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.runtime.omnia_infer.report.capabilities import (
    KINDS,
    MODES,
    ModeSupport,
    RecommendedModel,
    ServerCapabilities,
    SetupControl,
    reason_text,
)
from omnia.core.runtime.omnia_infer.report.selection import (
    SELECTED_KINDS,
    ServedModel,
    ServedSelection,
)
from omnia.core.runtime.omnia_infer.report.setup_job import (
    SetupJobStatus,
    setup_error_text,
)

__all__ = [
    "KINDS",
    "MODES",
    "SELECTED_KINDS",
    "ModeSupport",
    "RecommendedModel",
    "ServedModel",
    "ServedSelection",
    "ServerCapabilities",
    "SetupControl",
    "SetupJobStatus",
    "reason_text",
    "setup_error_text",
]
