"""Anki glue for smart-notes: batch, editor button, field menu, and review-time generation.

Re-exports the integration public surface so the plugin imports from
``smart_notes.integration`` rather than its submodules. These modules MAY import ``aqt``/
``anki`` (directly or lazily) — they are the impure glue around the pure ``engine``.

* :mod:`.editing` — where a note is edited: the editor's ✨ button, a field's menu;
* :mod:`.generation` — batches, review time, a field edited in review, regeneration on request;
* :mod:`.external` — the clippers, their installer, and the notes they push in;
* :mod:`.store` — the per-note-type rules, kept in the collection;
* :mod:`.notes` — small per-note helpers shared by the background writers.
"""

from __future__ import annotations

from omnia.plugins.smart_notes.integration.editing.editor import (
    add_generate_button,
    set_button_enabled,
)
from omnia.plugins.smart_notes.integration.editing.field_menu import (
    build_field_menu,
    single_field_config,
)
from omnia.plugins.smart_notes.integration.external.gateway import IntegrationGateway
from omnia.plugins.smart_notes.integration.external.integrations import (
    AUTOGEN_TAG,
    INTEGRATIONS,
    Integration,
    integration_for_tags,
)
from omnia.plugins.smart_notes.integration.generation.batch import (
    BatchGenerator,
    BatchSummary,
    materialize,
    note_materializer,
)
from omnia.plugins.smart_notes.integration.generation.review import ReviewTimeEvaluator
from omnia.plugins.smart_notes.integration.generation.review_edit import (
    ReviewEditRefresher,
)
from omnia.plugins.smart_notes.integration.store import SmartNotesStore

__all__ = [
    "AUTOGEN_TAG",
    "INTEGRATIONS",
    "BatchGenerator",
    "BatchSummary",
    "Integration",
    "IntegrationGateway",
    "ReviewEditRefresher",
    "ReviewTimeEvaluator",
    "SmartNotesStore",
    "add_generate_button",
    "build_field_menu",
    "integration_for_tags",
    "materialize",
    "note_materializer",
    "set_button_enabled",
    "single_field_config",
]
