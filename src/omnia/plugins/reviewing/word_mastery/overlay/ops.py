"""The answer panel at review time: drawn on the question, and the ops its panel sends."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.plugin import PluginContext
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.word_mastery.bridges.auto_flip import (
    AutoFlipBridge,
)
from omnia.plugins.reviewing.word_mastery.bridges.template import (
    reviewer_card,
)
from omnia.plugins.reviewing.word_mastery.overlay.answer import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.reviewing.word_mastery.stages.grading import ChoicePick

#: Stages a pick for a card and answers the panel: ``(card, pick) -> reply``.
StagePick = Callable[[Any, ChoicePick], dict[str, Any]]


class OverlayOps:
    """One enable's answer panel, wired into the web injector.

    Args:
        overlay: The panel of this enable (only built when a template asks somewhere).
        stage_pick: How a pick's grade is staged (the plugin's).
    """

    def __init__(self, overlay: AnswerOverlay, stage_pick: StagePick) -> None:
        self.overlay = overlay
        self._stage_pick = stage_pick
        self._ctx: Optional[PluginContext] = None

    def install(self, ctx: PluginContext, plugin_id: str) -> None:
        """Inject the panel's library and draw it, route its ops, and warm it."""
        self._ctx = ctx
        lib = WebAsset(
            css=OVERLAY_CSS, question_js=OVERLAY_LIB_JS, answer_js=OVERLAY_LIB_JS
        )
        ctx.web.add_asset(plugin_id, lib)
        ctx.web.add_dynamic(
            plugin_id, on_question=self.draw, on_answer=lambda _card: CLEAR_JS
        )
        ctx.web.add_handler(plugin_id, "pick", self.on_pick)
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
        """A panel whose answer is graded is drawn on ``card``."""
        return self.overlay.scores(card)

    def self_marks(self, card: Any) -> bool:
        """A self-marked cue is drawn on ``card``."""
        return self.overlay.self_marks(card)

    def draw(self, card: Any) -> Optional[str]:
        """Question side: the panel's JS; a panel waiting for an answer holds Auto Flip.

        A choice and a self-marked cue wait for the learner. Auto Flip's timer would otherwise
        turn the card over mid-answer and its answer timer would grade Good, unmeasured.
        """
        js = self.overlay.question_js(card)
        if self.overlay.scores(card):
            AutoFlipBridge.hold_question(int(card.id))
        return js

    def on_pick(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """Grade a click on a choice: ``omnia:word_mastery:pick:<index>:<card_id>``.

        Only from the reviewer, for the card it shows and the choice drawn on it: Card Layout
        and the Previewer never get a panel, and a late click must not grade the next card.
        """
        card = reviewer_card(context)
        if card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        args = data.get("args")
        try:
            index, card_id = (int(str(v).strip()) for v in list(args or [])[:2])
        except (TypeError, ValueError):
            return {"ok": False, "error": "invalid pick"}  # i18n: keep
        if card_id != int(card.id):
            return {"ok": False, "error": "pick is for another card"}  # i18n: keep
        pick = self.overlay.pick(card, index)
        if pick is None:
            return {"ok": False, "error": "no choice on this card"}  # i18n: keep
        return self._stage_pick(card, pick)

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
