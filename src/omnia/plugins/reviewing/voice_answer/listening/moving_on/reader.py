"""What the back of a card does by voice, worked out for one card (:class:`BackReader`).

A card's back reads its :class:`~..answer_side.plan.BackPlan` from the settings that card reads (nothing on a
card Voice Answer does not run on), and the plan's action follows its first spoken answer's
verdict (:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`): move on,
say it again, "done", or wait. What each take on that back listens for is its cue: the answer
said again (:class:`~..answer_side.again.SayAgain`) or "done" (:class:`~..answer_side.DoneSetup`), moving on as
well when a take says an item of the note's fields listed in "Fields whose items move on" (read
with the core :class:`~omnia.core.language.notes.items.ItemReader`) and judged by the card's own
answer check (:class:`~.item_match.ItemMatch`). Once saying it again is
over with nothing moving on by itself, :meth:`BackReader.switch_to_done` listens for "done" (or
"next") from then. With round 2 on, :meth:`BackReader.next_round` goes on to its items instead of
moving on.

No ``aqt`` import: the note is read through the bridge.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.notes.items import ItemReader, ItemSource
from omnia.core.reviewer.side import CardSteps
from omnia.plugins.reviewing.voice_answer.cards.second_round.fields import (
    FIRST,
    SECOND,
)
from omnia.plugins.reviewing.voice_answer.feedback.verdict import (
    CORRECT,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side import (
    Cue,
    DoneSetup,
    Outcome,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.again import SayAgain
from omnia.plugins.reviewing.voice_answer.listening.answer_side.fields import (
    RULES_FOLDER,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import (
    DONE,
    SAY_AGAIN,
    WAIT,
    BackPlan,
)
from omnia.plugins.reviewing.voice_answer.listening.card_reader import CardReader
from omnia.plugins.reviewing.voice_answer.listening.moving_on.item_match import (
    ItemMatch,
)
from omnia.plugins.reviewing.voice_answer.listening.moving_on.speaker import (
    BackSpeaker,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import AcousticCheck
from omnia.plugins.reviewing.voice_answer.matching.checker import AnswerChecker
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

logger = get_logger("voice_answer")


class BackReader:
    """Works out what one card's back does, and what its takes listen for.

    Args:
        card: Reads the settings each card reads (shared with the question's controller).
        bridge: Reads the note's fields, for its items.
        checker: The answer check a take said again (or an item) is judged with.
        result_for: The card's first spoken answer (None: not answered by voice).
        speaker: Makes the prompt asking for an item ahead of time.
        user_files: The add-on's ``user_files``, where the learner's Python rules for "Fields
            whose items move on" are kept (None: a Python rule reads the Auto way).
    """

    def __init__(
        self,
        *,
        card: CardReader,
        bridge: ReviewerBridge,
        checker: AnswerChecker,
        result_for: Callable[[Any], Any],
        speaker: BackSpeaker,
        user_files: Optional[Path] = None,
    ) -> None:
        self._card = card
        self._bridge = bridge
        self._checker = checker
        self._result_for = result_for
        self._speaker = speaker
        self._items = (
            ItemReader.in_folder(user_files, RULES_FOLDER)
            if user_files is not None
            else ItemReader()
        )
        self._judge = VerdictJudge()
        # What this back does, for the card it was worked out on (``ready_for``).
        self._action = WAIT
        self._cue: Cue = DoneSetup()
        self._plan = BackPlan()
        # How this back listens for "done", with the note's items that move on too.
        self._done = DoneSetup()
        # Round 2 as it will listen, once an item of round 1 is over (None: there is none).
        self._second: Optional[DoneSetup] = None
        self._round = FIRST
        self._ready_for: Optional[int] = None

    @property
    def action(self) -> str:
        """What the back does (``move_on``, ``say_again``, ``done``, ``wait``), as last worked
        out."""
        return self._action

    @property
    def cue(self) -> Cue:
        """What a take on the back listens for now."""
        return self._cue

    @property
    def plan(self) -> BackPlan:
        """The plan of the card last worked out."""
        return self._plan

    @property
    def done(self) -> DoneSetup:
        """How the back listens for "done", with the note's items."""
        return self._done

    @property
    def round(self) -> int:
        """The round whose items the back asks for (:data:`FIRST`, :data:`SECOND`)."""
        return self._round

    @property
    def ready_for(self) -> Optional[int]:
        """The card the back was last worked out on (None: none, or forgotten)."""
        return self._ready_for

    def ready(self, card: Any) -> BackPlan:
        """Work out what ``card``'s back does, after its first answer's verdict (nothing on a
        card Voice Answer does not run on)."""
        plan = (
            BackPlan.of(self._card.settings(card))
            if self._card.runs_on(card)
            else BackPlan()
        )
        self._plan = plan
        self._action = plan.action(self._verdict(card))
        self._read_rounds(card, plan)
        self._cue = self._cue_of(card, plan)
        self._ready_for = int(card.id)
        self._speaker.warm(self._cue.asking, self._done)
        return plan

    def _verdict(self, card: Any) -> Optional[str]:
        """The verdict the plan follows: the card's first answer's; on the back of a card asked
        in steps, right only when every step was answered right aloud."""
        all_right = CardSteps.all_right(card)
        if all_right is None:
            return self._judge.judge(self._result_for(card))
        return CORRECT if all_right else None

    def hears(self, card: Any) -> None:
        """The microphone hears now: a step of ``card`` is told, and whether it is for the answer
        said again."""
        steps = CardSteps.of(card)
        if steps is not None:
            steps.listening(again=self._action == SAY_AGAIN)

    def forget(self) -> None:
        """Work the back out again on the next press (the tries ran out)."""
        self._ready_for = None

    def switch_to_done(self, word: str) -> None:
        """Saying it again is over: ``word`` ("done", or "next") is listened for from now on."""
        self._action = DONE
        self._cue = self._done.saying(word)
        self._speaker.warm(self._cue.asking, self._done)

    def next_round(self, outcome: Outcome) -> bool:
        """Go on to round 2 after ``outcome``, a take of round 1 that would move the card on;
        whether there is one to go on to."""
        second = self._second
        plan = self._plan.second
        if second is None or plan is None or not plan.follows(outcome):
            return False
        self._second = None
        self._round = SECOND
        word = self._cue.word if isinstance(self._cue, DoneSetup) else self._done.word
        self._done = second.without(outcome.item)
        self.switch_to_done(word)
        return True

    def _read_rounds(self, card: Any, plan: BackPlan) -> None:
        """Both rounds of ``card``'s back; one whose fields hold no items is skipped."""
        settings = self._card.settings(card)
        self._done = self._done_of(
            card, plan.done, settings.done_items, settings.done_word_forms
        )
        self._second = None
        self._round = FIRST
        if plan.second is None:
            return
        second = self._done_of(
            card, plan.second.done, settings.done2_items, settings.done2_word_forms
        )
        if not second.items:
            return
        if self._done.items:
            self._second = second
        else:
            self._done = second
            self._round = SECOND

    def _cue_of(self, card: Any, plan: BackPlan) -> Cue:
        """What a take on ``card``'s back listens for: the answer again, or "done"."""
        first = self._result_for(card)
        if self._action != SAY_AGAIN or first is None:
            return self._done
        settings = self._card.settings(card)
        return SayAgain(
            first,
            self._checker.using(settings),
            self._card.hint(card),
            settings,
            plan.tries,
            done=self._done,
            stay=plan.stay,
        )

    def _done_of(
        self, card: Any, done: DoneSetup, listed: Any, forms: Any
    ) -> DoneSetup:
        """``done``, moving on as well when a take says an item of ``card``'s note in the
        fields ``listed`` (the setting's value), another form of a word counting while the
        round's ``forms`` is on; ``done`` itself when there are none, or they cannot be read.
        """
        if not done.enabled:
            return done
        # Read here, on the Qt thread: a take is heard with it off it.
        done = replace(done, own_hint=self._card.hint(card, expected="").for_items)
        settings = self._card.settings(card)
        sources = ItemSource.all_of(listed)
        if not sources:
            return done
        try:
            fields = self._bridge.note_fields(card)
            answers: list[str] = []
            seen: set[str] = set()
            # The fields the note has items in: the ones the prompt names.
            named: dict[str, list[str]] = {}
            for source in sources:
                items = source.read(self._items, fields)
                if items:
                    said = named.setdefault(source.field, [])
                    said += [item.answer for item in items]
                for item in items:
                    if item.answer.casefold() not in seen:
                        seen.add(item.answer.casefold())
                        answers.append(item.answer)
            # The items' own language: an English word card answered in Vietnamese lists
            # English synonyms.
            language = DoneSetup.items_language(answers, self._card.language(card))
        # Boundary: a note that cannot be read costs its items, never "done".
        except Exception:
            logger.exception("voice_answer: could not read the items that move on")
            return done
        match = ItemMatch(
            answers,
            self._checker.using(settings),
            language,
            stem=forms is not False,
            word_match=float(settings.word_match),
            sound_rule=settings.sound_rule,
            acoustic=self._acoustic(card, language),
        )
        return done.with_items(
            tuple(answers), language, match.said, tuple(named), match.recheck, named
        )

    def _acoustic(
        self, card: Any, language: str
    ) -> Callable[[str], Optional[AcousticCheck]]:
        """``card``'s Acoustic check on one item alone, in the items' ``language`` (None: its
        Bias recognition is a level without one). Read here, on the Qt thread: the check itself runs
        with the take, off it, and reads nothing of the note."""
        hint = self._card.hint(card, expected="")
        if not isinstance(hint, AcousticCheck):
            return lambda _item: None
        base, aids = replace(hint.card, language=language), hint.aids
        return lambda item: AcousticCheck(replace(base, expected=item), aids)
