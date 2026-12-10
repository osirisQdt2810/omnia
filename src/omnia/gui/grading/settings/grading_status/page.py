"""Grading Status' Grading order page: which grader decides, and where the rules run (ADR-094).

Drawn in a frame under Grading Status' tab of the Grading settings (``PanePages.under_forms``).
It lists the graders and rules registered now, in the order the grade is decided, in two
groups (graders, then what runs after grading); the learner drags a row, or moves it with ↑/↓.
A rule moved before a grader is allowed, with a warning. The order is kept for every note type,
or for one note type of its own (picked at the top); Reset puts the default places back.

Ops (namespace ``grading_status``):

* ``order`` — ``{noteType}`` → the rows, the warnings, the note types and whether the one
  picked has an order of its own;
* ``order_set`` — ``{ids, noteType}`` → writes the order (``[]``: the default places), as one
  Undo step, and answers ``{warnings, summary}`` or ``{error}``.

The default order is the section's ``grader_order``; a note type's own is ``grader_order`` in
its ``note_type_overrides`` entry (ADR-090). Both are merged onto what is stored: an entry for a
feature that is off now is kept.

Imports no ``aqt`` at load: the document is string building, and the collection is read through
:mod:`omnia.core.system.anki_compat`, lazily.
"""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping, Sequence
from typing import Any, Optional

from omnia.core.components.config.note_types import (
    OVERRIDES_KEY,
    NoteTypeOverrides,
)
from omnia.core.components.logs import get_logger
from omnia.core.language import i18n
from omnia.core.language.i18n import Text, t, tr
from omnia.core.reviewer.ease_pipeline import GraderSlot, GradeSource
from omnia.core.system import anki_compat
from omnia.gui.shell.kit.assets import (
    read_asset,
    script_safe,
    with_i18n,
    with_sender,
    with_tokens,
)
from omnia.gui.shell.kit.embedded import EmbeddedPage, FrameHost, PageOp
from omnia.gui.shell.settings.categories import feature_style
from omnia.plugins.grading.settings.grading_status.ordering import GraderOrder

logger = get_logger("grading_status")

_PLUGIN_ID = "grading_status"
_KEY = "grader_order"

#: What a grader's row says it measures, by source.
_MEASURES = {
    GradeSource.TYPED: Text("typed answers", "câu trả lời gõ"),
    GradeSource.CHOICE: Text("choices and quizzes", "lựa chọn và bài kiểm tra"),
    GradeSource.SPOKEN: Text(
        "spoken answers, on any card", "câu trả lời nói, ở mọi thẻ"
    ),
}

#: Writes the values into Grading Status' section, remembering what they replace for Undo:
#: ``(values, before) -> {} | {"error": …}``; ``before`` None: the values' own keys as stored.
Write = Callable[[Mapping[str, Any], Optional[Mapping[str, Any]]], dict[str, Any]]


class GradingOrderPage(EmbeddedPage):
    """The Grading order page, under Grading Status' settings.

    Args:
        repo: The ``ConfigRepository`` (Grading Status' section is read per call).
        host: Where the page is drawn.
        slots: The pipeline's order now (``PluginManager.grader_order``).
        names: Plugin id -> display name.
        write: How a change is written and re-applied (see :data:`Write`).
    """

    def __init__(
        self,
        repo: Any,
        host: FrameHost,
        *,
        slots: Callable[[], Sequence[GraderSlot]],
        names: Callable[[], Mapping[str, str]],
        write: Write,
    ) -> None:
        self._repo = repo
        self._host = host
        self._slots = slots
        self._names = names
        self._write = write

    def html(self) -> str:
        """The page, in Omnia's language and Anki's theme."""
        from aqt.theme import theme_manager

        return build_order_html(self.payload(""), dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """``order`` and ``order_set``."""
        return {
            "order": lambda data: self.payload(str(data.get("noteType", "") or "")),
            "order_set": self.save,
        }

    def shown(self) -> None:
        """Back on screen: a feature may have been switched on or off meanwhile."""
        self._host.eval_js("window.gradingOrder && window.gradingOrder.refresh();")

    # --- what the page draws ------------------------------------------------------------
    def payload(self, note_type: str) -> dict[str, Any]:
        """The order of every note type (``""``) or of one, as the page draws it."""
        order, own = self._order(note_type)
        return {
            "noteType": note_type,
            "own": own,
            "noteTypes": self._note_types(),
            "rows": [
                {
                    "id": row.plugin_id,
                    "name": row.name,
                    "rule": row.rule,
                    "measures": i18n.join(
                        ", ", [_MEASURES[GradeSource(m)] for m in row.measures]
                    ),
                    "moved": row.priority != row.default_priority,
                }
                for row in order.rows()
            ],
            "warnings": [tr(w) for w in order.warnings(order.ids())],
        }

    def _order(self, note_type: str) -> tuple[GraderOrder, bool]:
        """The order on ``note_type`` (``""``: every note type), and whether it is its own."""
        order = GraderOrder(self._slots(), self._names())
        if not note_type:
            return order, False
        own = self._own(note_type)
        return (order.with_overrides(own), True) if own is not None else (order, False)

    def _own(self, note_type: str) -> Optional[dict[str, Any]]:
        """``note_type``'s own stored order, or None when it has none."""
        overrides = NoteTypeOverrides.of_section(self._repo.raw_section(_PLUGIN_ID))
        if not overrides.has(note_type):
            return None
        value = overrides.values_for(note_type).get(_KEY)
        return dict(value) if isinstance(value, Mapping) else None

    @staticmethod
    def _note_types() -> list[dict[str, str]]:
        """Every note type of the collection, ``{id, name}`` (none when it cannot be read)."""
        try:
            pairs = anki_compat.note_type_id_names()
        # Broad at this boundary: no collection open, or a profile closing under the window.
        except Exception:
            logger.exception("grading_status: could not read the note types")
            return []
        return [{"id": str(ntid), "name": name} for ntid, name in pairs]

    # --- a change -------------------------------------------------------------------------
    def save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Write the order the page sent (``ids``; ``[]``: the default places back)."""
        ids = [str(i) for i in data.get("ids") or [] if isinstance(i, (str, int))]
        note_type = str(data.get("noteType", "") or "")
        order, _own = self._order(note_type)
        new = order.moved(ids) if ids else GraderOrder.reset()
        section = self._repo.raw_section(_PLUGIN_ID)
        if note_type:
            problem = self._write_note_type(note_type, section, new)
        else:
            stored = section.get(_KEY)
            kept = dict(stored) if isinstance(stored, Mapping) and new else {}
            problem = self._write({_KEY: {**kept, **new}}, None)
        if problem:
            return problem
        shown, _own = self._order(note_type)
        return {
            "warnings": [tr(w) for w in shown.warnings(shown.ids())],
            "summary": (
                t("Grading order saved", "Đã lưu thứ tự chấm")
                if ids
                else t("Grading order reset", "Đã đặt lại thứ tự chấm")
            ),
        }

    def _write_note_type(
        self, note_type: str, section: Mapping[str, Any], new: dict[str, int]
    ) -> dict[str, Any]:
        """Write ``note_type``'s own order (``{}``: none), merged onto its stored entry."""
        overrides = NoteTypeOverrides.of_section(section)
        stored = (self._own(note_type) or {}) if new else {}
        values = {_KEY: {**stored, **new}} if new else {}
        name = self._name_of(note_type)
        known = frozenset({_KEY})
        table = overrides.with_entry(note_type, name, values, known=known)
        if not table[note_type]["values"]:
            table = overrides.without(note_type)
        return self._write({OVERRIDES_KEY: table}, {OVERRIDES_KEY: overrides.raw()})

    def _name_of(self, note_type: str) -> str:
        for entry in self._note_types():
            if entry["id"] == note_type:
                return entry["name"]
        return note_type


def build_order_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in."""
    return read_asset(__file__, "web", "order.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style(_PLUGIN_ID, "Grading").hue,
        css=with_tokens(read_asset(__file__, "web", "order.css")),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(with_sender(read_asset(__file__, "web", "order.js"))),
    )
