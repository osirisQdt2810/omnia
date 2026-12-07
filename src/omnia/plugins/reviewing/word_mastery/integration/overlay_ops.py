"""The answer overlay at review time: drawn on the question, and the ops its panel sends."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.plugin import PluginContext
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.domain.grading import TemplateScore
from omnia.plugins.reviewing.word_mastery.integration.answer_overlay import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.reviewing.word_mastery.integration.auto_flip_bridge import (
    AutoFlipBridge,
)
from omnia.plugins.reviewing.word_mastery.integration.template_bridge import (
    reviewer_card,
)

#: Stages a score for a card and answers the panel: ``(card, score) -> reply``.
StageScore = Callable[[Any, TemplateScore], dict[str, Any]]


class OverlayOps:
    """One enable's answer overlay, wired into the web injector.

    Args:
        overlay: The overlay of this enable (only built when a note type has one).
        stage: How a checked answer's score is staged (the plugin's template-score seam).
    """

    def __init__(self, overlay: AnswerOverlay, stage: StageScore) -> None:
        self.overlay = overlay
        self._stage = stage
        self._ctx: Optional[PluginContext] = None

    def install(self, ctx: PluginContext, plugin_id: str) -> None:
        """Inject the overlay's library and panel, route its ops, and warm it."""
        self._ctx = ctx
        lib = WebAsset(
            css=OVERLAY_CSS, question_js=OVERLAY_LIB_JS, answer_js=OVERLAY_LIB_JS
        )
        ctx.web.add_asset(plugin_id, lib)
        ctx.web.add_dynamic(
            plugin_id, on_question=self.draw, on_answer=lambda _card: CLEAR_JS
        )
        ctx.web.add_handler(plugin_id, "check", self.on_check)
        ctx.web.add_handler(plugin_id, "flip", self.on_flip)
        self.overlay.warm()

    def remove(self) -> None:
        """Take the panel off the card on screen (the injector drops the rest)."""
        anki_compat.reviewer_eval(REMOVE_JS)
        self._ctx = None

    def review_ended(self) -> None:
        """Leaving the reviewer: forget the card it showed, and warm up for the next one."""
        self.overlay.forget()
        self.overlay.warm()

    def scores(self, card: Any) -> bool:
        """The overlay drew a quiz on ``card`` whose answer will be scored."""
        return self.overlay.scores(card)

    def draw(self, card: Any) -> Optional[str]:
        """Question side: the panel's JS; a quiz drawn on it holds Auto Flip's question timer.

        A choice, a typing box or a self-marked cue waits for the learner. Auto Flip's timer
        would otherwise turn the card over mid-answer and its answer timer would grade Good,
        unmeasured. A plain cue and a prompt to say the answer measure nothing: no hold.
        """
        js = self.overlay.question_js(card)
        if self.overlay.scores(card):
            AutoFlipBridge.hold_question(int(card.id))
        question = self.overlay.question
        expectation = question.voice_expectation if question is not None else None
        if expectation is not None and self._ctx is not None:
            # Said aloud, it is answered by the panel exactly as a tap or a typed word.
            self._ctx.voice.expect(int(card.id), expectation)
        return js

    def on_flip(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """The panel asks to turn its card over (after a result, or "Show answer").

        Only from the reviewer, on the question side, for the card the panel was drawn on:
        a late message after the learner flipped (or moved on) must not redraw the answer side
        or flip the next card.
        """
        card = reviewer_card(context)
        args = data.get("args")
        wanted = args[0] if isinstance(args, list) and args else None
        if (
            card is None
            or not self.overlay.shows(card)
            or str(wanted) != str(int(card.id))
            or anki_compat.reviewer_side() != "question"
        ):
            return {"ok": False, "error": "not the question on screen"}  # i18n: keep
        anki_compat.reviewer_reveal_answer()
        return {"ok": True}

    def on_check(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Check a typed attempt from the overlay's box and stage its score.

        Checked here rather than in the page, so there is one comparison
        (:meth:`.domain.overlay.quiz.AnswerText.matches`); staged in the same round trip as the
        reply, so the grade is in place whatever flips the card next. The same rules as a template
        score: only from the reviewer, only for the card it shows and the question drawn on it.
        """
        card = reviewer_card(context)
        if card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        score, reply = self.overlay.check_typed(card, data)
        if score is None:
            return reply
        staged = self._stage(card, score)
        return {**staged, **reply} if staged.get("ok") else staged
