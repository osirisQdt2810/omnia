"""The reviewer operations Voice Answer needs, over :mod:`omnia.core.system.anki_compat` (glue).

The controller talks to this object rather than to Anki, so its whole record → transcribe →
deliver flow runs headless in tests against a fake with the same methods.

On a card asked in steps (:class:`~omnia.core.reviewer.side.CardSteps`) the side is the step's,
moving on from the back turns the step, and the step takes its answer as a typing box does.
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.language.notes.card_template import type_answer_fields
from omnia.core.reviewer.side import CardSteps
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.matching.answer_source import CardView
from omnia.plugins.reviewing.voice_answer.matching.reference import field_text

logger = get_logger("voice_answer")

#: What Auto Flip publishes while it is on (ADR-019: asked by name, never imported).
_AUTO_FLIP_SERVICE = "auto_flip.runtime"


class ReviewerBridge:
    """Reads the card on screen and drives the reviewer webview."""

    def current_card(self) -> Any:
        """The card on screen, or None outside the reviewer."""
        return anki_compat.current_card()

    def card_reviews(self, card: Any) -> int:
        """Which review this one of ``card`` is (0: new, or still being learned)."""
        return anki_compat.card_reviews(card)

    def side(self) -> Optional[str]:
        """``"question"`` / ``"answer"``, or None outside the reviewer (or while a step of the
        card is on neither)."""
        steps = CardSteps.of(self.current_card())
        return steps.side if steps is not None else anki_compat.reviewer_side()

    def eval(self, js: str) -> None:
        """Run ``js`` in the card webview (a no-op outside the reviewer)."""
        anki_compat.reviewer_eval(js)

    def show_answer(self) -> None:
        """Flip to the answer side, as Show Answer does."""
        anki_compat.reviewer_show_answer()

    def answer_default(self) -> None:
        """Answer the card on screen as Enter / Space does on its back (Good, by default).

        Through the reviewer's own answer, so the ease pipeline folds it like any key press. A
        card asked in steps goes on to its next step instead.
        """
        steps = CardSteps.of(self.current_card())
        if steps is not None:
            steps.go_on()
            return
        anki_compat.reviewer_answer_card(anki_compat.reviewer_default_ease())

    def hold_typing_keys(self, held: bool) -> None:
        """Keep the reviewer's typing keys (Space, Enter, digits, letters) from Anki while the
        items' typing bar has the keyboard (``held``), or give them back."""
        anki_compat.hold_reviewer_typing_keys(held, "voice_answer")

    def compare_typed(self, expected: str, typed: str) -> str:
        """Anki's comparison of ``typed`` with ``expected`` (``typeGood``/``typeBad``/
        ``typeMissed`` HTML), as the back of a typing card shows it."""
        return anki_compat.compare_typed_answer(expected, typed)

    def play_file(self, path: str) -> None:
        """Play the audio file at ``path`` through Anki's player (its clip hooks fire)."""
        anki_compat.replay_audio_file(path)

    def stop_audio(self) -> None:
        """Stop what Anki's player plays, and what it has queued."""
        anki_compat.stop_card_audio()

    def media_dir(self) -> Path:
        """The collection's media folder."""
        return Path(anki_compat.media_dir())

    def write_media(self, name: str, data: bytes) -> str:
        """Write ``data`` as media file ``name`` (main thread); the name Anki kept."""
        return anki_compat.add_media_file(name, data)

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

    def open_ai_settings(self, repo: Any, tab: str) -> None:
        """AI settings on ``tab`` (``keys``: where a sounds model is downloaded). Deferred by a
        0 ms timer: a webview dialog opened inside a bridge callback never composites.
        """
        from omnia.gui.intelligence.settings.dialog import open_ai_settings

        self.single_shot(
            0, lambda: open_ai_settings(repo, anki_compat.main_window(), tab=tab)
        )

    def open_guide(self, guide: str, anchor: str) -> None:
        """The section ``anchor`` of the guide in folder ``guide``, in a guide window; deferred
        as :meth:`open_ai_settings` is."""
        from omnia.gui.shell.guides.dialog import open_guide_link

        def show() -> None:
            open_guide_link(
                f"{guide}/README.md",
                f"README.md#{anchor}",
                anki_compat.main_window(),
            )

        self.single_shot(0, show)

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
        self._auto_flip("hold_question", card_id)

    def hold_auto_flip_answer(self, card_id: int) -> None:
        """Keep Auto Flip from grading ``card_id``'s answer: the Pronunciation check is open.

        Until :meth:`release_auto_flip_answer`, or the card is answered. Nothing when Auto Flip
        is off, or is a build without the call.
        """
        self._auto_flip("hold_answer", card_id)

    def release_auto_flip_answer(self, card_id: int) -> None:
        """Let Auto Flip time ``card_id``'s answer again (the check was closed)."""
        self._auto_flip("release_answer", card_id)

    @staticmethod
    def _auto_flip(call: str, card_id: int) -> None:
        """Make ``call`` on Auto Flip's runtime capability, if it is published and has it."""
        act = getattr(services.lookup(_AUTO_FLIP_SERVICE), call, None)
        if not callable(act):
            return
        try:
            act(card_id)
        # Another plugin's failure must not cost the answer; its timer then simply runs.
        except Exception:
            logger.exception("voice_answer: Auto Flip's %s failed", call)

    def has_typing_box(self, card: Any) -> bool:
        """Whether ``card``'s front template asks for a typed answer (``{{type:…}}``), or a step
        of the card takes one."""
        return CardSteps.of(card) is not None or anki_compat.card_has_typing_box(card)

    def note_type(self, card: Any) -> str:
        """The name of ``card``'s note type (``""`` when it cannot be read)."""
        try:
            return anki_compat.card_note_type_name(card)
        except (AttributeError, KeyError, TypeError):
            return ""

    def template_name(self, card: Any) -> str:
        """The name of ``card``'s card template (``""`` when it cannot be read)."""
        try:
            return anki_compat.card_template_name(card)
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
            template=self.template_name(card),
        )

    def typed_answer(self, card: Any) -> str:
        """The plain text ``card``'s first typing box expects (``""`` when it has none; a step
        declares its own)."""
        if CardSteps.of(card) is not None:
            return ""
        front, _back = anki_compat.card_template_sources(card)
        fields = type_answer_fields(front)
        if not fields:
            return ""
        return field_text(self.note_fields(card).get(fields[0], ""))

    def question_text(self, card: Any) -> str:
        """The question side as plain text (for the AI feedback's context)."""
        return field_text(anki_compat.card_side_av_text(card, "question"))
