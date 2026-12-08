"""What an omnia-infer 0.7 server answers about itself, read for a page (pure, no I/O).

* ``capabilities`` — :class:`ServerCapabilities`, an endpoint's modes, its prepared models per
  kind and mode, and whether the asking key may pick (the Keys card and the model pickers);
* ``selection`` — :class:`ServedSelection`, what the server serves now, each model with its mode;
* ``job`` — :class:`JobStatus`, a pick, prepare or remove job as a page follows it;
* ``reasons`` — :func:`reason_text`, :func:`refusal_text` and :func:`weights_text`, Omnia's
  words for every code;
* ``library`` — :class:`ModelLibraryView`, the Native runtimes model list of this computer;
* ``library_row`` — :class:`LibraryRow`, one model of that list;
* ``model_family`` — :class:`ModelFamily`, the sizes of one family, drawn as one card.

Every reading takes the vendored ``omnia_infer.client``'s typed answers; no engine name is read
or shown (D6). Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

from omnia.core.system.native_runtimes.omnia_infer.report.capabilities import (
    KINDS,
    MODES,
    CatalogModel,
    ModeSupport,
    ServerCapabilities,
)
from omnia.core.system.native_runtimes.omnia_infer.report.job import JobStatus
from omnia.core.system.native_runtimes.omnia_infer.report.library import (
    GROUPS,
    PAGES,
    LibraryFilter,
    ModelLibraryView,
)
from omnia.core.system.native_runtimes.omnia_infer.report.library_row import LibraryRow
from omnia.core.system.native_runtimes.omnia_infer.report.model_family import (
    ModelFamily,
)
from omnia.core.system.native_runtimes.omnia_infer.report.reasons import (
    reason_text,
    refusal_text,
    size_text,
    weights_text,
)
from omnia.core.system.native_runtimes.omnia_infer.report.selection import (
    SELECTED_KINDS,
    ServedModel,
    ServedSelection,
)

__all__ = [
    "GROUPS",
    "KINDS",
    "MODES",
    "PAGES",
    "SELECTED_KINDS",
    "CatalogModel",
    "JobStatus",
    "LibraryFilter",
    "LibraryRow",
    "ModeSupport",
    "ModelFamily",
    "ModelLibraryView",
    "ServedModel",
    "ServedSelection",
    "ServerCapabilities",
    "reason_text",
    "refusal_text",
    "size_text",
    "weights_text",
]
