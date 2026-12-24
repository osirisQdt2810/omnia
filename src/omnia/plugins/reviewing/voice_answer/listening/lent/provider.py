"""Voice Answer's listening lent to another feature: :class:`LentAnswers` (ADR-124).

The core seam's provider (:class:`~omnia.core.reviewer.spoken_answer.SpokenAnswers`): while
Voice Answer is on, a feature that asks a card's question itself, answer by answer (AnkiVocabulary
answering wordweb by voice), asks it for one spoken answer at a time and grades the card by its
bands, without importing Voice Answer. Each answer is one :class:`~.turn.LentTurn`, heard with
this computer's microphone and everything the card's own Voice Answer settings say; one turn at
a time, and Voice Answer's own take is dropped first, so one microphone never serves two. A
turn is heard on any card, even when Voice Answer itself is switched off for it: that is the card
it is lent for.

While the learner reads something over the card (``resting``), nothing is asked: a turn that has not
heard its answer yet is dropped and asked again, prompt and all, once it is closed
(:meth:`LentAnswers.rest`, :meth:`LentAnswers.resume`); the asker only sees its answer take longer.

No ``aqt`` import.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components.config.note_types import NoteTypeSettings
from omnia.core.reviewer.spoken_answer import (
    ExpectedAnswer,
    SpokenAnswers,
    SpokenOutcome,
)
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.voice_answer.feedback.verdict import VerdictClips
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.lent.playback import ClipQueue
from omnia.plugins.reviewing.voice_answer.listening.lent.turn import LentTurn
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.matching.grading import CoverageGrader


class LentAnswers(SpokenAnswers):
    """One spoken answer at a time for another feature, heard as Voice Answer hears a card's.

    Args:
        reader: Reads the settings, hint and speech model each card uses.
        scoped: Voice Answer's settings per note type and card (and whether it answers a card:
            its switch).
        bridge: The reviewer operations.
        recorder: Anki's recorder on the chosen microphone.
        listener: The turn listener (endpointing).
        transcriber: Builds the speech provider (pinned by keyword).
        checker: The answer check.
        clips: The verdict's clips (None: no verdict is said).
        before: Drops Voice Answer's own take in progress (the question's and the back's).
        queue: Says the prompts and verdicts (Anki's player, by default).
        note_type_id: A note type's id by its name (None: not in the collection).
        resting: Whether the learner is reading something over a card.
    """

    def __init__(
        self,
        *,
        reader: CardReader,
        scoped: NoteTypeSettings[Any],
        bridge: Any,
        recorder: Any,
        listener: Any,
        transcriber: Callable[..., Any],
        checker: AnswerChecker,
        clips: Optional[VerdictClips],
        before: Callable[[], None] = lambda: None,
        queue: Optional[ClipQueue] = None,
        note_type_id: Callable[[str], Optional[int]] = anki_compat.note_type_id,
        resting: Callable[[Any], bool] = lambda _card: False,
    ) -> None:
        self._reader = reader
        self._scoped = scoped
        self._bridge = bridge
        self._recorder = recorder
        self._listener = listener
        self._transcriber = transcriber
        self._checker = checker
        self._clips = clips
        self._before = before
        self._queue = queue or ClipQueue(timer=bridge.single_shot)
        self._note_type_id = note_type_id
        self._resting = resting
        self._turn: Optional[LentTurn] = None
        # What starts the turn asked for and not yet answered (None: nothing is asked).
        self._asked: Optional[Callable[[], None]] = None

    def ask(
        self,
        card: Any,
        expected: ExpectedAnswer,
        done: Callable[[SpokenOutcome], None],
    ) -> None:
        """Hear one answer on ``card`` (the turn running, and Voice Answer's own, dropped)."""
        self.cancel()
        self._before()

        def answered(outcome: SpokenOutcome) -> None:
            self._asked = None
            done(outcome)

        self._asked = lambda: self._start(card, expected, answered)
        if not self._resting(card):
            self._asked()

    def _start(
        self,
        card: Any,
        expected: ExpectedAnswer,
        done: Callable[[SpokenOutcome], None],
    ) -> None:
        self._turn = LentTurn(
            card,
            expected,
            done,
            reader=self._reader,
            bridge=self._bridge,
            recorder=self._recorder,
            listener=self._listener,
            transcriber=self._transcriber,
            checker=self._checker,
            clips=self._clips,
            queue=self._queue,
        )
        self._turn.start()

    def cancel(self) -> None:
        """Drop the turn running, if any."""
        if self._turn is not None:
            self._turn.cancel()
        self._turn = self._asked = None

    def rest(self) -> None:
        """The learner opened something to read: a turn whose answer was not heard yet stops."""
        if self._turn is not None and self._turn.waits:
            self._turn.cancel()
            self._turn = None

    def resume(self) -> None:
        """What was read is closed: what was asked meanwhile, or stopped, is asked now."""
        if self._turn is None and self._asked is not None:
            self._asked()

    def ease_for(self, card: Any, score: float) -> Optional[int]:
        """The ease ``score`` earns by ``card``'s Grade bands for spoken answers."""
        return self._grader(card).ease_for(score)

    def bands(self, card: Any) -> str:
        """``card``'s Grade bands for spoken answers, in words."""
        return self._grader(card).bands()

    def answers_card(self, note_type: str, card: str) -> bool:
        """Whether Voice Answer answers card ``card`` of ``note_type``: neither it nor its note
        type is switched off (Note types / cards); False for a note type the collection lacks.
        """
        note_type_id = self._note_type_id(note_type)
        if note_type_id is None:
            return False
        return self._scoped.enabled_for(note_type_id, card)

    def _grader(self, card: Any) -> CoverageGrader:
        return CoverageGrader.from_settings(self._reader.settings(card))
