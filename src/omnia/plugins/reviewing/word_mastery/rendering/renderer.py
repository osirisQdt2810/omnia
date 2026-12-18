"""Renders the reviewer's card from an in-memory copy of its template (ADR-091).

Anki renders a card once per showing and fires ``card_did_render`` with the output; the card
caches that output object, and the reviewer reads both sides from it. :class:`CardRenderer`
hooks there: for the card the REVIEWER shows (never the Previewer, Card Layout or the Browser,
unless a renderer is given its own card to watch: the settings page's preview,
:mod:`..overlay.preview`), it rewrites the template in memory (:mod:`.rewrite`) as the card's :class:`~..stages.plan.ShowPlan`
says, renders that copy with Anki's card-layout renderer, and copies the result into the output
in place. The stored note type is never written, so mobile, AnkiWeb and every other screen show
the template as written.

* a front swap: the front asks from the pair's other field, the answer hidden in it;
* a card that asks to type its answer and has no box for it: a ``{{type:…}}`` box is added;
* a back audio swap: the back plays the pair's other audio;
* a Level-2 round: the back shows the item asked, under its target's label, and plays only
  that item's clip: its target's Sound field, wherever the back plays it, plays the one clip
  (:data:`~.rewrite.CLIP_FILTER`), and the clip is added when the back plays none of it.

A copy whose render breaks (Anki's template-error message) or blanks the front
(:class:`~.outcome.RenderOutcome`) is drawn again without its swaps: the pair is skipped for that
showing. The setup check tries each pair the same way before it is saved (:meth:`CardRenderer.copy`).

Imports Anki only through :mod:`omnia.core.system.anki_compat`. Any failure is logged and the
card shows as Anki rendered it.
"""

from __future__ import annotations

import html
from collections.abc import Callable
from dataclasses import replace
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.field_kind import FieldKind
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.quiz import AnswerText
from omnia.plugins.reviewing.word_mastery.rendering.masking import AnswerMask
from omnia.plugins.reviewing.word_mastery.rendering.outcome import RenderOutcome
from omnia.plugins.reviewing.word_mastery.rendering.rewrite import (
    CLIP_FILTER,
    ITEM_FILTER,
    MASK_FILTER,
    FieldSwap,
    TemplateRewriter,
)
from omnia.plugins.reviewing.word_mastery.stages.levels import Round
from omnia.plugins.reviewing.word_mastery.stages.plan import ShowPlan

logger = get_logger()

_OUTPUT_FIELDS = ("question_text", "answer_text", "question_av_tags", "answer_av_tags")


class CardRenderer:
    """Swaps the reviewer card's rendered output for one made from its template's copy."""

    def __init__(
        self,
        plan_for: Callable[[Any], Optional[ShowPlan]],
        rewriter: Optional[TemplateRewriter] = None,
        mask: Optional[AnswerMask] = None,
        shows: Optional[Callable[[Any], bool]] = None,
        clip_for: Optional[Callable[[Round], str]] = None,
    ) -> None:
        """Set up.

        Args:
            plan_for: The plan of a card's showing; None for a card left alone.
            rewriter: Rewrites the template (injected in tests).
            mask: Hides the answer in a swapped-in field (injected in tests).
            shows: Whether a rendered card is one this renderer rewrites; by default, the very
                card the reviewer shows.
            clip_for: The media file a Level-2 round's back plays (``""``: none); by default
                the item's own clip.
        """
        self._plan_for = plan_for
        self._rewriter = rewriter or TemplateRewriter()
        self._mask = mask or AnswerMask()
        self._shows = shows or anki_compat.reviewer_shows
        # Set while this renderer renders: its own render fires the hook again.
        self._busy = False
        self._clip_for = clip_for or (
            lambda round_: round_.item.clip if round_.item else ""
        )
        # The answer hidden by ``omnia_mask`` during this renderer's render.
        self._answer: Optional[AnswerText] = None
        # The Level-2 round whose item and clip the back shows during this renderer's render.
        self._round: Optional[Round] = None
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

    def copy(self, card: Any, plan: ShowPlan) -> Optional[RenderOutcome]:
        """``card`` rendered from its template copy for ``plan``, as the reviewer would draw it.

        Never stored and never shown: the setup check's trial. The answer is hidden in a
        swapped-in field even while this renderer is not installed (its mask filter is hooked
        for the render). A render that raises is an outcome that ``raised``; None for a card
        with no front template.
        """
        qfmt, afmt = anki_compat.card_template_sources(card)
        if not qfmt:
            return None
        hooked = not self._installed
        if hooked:
            anki_compat.subscribe_anki_hook("field_filter", self._on_filter)
        try:
            out = self._copy(card, plan, qfmt, afmt, anki_compat.card_note_fields(card))
        # Broad at this boundary: whatever a render raises is what the trial reports.
        except Exception:
            logger.exception("word_mastery: a trial render of the template copy failed")
            return RenderOutcome(raised=True)
        finally:
            if hooked:
                anki_compat.unsubscribe_anki_hook("field_filter", self._on_filter)
        return RenderOutcome(str(out.question_text), str(out.answer_text))

    def _on_render(self, output: Any, ctx: Any) -> None:
        if self._busy:
            return
        try:
            card = ctx.card()
            if not self._shows(card):
                return
            plan = self._plan_for(card)
            if plan is not None:
                self._render(card, output, plan)
        # Broad at this hook: a failure must cost the rewrite, never the card.
        except Exception:
            logger.exception("word_mastery: could not render the card's template copy")

    def _on_filter(self, text: str, field_name: str, filter_name: str, ctx: Any) -> str:
        if filter_name == MASK_FILTER and self._answer is not None:
            return self._mask.apply(text, self._answer)
        round_ = self._round
        if filter_name == CLIP_FILTER and round_ is not None:
            clip = self._clip_for(round_)
            return f"[sound:{clip}]" if clip else ""
        if filter_name == ITEM_FILTER and round_ is not None and round_.item:
            return _item_html(round_.badge, round_.item.text)
        return text

    def _render(self, card: Any, output: Any, plan: ShowPlan) -> None:
        qfmt, afmt = anki_compat.card_template_sources(card)
        if not qfmt:
            return
        fields = anki_compat.card_note_fields(card)
        question, answer, _boxed = self.rewrite(plan, qfmt, afmt, fields)
        if (question, answer) == (qfmt, afmt):
            return
        out = self._copy(card, plan, qfmt, afmt, fields)
        swapped = plan.front_swap is not None or plan.back_swap is not None
        outcome = RenderOutcome(str(out.question_text), str(out.answer_text))
        if swapped and (outcome.broken or outcome.blank_front):
            # The pair breaks this card: it is skipped, and the card asks as written.
            plan = replace(plan, front_swap=None, back_swap=None)
            out = self._copy(card, plan, qfmt, afmt, fields)
        for name in _OUTPUT_FIELDS:
            setattr(output, name, getattr(out, name))

    def _copy(
        self, card: Any, plan: ShowPlan, qfmt: str, afmt: str, fields: dict[str, str]
    ) -> Any:
        """Anki's render of the template copy for ``plan`` (its output object)."""
        question, answer, boxed = self.rewrite(plan, qfmt, afmt, fields)
        self._busy = True
        self._answer = self._answer_of(plan, fields)
        self._round = plan.round if plan.level == 2 else None
        try:
            out = anki_compat.render_card_with(card, question, answer)
            if boxed and "[[type:" not in str(out.answer_text):
                # A back without {{FrontSide}}: the comparison needs a box of its own.
                answer = self._rewriter.add_type_box(answer, plan.answer_field)
                out = anki_compat.render_card_with(card, question, answer)
        finally:
            self._busy = False
            self._answer = None
            self._round = None
        return out

    @staticmethod
    def _answer_of(plan: ShowPlan, fields: dict[str, str]) -> AnswerText:
        """The answer ``omnia_mask`` hides: the card's own answer field, as plain text."""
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
        if plan.asks:
            field = plan.answer_field
            boxed = not self._rewriter.has_type_box(question, field)
            question = self._rewriter.add_type_box(question, field)
        if plan.back_swap is not None:
            pair = plan.back_swap
            swap = FieldSwap.companions(
                names, pair.source, pair.target, kinds=kinds, audio_only=True
            ).held_by(fields)
            answer = self._rewriter.swap(answer, swap)
        round_ = plan.round
        if plan.asks and round_ is not None and round_.level == 2 and round_.item:
            answer = self._rewriter.with_item(
                answer, round_.answer_field, round_.sound_field
            )
        return question, answer, boxed


def _item_html(label: str, text: str) -> str:
    """The back's line naming the item asked, under its target's label."""
    return (
        '<div class="omnia-ms-item"><span class="omnia-ms-badge">'
        f"{html.escape(label)}</span> {html.escape(text)}</div>"
    )
