"""The settings page's preview: how one sample note's card is asked, in every form.

No ``aqt``/``anki``: the collection is read, and a card's front rendered, through
:class:`~.inspector.NoteTypeInspector`. The forms (choice, cue, a spoken answer's prompt) come
from the reviewer's own :class:`~omnia.plugins.reviewing.word_mastery.overlay.builder.OverlayBuilder`;
the front at the type level is rendered from the template copy the reviewer would draw, as
written and once per front pair, each a whole static document
(:class:`~omnia.plugins.reviewing.word_mastery.rendering.StaticFront`).
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Any

from omnia.core.language.i18n import t
from omnia.core.language.notes.text import strip_markup
from omnia.gui.reviewing.word_mastery.inspector import NoteTypeInspector
from omnia.plugins.reviewing.word_mastery.overlay.builder import OverlayBuilder
from omnia.plugins.reviewing.word_mastery.quiz import ScopedPool
from omnia.plugins.reviewing.word_mastery.rendering import StaticFront
from omnia.plugins.reviewing.word_mastery.stages.forms import AnswerForm, ShowPlan
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec


class SamplePreview:
    """Builds the preview of one sample note's card of a card template.

    Args:
        inspector: Reads the note type's sample notes and renders their cards.
    """

    def __init__(self, inspector: NoteTypeInspector) -> None:
        self._inspector = inspector

    def of(self, name: str, spec: TemplateSpec, index: int) -> dict[str, Any]:
        """Sample note ``index`` of note type ``name``, its card of ``spec`` asked every way.

        Returns:
            ``{}`` for a sample note there is not. Else :meth:`OverlayBuilder.preview`'s forms
            and, for a template that asks, ``fronts``: the card's front at the type level as
            the reviewer renders it, one tab each: ``type`` (as written, with its typing box),
            then ``swap:<i>`` per front pair (``target``: the field it asks from; ``filled``:
            this note fills it, else the front stays as written). ``fronts`` is empty when the
            note has no card of the template.
        """
        notes = self._inspector.sample_notes(name)
        if not 0 <= index < len(notes):
            return {}
        answer, group, distinct = spec.pool_fields()
        shown = [self._plain(note) for note in notes]
        pool = ScopedPool(
            (n.get(answer, ""), n.get(group, ""), n.get(distinct, "")) for n in shown
        )
        out = OverlayBuilder().preview(spec, shown[index], f"preview:{index}", pool)
        if out.get("asks"):
            out["fronts"] = self._fronts(name, index, spec, notes[index])
        return out

    def _fronts(
        self, name: str, index: int, spec: TemplateSpec, note: Mapping[str, str]
    ) -> list[dict[str, Any]]:
        """The fronts at the type level: as written, then one per front pair."""
        plain = ShowPlan(0, 0, spec, AnswerForm.TYPE)
        tabs = [("type", "", True, plain)] + [
            (
                f"swap:{i}",
                pair.target,
                bool(str(note.get(pair.target, "") or "").strip()),
                replace(plain, front_swap=pair),
            )
            for i, pair in enumerate(spec.front_swaps)
        ]
        rendered = self._inspector.fronts(
            name, index, spec.name, [plan for *_tab, plan in tabs]
        )
        if len(rendered) != len(tabs):
            return []
        static = StaticFront(t("Type the answer", "Gõ câu trả lời"))
        return [
            {
                "tab": tab,
                "target": target,
                "filled": filled,
                "html": static.document(question, css),
            }
            for (tab, target, filled, _plan), (question, css) in zip(
                tabs, rendered, strict=True
            )
        ]

    @staticmethod
    def _plain(note: Mapping[str, str]) -> dict[str, str]:
        """A note's fields as plain text."""
        return {k: strip_markup(v or "").strip() for k, v in note.items()}
