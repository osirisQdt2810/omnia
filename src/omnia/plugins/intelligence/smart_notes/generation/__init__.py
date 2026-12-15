"""Smart Notes generating in Anki: every entry point, and what a run writes onto notes.

* :mod:`.editor` — :class:`EditorGeneration`, the editor's ✨ button and "Generate this field";
* :mod:`.field_menu` — a field's right-click menu in the editor;
* :mod:`.browser` — :class:`GenerateMenu`, the Browser's "Generate Smart Fields…", and the
  resumable job it starts;
* :mod:`.batch` — :class:`BatchGenerator`, the cancellable, counted batch over many notes;
* :mod:`.progress` — where a batch reports how far it has got (a job's bar, or nothing);
* :mod:`.review` — :class:`ReviewTimeEvaluator`, pre-generation for the card on screen;
* :mod:`.edit_refresh` — :class:`ReviewEditRefresher`, the derived fields refreshed after an edit
  while reviewing;
* :mod:`.regen` — :class:`RegenerationService`, the capability published for other plugins;
* :mod:`.records` — what a run writes onto notes (status, provenance marks, locks) and the
  per-note-type rules store.

The names below are resolved lazily (PEP 562, as ``core/system/network`` does): the config model
reads ``records.gen_status`` at load, and importing this package eagerly would run the batch,
the engine and the tools, which import that config, while it is still half-built.

Modules:

- ``editor``: :class:`EditorGeneration`, the ✨ button and "Generate this field".
- ``field_menu``: a field's right-click menu in the editor.
- ``progress``: where a batch reports how far it has got.
- ``review``: :class:`ReviewTimeEvaluator`, pre-generation for the card on screen.
- ``edit_refresh``: :class:`ReviewEditRefresher`, derived fields refreshed after an edit.
"""

from __future__ import annotations

import importlib
from typing import Any

# Public name -> the submodule that defines it.
_EXPORTS: dict[str, str] = {
    "BatchGenerator": "batch",
    "BatchSummary": "batch",
    "flush_pending_writes": "batch",
    "materialize": "batch",
    "note_materializer": "batch",
    "ProgressSurface": "progress",
    "Silent": "progress",
    "REGENERATION_SERVICE": "regen",
    "FieldOutcome": "regen",
    "RegenerationService": "regen",
    "ReviewTimeEvaluator": "review",
    "ReviewEditRefresher": "edit_refresh",
}

__all__ = sorted(_EXPORTS)


def __getattr__(name: str) -> Any:
    # Resolved at access time, not at import time — see the module docstring.
    module_name = _EXPORTS.get(name)
    if module_name is None:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(importlib.import_module(f"{__name__}.{module_name}"), name)


def __dir__() -> list[str]:
    return list(__all__)
