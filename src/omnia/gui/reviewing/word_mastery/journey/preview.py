"""The journey preview of one card template: a real card, review after simulated review.

Memory Stages' page asks for it from a card template's tab (Preview). It covers the settings
window (``FrameHost.cover``) with :class:`~.view.JourneyView` and shows a random card of that
template, drawn as reviewing draws it, asked as the journey (:class:`~.simulation.LearningJourney`)
says the reviewer would ask it at each review, given the answers picked so far. The forced plan
of each review is applied to that card alone by the plugin's
:class:`~omnia.plugins.reviewing.word_mastery.overlay.preview.PreviewSession`.

* **Flip** turns the card over and back. On its back, what was typed or picked is compared with
  the answer as Anki compares it: right or wrong is shown, nothing is graded or logged, and the
  four grades are offered, each with how long it makes the card wait.
* **Again / Hard / Good / Easy** (or 1-4, on the back) answer the simulated review: the next
  review is the one that answer leads to. Nothing is written to the collection.
* **Undo** (or Ctrl+Z) takes the last answer back: the review before shows again.
* **Next note** starts a new random note's journey (the same note's again, as **Restart**, when
  the template has no other card).
* **Back** (or Esc) puts the settings back as they were left.

The card's memory is simulated from its options preset (its FSRS parameters, desired retention,
maximum interval, learning and relearning steps), read once per note; FSRS-6's defaults stand in
for what cannot be read. Anki is reached only through :mod:`omnia.core.system.anki_compat`.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import t
from omnia.core.language.notes.text import strip_markup
from omnia.core.system import anki_compat
from omnia.gui.reviewing.word_mastery.journey.caption import StepCaption
from omnia.gui.reviewing.word_mastery.journey.fsrs import Grade, Scheduling
from omnia.gui.reviewing.word_mastery.journey.simulation import (
    JourneyStep,
    LearningJourney,
)
from omnia.plugins.reviewing.word_mastery.overlay.preview import (
    FLIP_MESSAGE,
    PreviewSession,
)
from omnia.plugins.reviewing.word_mastery.stages.forms import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.template_spec import TemplateSpec

logger = get_logger("word_mastery")

#: What turns the card over from inside it: the panel's turn-over, and Enter in the typing box
#: (reviewer.js sends ``ans``, as it does in the reviewer).
_TURN_OVER = (FLIP_MESSAGE, "ans")

#: Builds the page: ``(parent, on_back=, on_flip=, on_grade=, on_undo=, on_next=, card_of=,
#: on_message=)``.
ViewFactory = Callable[..., Any]


class JourneyPreview:
    """One card template's journey preview, from Preview to Back.

    Args:
        policy: The note type's thresholds, as the page edits them.
        spec: The card template's setup, as the page edits it.
        pick_card: A random card of the template, another than the id given (0: any), or None.
        styles: Each hint style's name, by its stored value.
        session: Applies each review's plan to the card (the plugin's own by default).
        view_factory: Builds the page (:class:`~.view.JourneyView` by default; a fake in tests).
    """

    def __init__(
        self,
        *,
        policy: FormPolicy,
        spec: TemplateSpec,
        pick_card: Callable[[int], Optional[Any]],
        styles: Mapping[str, str],
        session: Optional[PreviewSession] = None,
        view_factory: Optional[ViewFactory] = None,
    ) -> None:
        self._policy = policy
        self._spec = spec
        self._pick_card = pick_card
        self._caption = StepCaption(policy, styles)
        self._session = session or PreviewSession()
        self._view_factory = view_factory
        self._cover: Optional[Callable[[Any], None]] = None
        self._view: Any = None
        self._card: Any = None
        self._fields: dict[str, str] = {}
        self._journey: Optional[LearningJourney] = None
        # The reviews shown so far, each the answer to the one before: Undo drops the last.
        self._steps: list[JourneyStep] = []
        self._back_shown = False
        # Bumped whenever the review shown changes: a typed-answer read started for one review
        # is dropped when it answers after a grade, Undo or Back.
        self._turn = 0
        # Where Next note goes (picked when a note's journey starts).
        self._following: Any = None

    def open(self, cover: Callable[[Any], None], parent: Any) -> bool:
        """Cover the window with the page, on a random card's first review.

        Returns:
            False, with nothing shown, when the template has no card yet.
        """
        card = self._pick_card(0)
        if card is None:
            return False
        factory = self._view_factory or _journey_view
        self._view = factory(
            parent,
            on_back=self.close,
            on_flip=self.flip,
            on_grade=self.grade,
            on_undo=self.undo,
            on_next=self.next_note,
            card_of=lambda: self._card,
            on_message=self._on_message,
        )
        self._cover = cover
        cover(self._view)
        self._start(card)
        return True

    def flip(self) -> None:
        """Turn the card over (what was typed or picked is compared there), or back."""
        if self._view is None or self._card is None:
            return
        if self._back_shown:
            self._show_side(answer=False)
        elif self._spec.asks:
            turn = self._turn
            anki_compat.read_typed_answer(
                self._view.web, lambda typed: self._typed_read(turn, typed)
            )
        else:
            self._show_back(None)

    def grade(self, grade: Grade) -> None:
        """Answer the review shown with ``grade``: the review it leads to shows.

        Only on the card's back, as Anki's buttons are: the front has not been answered yet.
        """
        if self._view is None or self._journey is None or not self._back_shown:
            return
        step = self._journey.answer(self._steps[-1], grade)
        self._steps.append(step)
        self._guarded(self._show_step)

    def undo(self) -> None:
        """Take the last answer back: the review before shows again (none before the first)."""
        if self._view is None or len(self._steps) < 2:
            return
        self._steps.pop()
        self._guarded(self._show_step)

    def next_note(self) -> None:
        """Another note's journey, from its first review (this note's when it is the only one)."""
        if self._view is None:
            return
        self._guarded(self._next_note)

    def _next_note(self) -> None:
        # Picked again when the pick at the journey's start found none (or could not read).
        following = self._following or self._pick_card(int(self._card.id))
        if following is not None:
            self._start(following)
            return
        anki_compat.show_tooltip(
            t(
                "No card of this template to preview.",
                "Template này chưa có thẻ nào để xem trước.",
            )
        )

    def _guarded(self, show: Callable[[], None]) -> None:
        """Run ``show``; a review that cannot be drawn closes the preview with a word.

        The page must never show one review's card under another's caption.
        """
        try:
            show()
        # Broad at the UI boundary: the card view is Anki's, and its hooks may raise anything.
        except Exception:
            logger.exception("word_mastery: could not show the preview's next review")
            self.close()
            anki_compat.show_tooltip(
                t(
                    "The preview could not be shown (see the log).",
                    "Không hiện được bản xem trước (xem log).",
                )
            )

    def close(self) -> None:
        """Back to the settings: the audio stops, the plan ends, the page goes.

        Each step is tried whatever the one before it raised, and the settings always come
        back: a page that cannot be let go must not stay over them.
        """
        if self._view is None:
            return
        view, cover = self._view, self._cover
        self._view = self._cover = self._card = self._following = None
        self._journey = None
        self._turn += 1
        steps = (
            ("stop the preview's audio", anki_compat.stop_card_audio),
            ("end the preview's plan", self._session.end),
            ("let the preview's page go", view.cleanup),
        )
        for what, step in steps:
            try:
                step()
            # Broad at this boundary: whatever one step raises, the rest still run.
            except Exception:
                logger.exception("word_mastery: could not %s", what)
        if cover is not None:
            cover(None)

    def _start(self, card: Any) -> None:
        """``card``'s journey, from its first review."""
        self._card = card
        self._fields = anki_compat.card_note_fields(card)
        self._journey = LearningJourney(
            self._policy,
            self._spec,
            self._scheduling(card),
            card_id=int(card.id),
            fields=self._fields,
        )
        self._steps = [self._journey.first()]
        self._following = self._pick_card(int(card.id))
        self._show_step()

    def _show_step(self) -> None:
        step = self._steps[-1]
        self._turn += 1
        replay = self._following is not None and int(self._following.id) == int(
            self._card.id
        )
        self._session.show(self._card, step.plan)
        self._view.show_step(
            title=self._title(),
            info=self._caption.line(step),
            happened=self._caption.happened(step),
            why=self._caption.why(step),
            can_undo=len(self._steps) > 1,
            replay=replay,
        )
        self._show_side(answer=False)

    def _typed_read(self, turn: int, typed: Optional[str]) -> None:
        """The back, if the review the typed answer was read for is still the one shown."""
        if turn == self._turn:
            self._show_back(typed)

    def _show_back(self, typed: Optional[str]) -> None:
        """The back, with what was typed (or picked) compared with the answer."""
        if self._view is None:
            return
        given = (typed or "").strip()
        compared = (self._answer(), given) if given else None
        self._show_side(answer=True, typed=compared)

    def _show_side(
        self, *, answer: bool, typed: Optional[tuple[str, str]] = None
    ) -> None:
        """Draw a side; the back offers the four grades, each with its wait."""
        self._back_shown = answer
        anki_compat.show_card_side(
            self._view.web, self._card, answer=answer, typed=typed
        )
        waits = None
        if answer and self._journey is not None:
            minutes = self._journey.waits(self._steps[-1])
            waits = {grade: self._caption.wait(m) for grade, m in minutes.items()}
        self._view.show_grades(waits)

    def _on_message(self, message: str) -> Any:
        """The card's turn-over (the panel's, or Enter in its box) turns it over."""
        if message in _TURN_OVER and not self._back_shown:
            self.flip()
        return None

    def _answer(self) -> str:
        return strip_markup(self._fields.get(self._spec.answer_field, "") or "").strip()

    def _title(self) -> str:
        """The note's answer, or for a self-asking card its first field that holds text."""
        if self._spec.asks:
            return self._answer()
        for value in self._fields.values():
            text = strip_markup(value or "").strip()
            if text:
                return text
        return ""

    @staticmethod
    def _scheduling(card: Any) -> Scheduling:
        """``card``'s options preset for the simulation; FSRS-6's defaults where unreadable."""
        try:
            deck = anki_compat.effective_deck_id(card)
            basics = anki_compat.deck_option_basics(deck) if deck else {}
            d = Scheduling()
            return Scheduling.of(
                params=anki_compat.card_fsrs_params(card),
                desired_retention=float(basics.get("desired_retention", 0) or 0),
                maximum_interval=int(basics.get("maximum_interval", 0) or 0),
                learning_steps=basics.get("learning_steps", d.learning_steps),
                relearning_steps=basics.get("relearning_steps", d.relearning_steps),
            )
        # Broad at this boundary: the preview simulates with defaults rather than not at all.
        except Exception:
            logger.exception("word_mastery: could not read the card's options preset")
            return Scheduling()


def _journey_view(parent: Any, **handlers: Any) -> Any:
    """The real page, imported only when it is shown (it needs Qt)."""
    from omnia.gui.reviewing.word_mastery.journey.view import JourneyView

    return JourneyView(parent, **handlers)
