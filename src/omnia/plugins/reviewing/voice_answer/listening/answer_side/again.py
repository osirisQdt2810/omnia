"""The answer said again on the back of a card answered wrong (:class:`SayAgain`).

"When the answer is wrong: say it again" (TODO 48): once the back's audio has played, the learner says
the answer once more, and each take is judged exactly as the first one was, by today's spoken
verdict (:class:`~omnia.plugins.reviewing.voice_answer.feedback.verdict.VerdictJudge`) over the
answer check's first tier, against what the first answer was compared with:

* **right**: the "Correct" clip, and the loop is over, the answer never asked for again. "Stay
  on the card after saying it right" decides the rest: on, the card stays and what "Say a word to
  move on" listens for comes next (``Outcome.then_done``; with that off the card waits); off,
  the card moves on, as Enter would, whatever "When the answer is right: move on" says: that
  switch is about the first answer only (a retry is practice, never a grade);
* **wrong**: the "Not quite" clip, then it listens again, until "at most [N] tries" have missed
  (0: no limit);
* **nothing said**: it quietly listens again, as for "done" (no try is counted).

One step at a time: neither "done" nor an item is listened for, or named, while the loop runs
(it would be one more wrong answer), and hovering the 🎤 says only which try this is. Out of
tries without the answer, the back listens for "next" (or an item) when "Say a word to move on"
is on, else the card waits for a key or Auto Flip. What moves on then, and the words that say
so, are the back's :class:`~.setup.DoneSetup`'s. The card's own audio is not replayed between
tries; only the clip is said.
"""

from __future__ import annotations

from dataclasses import replace
from typing import Any, Optional

from omnia.core.intelligence.providers.stt.provider import STTProvider, Transcript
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
from omnia.plugins.reviewing.voice_answer.listening.answer_side.word import DONE, NEXT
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
        tries: At most this many tries before the loop ends (0: no limit).
        done: How the back moves on once the loop is over (its items, and "done" while it is
            accepted), when it is enabled ("Say a word to move on"); disabled, the card waits.
        stay: "Stay on the card after saying it right": a right try goes on to ``done`` (or the
            card waits); off, it moves the card on.
    """

    def __init__(
        self,
        first: VoiceResult,
        checker: AnswerChecker,
        hint: RecognitionHint,
        settings: Any,
        tries: int,
        *,
        done: Optional[DoneSetup] = None,
        stay: bool = False,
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
        self._done = done or DoneSetup()
        self._stay = stay
        # The takes with words so far, right or wrong.
        self._tried = 0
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

    def hear(self, stt: STTProvider, audio: bytes) -> Transcript:
        """A take written down as the first answer was heard: the card's own hint (its
        Acoustic check too). Blocking: off the Qt thread."""
        return self._hint.transcribe(stt, audio, language=self.language).transcript

    @property
    def language(self) -> str:
        """The language the first answer was checked in."""
        return self._first.language

    @property
    def asking(self) -> str:
        """Nothing: the answer is not asked for aloud (the verdict's clip said it)."""
        return ""

    @property
    def short(self) -> bool:
        """Whether the answer is a short one."""
        return short_answer(self._first.answer, self._first.language)

    def accepts(self, text: str) -> bool:
        """Whether ``text`` is right: no try is counted."""
        return bool(text) and self._right(text)

    @property
    def tried(self) -> int:
        """The tries so far, right or wrong (a take with no words is none)."""
        return self._tried

    def prompt(self, shortcut: str) -> tuple[str, str]:
        """The 🎤's words while it listens for the answer, and its title: which try this is,
        and nothing of what comes after it."""
        label, number = t("Say it again…", "Hãy nói lại…"), self._tried + 1
        if not self._tries:
            return label, t("Try {number}", "Lần thử {number}", number=number)
        return label, t(
            "Try {number} of {tries}",
            "Lần thử {number}/{tries}",
            number=number,
            tries=self._tries,
        )

    def outcome(self, text: str, shown: str) -> Outcome:
        """Right: "Correct", and on to what follows; wrong: "Not quite", and again, or, out of
        tries, "next" from then (or the card waits)."""
        if not text:
            return Outcome()
        self._tried += 1
        if self._right(text):
            return self._said_right()
        missed = self._not_quite(shown)
        if self._tries and self._tried >= self._tries:
            return self._out_of_tries(missed)
        return Outcome(
            clip=INCORRECT,
            message=t("{line} Say it again.", "{line} Hãy nói lại.", line=missed),
        )

    def _said_right(self) -> Outcome:
        """The loop is over: the card moves on, or stays for what moves it on next."""
        if not self._stay:
            return Outcome(clip=CORRECT, move_on=True)
        if self._done.enabled:
            return Outcome(clip=CORRECT, then_done=True, then_word=DONE)
        return Outcome(clip=CORRECT, stop=True)

    def _out_of_tries(self, missed: str) -> Outcome:
        """The answer was never said right: "next" is listened for from now on, or the card
        waits."""
        if self._done.enabled:
            return Outcome(
                clip=INCORRECT, message=missed, then_done=True, then_word=NEXT
            )
        waits = t("The card waits for you.", "Thẻ chờ bạn.")
        return Outcome(clip=INCORRECT, message=f"{missed} {waits}", stop=True)

    @staticmethod
    def _not_quite(shown: str) -> str:
        return t(
            "Not quite — heard: “{text}”.",
            "Chưa đúng — đã nghe: “{text}”.",
            text=shown,
        )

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
