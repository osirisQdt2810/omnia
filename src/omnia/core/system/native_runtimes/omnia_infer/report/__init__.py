"""What an omnia-infer 0.8 server answers about itself, read for a page (pure, no I/O).

* ``capabilities`` — :class:`ServerCapabilities`, an endpoint's modes, its supported models per
  kind and mode (installed or not, loaded or not), and whether the asking key may install and
  remove (the Keys card and the model pickers);
* ``job`` — :class:`JobStatus`, an install, prepare or remove job as a page follows it;
* ``reasons`` — :func:`reason_text`, :func:`refusal_text`, :func:`not_installed_text`,
  :func:`weights_text`, :func:`prepare_text` and :func:`speed_text`, Omnia's words for every
  code;
* ``library`` — :class:`ModelLibraryView`, the Local models model list of this computer;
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
    not_installed_text,
    reason_text,
    refusal_text,
    size_text,
    weights_text,
)

__all__ = [
    "GROUPS",
    "KINDS",
    "MODES",
    "PAGES",
    "CatalogModel",
    "JobStatus",
    "LibraryFilter",
    "LibraryRow",
    "ModeSupport",
    "ModelFamily",
    "ModelLibraryView",
    "ServerCapabilities",
    "not_installed_text",
    "reason_text",
    "refusal_text",
    "size_text",
    "weights_text",
]
