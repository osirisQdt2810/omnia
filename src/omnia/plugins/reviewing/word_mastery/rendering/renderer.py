"""Renders the reviewer's card from an in-memory copy of its template (ADR-091).

Anki renders a card once per showing and fires ``card_did_render`` with the output; the card
caches that output object, and the reviewer reads both sides from it. :class:`CardRenderer`
hooks there: for the card the REVIEWER shows (never the Previewer, Card Layout or the Browser),
it rewrites the template in memory (:mod:`.rewrite`) as the card's :class:`~..stages.forms.ShowPlan`
says, renders that copy with Anki's card-layout renderer, and copies the result into the output
in place. The stored note type is never written, so mobile, AnkiWeb and every other screen show
the template as written.

* the type form, with a swap: the front asks from the other field, the answer hidden in it;
* a card that asks to type its answer and has no box for it: a ``{{type:…}}`` box is added;
* a self-asking card with back audio: the back plays the middle or strong slot's audio.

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
from omnia.plugins.reviewing.word_mastery.stages.forms import (
    AnswerForm,
    ShowPlan,
    Strength,
)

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

    def install(self) -> None:
        """Hook Anki's renders."""
        anki_compat.subscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.subscribe_anki_hook("field_filter", self._on_filter)

    def remove(self) -> None:
        """Unhook (a card on screen keeps its copy until it is shown again)."""
        anki_compat.unsubscribe_anki_hook("card_did_render", self._on_render)
        anki_compat.unsubscribe_anki_hook("field_filter", self._on_filter)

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
        self._answer = AnswerText(strip_markup(fields.get(spec.answer_field, "") or ""))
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

    def rewrite(
        self, plan: ShowPlan, qfmt: str, afmt: str, fields: dict[str, str]
    ) -> tuple[str, str, bool]:
        """The template copy for ``plan``: front, back, and whether a box was added."""
        spec = plan.spec
        names = list(fields)
        kinds = {name: FieldKind.of(value) for name, value in fields.items()}
        question, answer, boxed = qfmt, afmt, False
        if plan.swap and plan.form is AnswerForm.TYPE:
            swap = FieldSwap.companions(
                names, spec.swap_from, spec.swap_to, kinds=kinds, mask=spec.swap_mask
            ).held_by(fields)
            question = self._rewriter.swap(question, swap)
        if spec.asks and not spec.spoken:
            boxed = not self._rewriter.has_type_box(question, spec.answer_field)
            question = self._rewriter.add_type_box(question, spec.answer_field)
        if spec.switches_audio and plan.strength is not Strength.WEAK:
            weak, chosen = spec.back_audio[0], spec.back_audio[int(plan.strength)]
            if weak and chosen and chosen != weak:
                swap = FieldSwap.companions(
                    names, weak, chosen, kinds=kinds, audio_only=True
                ).held_by(fields)
                answer = self._rewriter.swap(answer, swap)
        return question, answer, boxed
