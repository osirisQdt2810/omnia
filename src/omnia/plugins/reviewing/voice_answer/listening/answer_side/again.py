"""The answer said again on the back of a card answered wrong (:class:`SayAgain`).

"Say it again when it was wrong" (TODO 48): once the back's audio has played, the learner says
the answer once more, and each take is judged exactly as the first one was, by today's spoken
verdict (:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`) over the
answer check's first tier, against what the first answer was compared with:

* **right**: the "Correct" clip, then the card moves on, as Enter would, when "Move on when it was
  right" is on (so the grade the first answer measured stands: a retry is practice, never a
  grade); with it off, the loop is over and "done" moves on from then (below);
* **wrong**: the "Not quite" clip, then it listens again, until "at most [N] tries" have missed
  (0: no limit);
* **nothing said**: it quietly listens again, as for "done" (no try is counted).

With "Keep practising when it is right" on, a right try does not end the loop: "Correct", and it
keeps listening, the answer said again for practice (right or wrong, no try counted any more)
until "done" moves on.

"done" is not what it listens for while the loop runs (it would be one more wrong answer), unless
"Keep practising when it is right" is on and a try was right (above). Once
the loop is over with nothing moving on by itself (matched with "Move on when it was right"
off, or out of tries), "done" is the fallback: the back listens for it when "Say a word to move
on" is on (``Outcome.then_done``), else the card waits for a key or Auto Flip. What moves on
then, and the words that say so, are the back's :class:`~.setup.DoneSetup`'s (the items of
"Fields whose items move on", and "done" while it is accepted). The card's own audio is not
replayed between tries; only the clip is said.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Optional

from omnia.core.intelligence.speech.listening.endpointing import Endpointing
from omnia.core.language.i18n import t
from omnia.plugins.reviewing.voice_answer.feedback.verdict.judge import (
    CORRECT,
    INCORRECT,
    VerdictJudge,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import (
    REARM_MS,
    DoneSetup,
)
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import (
    DONE,
    NEXT,
)
from omnia.plugins.reviewing.voice_answer.listening.recognition import (
    RecognitionHint,
)
from omnia.plugins.reviewing.voice_answer.listening.voice_result import VoiceResult
from omnia.plugins.reviewing.voice_answer.matching.checker import (
    AnswerChecker,
    short_answer,
)


class SayAgain:
    """Listens for the answer again on one card's back, counting the misses (a
    :class:`~.cue.Cue`).

    Args:
        first: The first answer's result: the answer it was compared with, and its language.
        checker: The answer check, with the settings the card reads.
        hint: How the speech model is hinted, as for the card's own answer.
        settings: The settings the card reads (the back's timings and the answer's).
        tries: At most this many misses before the loop ends (0: no limit).
        move_on: "Move on when it was right": a match moves on; off, it ends the loop.
        done: How the back moves on once the loop is over (its items, and "done" while it is
            accepted), when it is enabled ("Say a word to move on"); disabled, the card waits.
        practise: "Keep practising when it is right": a right try keeps it listening, and
            what ``done`` accepts moves on from then ("done" itself when it is disabled).
    """

    def __init__(
        self,
        first: VoiceResult,
        checker: AnswerChecker,
        hint: RecognitionHint,
        settings: Any,
        tries: int,
        *,
        move_on: bool = True,
        done: Optional[DoneSetup] = None,
        practise: bool = False,
    ) -> None:
        self._first = first
        self._checker = checker
        self._hint = hint
        self._back = DoneSetup.of(settings)
        # An answer's own timings; a listen that hears nothing starts again quietly, as on the
        # back for "done".
        self._endpointing = replace(
            Endpointing.from_settings(settings), start_timeout_ms=REARM_MS
        )
        self._tries = tries
        self._move_on = move_on
        self._done = done or DoneSetup()
        self._practise = practise
        # Practising: said right once, so "done" moves on and a miss is no try.
        self._got_it = False
        self._misses = 0
        self._judge = VerdictJudge()

    @property
    def endpointing(self) -> Endpointing:
        """An answer's timings (its card's), each listen restarted after a silence."""
        return self._endpointing

    @property
    def settle_ms(self) -> int:
        """The back's "Start listening after"."""
        return self._back.settle_ms

    @property
    def idle_ms(self) -> int:
        """The back's "Turn the mic off if you’re away for"."""
        return self._back.idle_ms

    @property
    def hint(self) -> RecognitionHint:
        """The card's own hint, as its first answer was heard with."""
        return self._hint

    @property
    def language(self) -> str:
        """The language the first answer was checked in; once a practice try was right, and
        what moves on is heard in another (English items or "done" beside a Vietnamese
        answer), ``""``: the provider detects which was said."""
        if self._got_it:
            # ponytail: the take is still hinted with the answer, not with what moves on --
            # hint both once a hint can carry two expected texts.
            return self._done.language_beside(self._first.language)
        return self._first.language

    @property
    def asking(self) -> str:
        """Nothing: the answer is not asked for aloud (the verdict's clip said it)."""
        return ""

    @property
    def short(self) -> bool:
        """Whether the answer is a short one (and, once a practice try was right, what moves
        on is short too)."""
        first = self._first
        return short_answer(first.answer, first.language) and (
            not self._got_it or self._done.short
        )

    def accepts(self, text: str) -> bool:
        """Whether ``text`` is right (or, once a practice try was right, moves on): never a
        miss, and no try is counted."""
        if not text:
            return False
        if self._got_it and self._done.moving_on(text) is not None:
            return True
        return self._right(text)

    @property
    def misses(self) -> int:
        """The tries that missed so far."""
        return self._misses

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens for the answer, and its title."""
        return t("Say it again…", "Hãy nói lại…"), t(
            "Say the answer again. {shortcut}: check now.",
            "Hãy nói lại đáp án. {shortcut}: kiểm tra ngay.",
            shortcut=shortcut,
        )

    def outcome(self, text: str, shown: str) -> Outcome:
        """Right: "Correct", then move on (or "done" from then); wrong: "Not quite", and again,
        or, out of tries, "next" from then (or the card waits)."""
        if not text:
            return Outcome()
        moved = self._done.moving_on(text) if self._got_it else None
        if moved is not None:
            return moved
        if self._practise and self._right(text):
            self._got_it = True
            return Outcome(
                clip=CORRECT,
                message=t(
                    "Right. Say it again to practise. {then}",
                    "Đúng. Hãy nói lại để luyện. {then}",
                    then=self._done.move_on_line(),
                ),
            )
        if self._got_it:
            return Outcome(
                clip=INCORRECT,
                message=t(
                    "Not quite — heard: “{text}”. Say it again. {then}",
                    "Chưa đúng — đã nghe: “{text}”. Hãy nói lại. {then}",
                    text=shown,
                    then=self._done.move_on_line(),
                ),
            )
        if self._right(text):
            if self._move_on:
                return Outcome(move_on=True, clip=CORRECT)
            return self._over(
                CORRECT,
                t("Right. {then}", "Đúng. {then}", then=self._then(DONE)),
                t("Right. The card waits for you.", "Đúng. Thẻ chờ bạn."),
            )
        self._misses += 1
        if self._tries and self._misses >= self._tries:
            return self._over(
                INCORRECT,
                t(
                    "Not quite — heard: “{text}”. {then}",
                    "Chưa đúng — đã nghe: “{text}”. {then}",
                    text=shown,
                    then=self._then(NEXT),
                ),
                t(
                    "Not quite — heard: “{text}”. The card waits for you.",
                    "Chưa đúng — đã nghe: “{text}”. Thẻ chờ bạn.",
                    text=shown,
                ),
                word=NEXT,
            )
        return Outcome(
            clip=INCORRECT,
            message=t(
                "Not quite — heard: “{text}”. Say it again.",
                "Chưa đúng — đã nghe: “{text}”. Hãy nói lại.",
                text=shown,
            ),
        )

    def _over(
        self, clip: str, with_done: str, waiting: str, word: str = DONE
    ) -> Outcome:
        """The loop is over and nothing moves on by itself: ``word`` from now on, or a wait."""
        if self._done.enabled:
            return Outcome(clip=clip, then_done=True, then_word=word, message=with_done)
        return Outcome(clip=clip, stop=True, message=waiting)

    def _then(self, word: str) -> str:
        """How the back moves on once the loop is over, listening for ``word``."""
        return self._done.saying(word).move_on_line()

    def _right(self, text: str) -> bool:
        """Whether ``text`` is right by the spoken verdict's rule (the check's first tier)."""
        first = self._first
        report = self._checker.first(text, first.answer, first.language)
        said = VoiceResult.taken(
            first.card_id,
            text,
            None,
            report=report,
            answer=first.answer,
            language=first.language,
        )
        return self._judge.judge(said) == CORRECT
