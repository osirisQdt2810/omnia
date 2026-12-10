"""Renders the reviewer's card from an in-memory copy of its template (ADR-091).

Anki renders a card once per showing and fires ``card_did_render`` with the output; the card
caches that output object, and the reviewer reads both sides from it. :class:`CardRenderer`
hooks there: for the card the REVIEWER shows (never the Previewer, Card Layout or the Browser),
it rewrites the template in memory (:mod:`.rewrite`) as the card's :class:`~..stages.forms.ShowPlan`
says, renders that copy with Anki's card-layout renderer, and copies the result into the output
in place. The stored note type is never written, so mobile, AnkiWeb and every other screen show
the template as written.

* a front swap: the front asks from the pair's other field, the answer hidden in it;
* a card that asks to type its answer and has no box for it: a ``{{type:…}}`` box is added;
* a back audio swap: the back plays the pair's other audio.

The settings page's preview renders a sample note's front through the same path
(:meth:`CardRenderer.front`), on a plan it makes up, so what it shows is what the reviewer would.

Imports Anki only through :mod:`omnia.core.system.anki_compat`. Any failure is logged and the
card shows as Anki rendered it.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.field_kind import FieldKind
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import (
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import ShowPlan

logger = get_logger()

_OUTPUT_FIELDS = ("question_text", "answer_text", "question_av_tags", "answer_av_tags")


class CardRenderer:
    """Swaps the reviewer card's rendered output for one made from its template's copy.

    Args:
        plan_for: The plan of a card's showing; None for a card Memory Stages leaves alone.
        rewriter: Rewrites the template (injected in tests).
        mask: Hides the answer in a swapped-in field (injected in tests).
    """

    def __init__(
        self,
        plan_for: Callable[[Any], Optional[ShowPlan]],
        rewriter: Optional[TemplateRewriter] = None,
        mask: Optional[AnswerMask] = None,
    ) -> None:
        self._plan_for = plan_for
        self._rewriter = rewriter or TemplateRewriter()
        self._mask = mask or AnswerMask()
        # Set while this renderer renders: its own render fires the hook again.
        self._busy = False
        # The answer hidden by ``omnia_mask`` during this renderer's render.
        self._answer: Optional[AnswerText] = None
        self._installed = False

    def install(self) -> None:
        """Hook Anki's renders."""
        anki_compat.subscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.subscribe_anki_hook("field_filter", self._on_filter)
        self._installed = True

    def remove(self) -> None:
        """Unhook (a card on screen keeps its copy until it is shown again)."""
        anki_compat.unsubscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.unsubscribe_anki_hook("field_filter", self._on_filter)
        self._installed = False

    def front(self, card: Any, plan: ShowPlan) -> tuple[str, str]:
        """``card``'s question as the reviewer draws it for ``plan``, and its note type's CSS.

        Rendered from the template copy, never stored, with the answer hidden in a swapped-in
        field even while this renderer is not installed (its mask filter is hooked for the
        render). ``("", "")`` for a card with no front template.
        """
        qfmt, afmt = anki_compat.card_template_sources(card)
        if not qfmt:
            return "", ""
        fields = anki_compat.card_note_fields(card)
        question, answer, _boxed = self.rewrite(plan, qfmt, afmt, fields)
        hooked = not self._installed
        if hooked:
            anki_compat.subscribe_anki_hook("field_filter", self._on_filter)
        self._busy = True
        self._answer = self._answer_of(plan, fields)
        try:
            out = anki_compat.render_card_with(card, question, answer)
        finally:
            self._busy = False
            self._answer = None
            if hooked:
                anki_compat.unsubscribe_anki_hook("field_filter", self._on_filter)
        return str(out.question_text), str(getattr(out, "css", "") or "")

    def _on_render(self, output: Any, ctx: Any) -> None:
        if self._busy:
            return
        try:
            card = ctx.card()
            if not anki_compat.reviewer_shows(card):
                return
            plan = self._plan_for(card)
            if plan is not None:
                self._render(card, output, plan)
        # Broad at this hook: a failure must cost the rewrite, never the card.
        except Exception:
            logger.exception("word_mastery: could not render the card's template copy")

    def _on_filter(self, text: str, field_name: str, filter_name: str, ctx: Any) -> str:
        if filter_name != MASK_FILTER or self._answer is None:
            return text
        return self._mask.apply(text, self._answer)

    def _render(self, card: Any, output: Any, plan: ShowPlan) -> None:
        qfmt, afmt = anki_compat.card_template_sources(card)
        if not qfmt:
            return
        fields = anki_compat.card_note_fields(card)
        question, answer, boxed = self.rewrite(plan, qfmt, afmt, fields)
        if (question, answer) == (qfmt, afmt):
            return
        spec = plan.spec
        self._busy = True
        self._answer = self._answer_of(plan, fields)
        try:
            out = anki_compat.render_card_with(card, question, answer)
            if boxed and "[[type:" not in str(out.answer_text):
                # A back without {{FrontSide}}: the comparison needs a box of its own.
                answer = self._rewriter.add_type_box(answer, spec.answer_field)
                out = anki_compat.render_card_with(card, question, answer)
        finally:
            self._busy = False
            self._answer = None
        for name in _OUTPUT_FIELDS:
            setattr(output, name, getattr(out, name))

    @staticmethod
    def _answer_of(plan: ShowPlan, fields: dict[str, str]) -> AnswerText:
        """The answer ``omnia_mask`` hides: the plan's answer field, as plain text."""
        return AnswerText(strip_markup(fields.get(plan.spec.answer_field, "") or ""))

    def rewrite(
        self, plan: ShowPlan, qfmt: str, afmt: str, fields: dict[str, str]
    ) -> tuple[str, str, bool]:
        """The template copy for ``plan``: front, back, and whether a box was added."""
        spec = plan.spec
        names = list(fields)
        kinds = {name: FieldKind.of(value) for name, value in fields.items()}
        question, answer, boxed = qfmt, afmt, False
        if plan.front_swap is not None:
            pair = plan.front_swap
            swap = FieldSwap.companions(
                names, pair.source, pair.target, kinds=kinds, mask=spec.swap_mask
            ).held_by(fields)
            question = self._rewriter.swap(question, swap)
        if spec.asks and not spec.spoken:
            boxed = not self._rewriter.has_type_box(question, spec.answer_field)
            question = self._rewriter.add_type_box(question, spec.answer_field)
        if plan.back_swap is not None:
            pair = plan.back_swap
            swap = FieldSwap.companions(
                names, pair.source, pair.target, kinds=kinds, audio_only=True
            ).held_by(fields)
            answer = self._rewriter.swap(answer, swap)
        return question, answer, boxed
