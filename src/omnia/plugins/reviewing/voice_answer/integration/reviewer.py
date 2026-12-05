"""The reviewer operations Voice Answer needs, over :mod:`omnia.core.anki_compat` (glue).

The controller talks to this object rather than to Anki, so its whole record → transcribe →
deliver flow runs headless in tests against a fake with the same methods.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core import anki_compat, services
from omnia.core.lang.card_template import type_answer_fields
from omnia.core.logging import get_logger
from omnia.plugins.reviewing.voice_answer.domain.answer import field_text
from omnia.plugins.reviewing.voice_answer.domain.answer_source import CardView

logger = get_logger("voice_answer")

#: What Auto Flip publishes while it is on (ADR-019: asked by name, never imported).
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


class ReviewerBridge:
    """Reads the card on screen and drives the reviewer webview."""

    def current_card(self) -> Any:
        """The card on screen, or None outside the reviewer."""
        return anki_compat.current_card()

    def side(self) -> Optional[str]:
        """``"question"`` / ``"answer"``, or None outside the reviewer."""
        return anki_compat.reviewer_side()

    def eval(self, js: str) -> None:
        """Run ``js`` in the card webview (a no-op outside the reviewer)."""
        anki_compat.reviewer_eval(js)

    def show_answer(self) -> None:
        """Flip to the answer side, as Show Answer does."""
        anki_compat.reviewer_show_answer()

    def tooltip(self, text: str, period_ms: Optional[int] = None) -> None:
        """Anki's transient tooltip."""
        anki_compat.show_tooltip(text, period_ms)

    def run_in_background(
        self,
        op: Callable[[], Any],
        on_success: Callable[[Any], None],
        on_failure: Callable[[Exception], None],
        label: Optional[str] = None,
    ) -> None:
        """Run ``op`` off the main thread (no collection access), results on the main thread."""
        anki_compat.run_in_background(
            op,
            on_success=on_success,
            on_failure=on_failure,
            label=label,
            uses_collection=False,
        )

    def single_shot(self, milliseconds: int, callback: Callable[[], None]) -> None:
        """Run ``callback`` once on the main thread after ``milliseconds``."""
        anki_compat.single_shot(milliseconds, callback)

    def run_on_main(self, callback: Callable[[], None]) -> None:
        """Run ``callback`` on the main thread (posted from another thread)."""
        anki_compat.run_on_main(callback)

    def hold_auto_flip(self, card_id: int) -> None:
        """Keep Auto Flip from turning ``card_id``'s question over: it is being answered aloud.

        Through the capability Auto Flip publishes while it is on, as Memory Stages' answer
        overlay holds it; the hold lasts until the card is answered. Nothing when it is off.
        """
        hold = getattr(services.lookup(_AUTO_FLIP_SERVICE), "hold_question", None)
        if not callable(hold):
            return
        try:
            hold(card_id)
        # Another plugin's failure must not cost the answer; its timer then simply runs.
        except Exception:
            logger.exception("voice_answer: could not hold Auto Flip's question timer")

    def has_typing_box(self, card: Any) -> bool:
        """Whether ``card``'s front template asks for a typed answer (``{{type:…}}``)."""
        return anki_compat.card_has_typing_box(card)

    def note_type(self, card: Any) -> str:
        """The name of ``card``'s note type (``""`` when it cannot be read)."""
        try:
            return anki_compat.card_note_type_name(card)
        except (AttributeError, KeyError, TypeError):
            return ""

    def note_fields(self, card: Any) -> dict[str, str]:
        """``{field name: HTML}`` of ``card``'s note."""
        return {str(name): str(value) for name, value in card.note().items()}

    def card_view(self, card: Any) -> CardView:
        """``card`` as the model-answer resolver reads it: note type, templates, fields, number."""
        front, back = anki_compat.card_template_sources(card)
        return CardView(
            note_type=self.note_type(card),
            front=front,
            back=back,
            fields=self.note_fields(card),
            ordinal=int(getattr(card, "ord", 0) or 0),
        )

    def typed_answer(self, card: Any) -> str:
        """The plain text ``card``'s first typing box expects (``""`` when it has none)."""
        front, _back = anki_compat.card_template_sources(card)
        fields = type_answer_fields(front)
        if not fields:
            return ""
        return field_text(self.note_fields(card).get(fields[0], ""))

    def question_text(self, card: Any) -> str:
        """The question side as plain text (for the AI feedback's context)."""
        return field_text(anki_compat.card_side_av_text(card, "question"))
