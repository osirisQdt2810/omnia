"""The answer panel at review time: drawn on the question, and the ops its panel sends.

Its messages are taken only from the reviewer's own webview, for the card it shows
(:func:`reviewer_card`): Card Layout and the Previewer render the same template and call the
same ``pycmd``, and templates are not clients of Memory Stages' state (ADR-091). A choice waiting
for a click holds Auto Flip's question timer, asked by name through the core service seam
(:class:`AutoFlipBridge`, ADR-019).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.plugin import PluginContext
from omnia.core.reviewer.web_injector import WebAsset
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage.overlay.answer import (
    CLEAR_JS,
    OVERLAY_CSS,
    OVERLAY_LIB_JS,
    REMOVE_JS,
    AnswerOverlay,
)
from omnia.plugins.reviewing.memory_stage.overlay.pick import ChoicePick

logger = get_logger()

#: Takes a pick made on a card and answers the panel: ``(card, pick) -> reply``.
TakePick = Callable[[Any, ChoicePick], dict[str, Any]]

# Published by Auto Flip while it runs — asked for by NAME, never imported.
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


def reviewer_card(context: Any) -> Any:
    """The reviewer's card when ``context`` (a message's sender) is the reviewer showing one."""
    reviewer = getattr(anki_compat.main_window(), "reviewer", None)
    card = getattr(reviewer, "card", None)
    if reviewer is None or context is not reviewer:
        return None
    return card


class AutoFlipBridge:
    """Holding Auto Flip's question timer while a choice waits for a click.

    A no-op when Auto Flip is off, absent, or raising: another plugin's failure is never worth
    losing a card's panel over.
    """

    @staticmethod
    def hold_question(card_id: int) -> None:
        """Ask Auto Flip never to turn ``card_id``'s question over by timer (it awaits an answer)."""
        runtime = services.lookup(_AUTO_FLIP_SERVICE)
        hold = getattr(runtime, "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the panel; the timer then simply runs.
        except Exception:
            logger.exception("memory_stage: could not hold Auto Flip's question timer")


class OverlayOps:
    """One enable's answer panel, wired into the web injector.

    Args:
        overlay: The panel of this enable (only built when a template asks somewhere).
        take_pick: What becomes of a pick (the plugin publishes it).
    """

    def __init__(self, overlay: AnswerOverlay, take_pick: TakePick) -> None:
        self.overlay = overlay
        self._take_pick = take_pick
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

    def draw(self, card: Any) -> Optional[str]:
        """Question side: the panel's JS; a choice waiting for a click holds Auto Flip.

        Auto Flip's timer would otherwise turn the card over mid-answer and its answer timer
        would grade Good, unmeasured.
        """
        js = self.overlay.question_js(card)
        if self.overlay.waits(card):
            AutoFlipBridge.hold_question(int(card.id))
        return js

    def on_pick(self, data: dict[str, Any], context: Any) -> dict[str, Any]:
        """A click on a choice: ``omnia:memory_stage:pick:<index>:<card_id>[:<elapsed_ms>]``.

        Only from the reviewer, for the card it shows and the choice drawn on it: Card Layout
        and the Previewer never get a panel, and a late click must not count for the next
        card. The time is optional (a panel drawn by an older script sends none: 0).
        """
        card = reviewer_card(context)
        if card is None:
            return {"ok": False, "error": "not from the reviewer"}  # i18n: keep
        args = list(data.get("args") or [])
        try:
            index, card_id = (int(str(v).strip()) for v in args[:2])
            elapsed = int(str(args[2]).strip()) if len(args) > 2 else 0
        except (TypeError, ValueError):
            return {"ok": False, "error": "invalid pick"}  # i18n: keep
        if card_id != int(card.id):
            return {"ok": False, "error": "pick is for another card"}  # i18n: keep
        pick = self.overlay.pick(card, index, elapsed)
        if pick is None:
            return {"ok": False, "error": "no choice on this card"}  # i18n: keep
        return self._take_pick(card, pick)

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
