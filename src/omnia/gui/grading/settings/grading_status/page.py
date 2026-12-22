"""Grading Status' Grading order page: the order the graders run in, and the rules (ADR-094).

Drawn in a frame under Grading Status' tab of the Grading settings (``PanePages.under_forms``).
It lists the graders and rules registered now, in the order the grade is decided (top to
bottom: a lower grader that measured replaces the grade above it, ADR-104), in two groups
(graders, then what runs after grading); the learner drags a row, or moves it with ↑/↓. A rule
moved before a grader is allowed, with a warning. The order is kept for every note type, for
one note type, or for one card template of a note type (its scope, picked at the top); a scope
without its own uses its parent's until it is customised, and Reset clears that scope only.

Ops (namespace ``grading_status``):

* ``order`` — ``{noteType, template}`` → the rows, the warnings, the note types (each with its
  templates), the parent the scope inherits from and whether it has an order of its own;
* ``order_set`` — ``{ids, noteType, template}`` → writes the scope's order (``[]``: none of its
  own), as one Undo step, and answers ``{warnings, summary}`` or ``{error}``;
* ``order_copy`` — ``{noteType, template, to: {noteType, template}, replace}`` → copies the
  scope's own order onto another note type or card template, as one Undo step. A target with an
  order of its own answers ``{exists: label}`` and is replaced only when asked again with
  ``replace``.

The default order is the section's ``grader_order``; a note type's own is ``grader_order`` in
its ``note_type_overrides`` entry (ADR-090); a template's own is in ``template_overrides``
(``{note type id: {template name: order}}``, ADR-104). Each is merged onto what is stored: an
entry for a feature that is off now is kept.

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
    choice_menu,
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
_TEMPLATES = "template_overrides"
_EVERY_NOTE_TYPE = Text("every note type", "mọi note type")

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

        return build_order_html(self.payload("", ""), dark=theme_manager.night_mode)

    def ops(self) -> Mapping[str, PageOp]:
        """``order`` and ``order_set``."""
        return {
            "order": lambda data: self.payload(*_scope(data)),
            "order_set": self.save,
            "order_copy": self.copy,
        }

    def shown(self) -> None:
        """Back on screen: a feature may have been switched on or off meanwhile."""
        self._host.eval_js("window.gradingOrder && window.gradingOrder.refresh();")

    # --- what the page draws ------------------------------------------------------------
    def payload(self, note_type: str, template: str = "") -> dict[str, Any]:
        """The order of a scope, as the page draws it.

        The scope is every note type (``note_type`` ``""``), one note type, or one of its card
        templates (``template``). ``parent`` names whose order a scope without its own uses.
        """
        order, own = self._order(note_type, template)
        note_types = self._note_types()
        return {
            "noteType": note_type,
            "template": template if note_type else "",
            "own": own,
            "parent": self._parent(note_type, template, note_types),
            "noteTypes": note_types,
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

    def _order(self, note_type: str, template: str = "") -> tuple[GraderOrder, bool]:
        """The order of a scope, and whether it is the scope's own.

        A template's own over its note type's own over every note type's, as the pipeline
        resolves a card's order.
        """
        order = GraderOrder(self._slots(), self._names())
        if not note_type:
            return order, False
        own = self._own(note_type)
        if own is not None:
            order = order.with_overrides(own)
        if not template:
            return order, own is not None
        template_own = self._template_own(note_type, template)
        if template_own is None:
            return order, False
        return order.with_overrides(template_own), True

    def _own(self, note_type: str) -> Optional[dict[str, Any]]:
        """``note_type``'s own stored order, or None when it has none."""
        overrides = NoteTypeOverrides.of_section(self._repo.raw_section(_PLUGIN_ID))
        if not overrides.has(note_type):
            return None
        value = overrides.values_for(note_type).get(_KEY)
        return dict(value) if isinstance(value, Mapping) else None

    def _template_own(self, note_type: str, template: str) -> Optional[dict[str, Any]]:
        """``template``'s own stored order on ``note_type``, or None when it has none."""
        value = _templates_of(self._repo.raw_section(_PLUGIN_ID), note_type).get(
            template
        )
        return dict(value) if isinstance(value, Mapping) else None

    @staticmethod
    def _parent(
        note_type: str, template: str, note_types: Sequence[Mapping[str, Any]]
    ) -> str:
        """Whose order a scope without its own uses: its note type's, or every note type's."""
        if not note_type:
            return ""
        if not template:
            return tr(_EVERY_NOTE_TYPE)
        return next(
            (str(e["name"]) for e in note_types if e["id"] == note_type), note_type
        )

    @staticmethod
    def _note_types() -> list[dict[str, Any]]:
        """Every note type of the collection, ``{id, name, templates}`` (none when unreadable)."""
        try:
            return [
                {
                    "id": str(ntid),
                    "name": name,
                    "templates": anki_compat.note_type_template_names(name),
                }
                for ntid, name in anki_compat.note_type_id_names()
            ]
        # Broad at this boundary: no collection open, or a profile closing under the window.
        except Exception:
            logger.exception("grading_status: could not read the note types")
            return []

    # --- a change -------------------------------------------------------------------------
    def save(self, data: dict[str, Any]) -> dict[str, Any]:
        """Write the scope's order the page sent (``ids``; ``[]``: none of its own)."""
        ids = [str(i) for i in data.get("ids") or [] if isinstance(i, (str, int))]
        note_type, template = _scope(data)
        order, _own = self._order(note_type, template)
        new = order.moved(ids) if ids else GraderOrder.reset()
        section = self._repo.raw_section(_PLUGIN_ID)
        if template:
            problem = self._write_template(note_type, template, section, new)
        elif note_type:
            problem = self._write_note_type(note_type, section, new)
        else:
            stored = section.get(_KEY)
            kept = dict(stored) if isinstance(stored, Mapping) and new else {}
            problem = self._write({_KEY: {**kept, **new}}, None)
        if problem:
            return problem
        shown, _own = self._order(note_type, template)
        return {
            "warnings": [tr(w) for w in shown.warnings(shown.ids())],
            "summary": (
                t("Grading order saved", "Đã lưu thứ tự chấm")
                if ids
                else t("Grading order reset", "Đã đặt lại thứ tự chấm")
            ),
        }

    def copy(self, data: dict[str, Any]) -> dict[str, Any]:
        """Copy the scope's own order onto the scope ``data["to"]`` names, whole: what it
        stores for graders not registered now (switched off) as well, in place of the
        target's own."""
        note_type, template = _scope(data)
        to = data.get("to")
        target = _scope(to) if isinstance(to, Mapping) else ("", "")
        source_order, own = self._order(note_type, template)
        if not note_type or not own:
            return {
                "error": t(
                    "Customise this order first: there is no order of its own to copy.",
                    "Hãy tùy chỉnh thứ tự này trước: chưa có thứ tự riêng để sao chép.",
                )
            }
        if not target[0] or target == (note_type, template):
            return {
                "error": t(
                    "Pick another note type or card type.",
                    "Hãy chọn note type hoặc loại thẻ khác.",
                )
            }
        name = self._name_of(target[0])
        label = f"{name} › {target[1]}" if target[1] else name  # i18n: keep (names)
        if self._order(*target)[1] and data.get("replace") is not True:
            return {"exists": label}
        stored = {**(self._own(note_type) or {})}
        if template:
            stored.update(self._template_own(note_type, template) or {})
        new = {**stored, **source_order.moved(source_order.ids())}
        section = self._repo.raw_section(_PLUGIN_ID)
        if target[1]:
            problem = self._write_template(
                target[0], target[1], section, new, merge=False
            )
        else:
            problem = self._write_note_type(target[0], section, new, merge=False)
        if problem:
            return problem
        return {
            "copied": label,
            "summary": t(
                "Grading order copied to {name}",
                "Đã sao chép thứ tự chấm sang {name}",
                name=label,
            ),
        }

    def _write_note_type(
        self,
        note_type: str,
        section: Mapping[str, Any],
        new: dict[str, int],
        *,
        merge: bool = True,
    ) -> dict[str, Any]:
        """Write ``note_type``'s own order (``{}``: none), merged onto its stored entry
        (``merge``) or in its place."""
        overrides = NoteTypeOverrides.of_section(section)
        stored = (self._own(note_type) or {}) if new and merge else {}
        values = {_KEY: {**stored, **new}} if new else {}
        name = self._name_of(note_type)
        known = frozenset({_KEY})
        table = overrides.with_entry(note_type, name, values, known=known)
        if not table[note_type]["values"]:
            table = overrides.without(note_type)
        return self._write({OVERRIDES_KEY: table}, {OVERRIDES_KEY: overrides.raw()})

    def _write_template(
        self,
        note_type: str,
        template: str,
        section: Mapping[str, Any],
        new: dict[str, int],
        *,
        merge: bool = True,
    ) -> dict[str, Any]:
        """Write ``template``'s own order on ``note_type`` (``{}``: none), merged onto it
        (``merge``) or in its place."""
        stored = section.get(_TEMPLATES)
        table = {
            str(ntid): dict(templates)
            for ntid, templates in (
                stored if isinstance(stored, Mapping) else {}
            ).items()
            if isinstance(templates, Mapping)
        }
        templates = table.pop(note_type, {})
        if new:
            own = (self._template_own(note_type, template) or {}) if merge else {}
            templates[template] = {**own, **new}
        else:
            templates.pop(template, None)
        if templates:
            table[note_type] = templates
        return self._write({_TEMPLATES: table}, None)

    def _name_of(self, note_type: str) -> str:
        for entry in self._note_types():
            if entry["id"] == note_type:
                return str(entry["name"])
        return note_type


def _scope(data: Mapping[str, Any]) -> tuple[str, str]:
    """``(note type id, template name)`` a message names; ``""`` for what it leaves out."""
    note_type = str(data.get("noteType", "") or "")
    template = str(data.get("template", "") or "") if note_type else ""
    return note_type, template


def _templates_of(section: Mapping[str, Any], note_type: str) -> Mapping[str, Any]:
    """``note_type``'s stored template orders (``{template name: order}``), or ``{}``."""
    stored = section.get(_TEMPLATES)
    templates = stored.get(note_type) if isinstance(stored, Mapping) else None
    return templates if isinstance(templates, Mapping) else {}


def build_order_html(payload: Mapping[str, Any], *, dark: bool) -> str:
    """The page's document: its shell, sheet and script, with ``payload`` baked in."""
    menu_css, menu_js = choice_menu()
    return read_asset(__file__, "web", "order.html").format(
        theme_class="omnia-dark" if dark else "omnia-light",
        hue=feature_style(_PLUGIN_ID, "Grading").hue,
        css=with_tokens(menu_css + "\n" + read_asset(__file__, "web", "order.css")),
        payload=script_safe(json.dumps(payload)),
        js=with_i18n(
            with_sender(menu_js + "\n" + read_asset(__file__, "web", "order.js"))
        ),
    )
