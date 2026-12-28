"""Whether the back may listen while something plays (:class:`AudioOverlap`).

Two things play on a back, and the :mod:`..audio_gate` tells them apart: the card's own audio, and
what Omnia says after a take (a tone or a clip for right and wrong, the word read back, the
prompt). Listening over either needs this computer's sound to go to headphones the microphone
cannot hear (``private_output``, read as each back is shown), never a filter on what was heard;
otherwise every listen waits for silence. Items typed instead of said need no headphones.

**Saying the answer again over the card's audio** (TODO 77, ADR-140, ADR-156), with "while the
audio plays" ticked on "When the answer is wrong: say it again" (on by default). That listen starts
over the audio once the spoken verdict ("Correct", "Incorrect") has been said, which is never
stopped or cut, and nothing of Omnia's is said over the card. A take that does not end the listen
(a miss, a silence) shows only on the 🎤 and it listens on at once, a miss counted as a try; a
take that ends it (right, out of tries) shows its mark and what follows waits for the audio to end,
its clip dropped. A take still running as the audio ends is judged as any other; the audio playing
again (R) is the audio playing, not a reason to drop the take.

**A round over the card's audio** (:attr:`AudioOverlap.silent`, "Answer while the card's audio plays" of
round 1 and of round 2, off by default; ADR-170): everything goes in its usual order and time, and what
Omnia would say meanwhile makes no sound. A right item of round 1 leads to round 2 at once where that
round is answered over the audio too; the card moves on only once its audio has ended. A round without
it waits: the audio starting drops its take.

**Under what Omnia says** (:attr:`AudioOverlap.with_mark`, "Speak as soon as ✓ or ✗ shows",
ADR-156): both saying it again and "Say a word to move on". The microphone opens with the mark, and
the rest is said meanwhile (:class:`~.reading.ReadingAloud`). Items typed instead of said open no
microphone, so their bar waits as before.

No ``aqt`` import: what this computer does is handed in.
"""

from __future__ import annotations

from collections.abc import Callable

from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import DONE
from omnia.plugins.reviewing.voice_answer.listening.moving_on.reader import BackReader


class AudioOverlap:
    """Says whether the listen in progress may run over the back's audio, and may start now;
    and whether the next one opens with the mark.

    Args:
        reader: What the card's back does (its plan and action).
        private_output: Whether this computer's sound goes to headphones the microphone cannot
            hear and opening it switches nothing.
        keyboard: Whether this computer types the items of a round rather than saying them.
        saying_verdict: Whether the answer side's spoken verdict is still being said.
        card_quiet: Whether nothing of the card's own audio plays.
    """

    def __init__(
        self,
        reader: BackReader,
        *,
        private_output: Callable[[], bool],
        keyboard: Callable[[int], bool],
        saying_verdict: Callable[[], bool],
        card_quiet: Callable[[], bool],
    ) -> None:
        self._reader = reader
        self._private_output = private_output
        self._keyboard = keyboard
        self._saying_verdict = saying_verdict
        self._card_quiet = card_quiet
        # This back's sound goes where the microphone cannot hear it (read as it was shown).
        self._private = False

    def shown(self, *, listens: bool) -> None:
        """A back was shown: the devices are read once for it, and only when it ``listens``
        and a setting would listen while something plays."""
        wanted = self._reader.plan.wants_private_output and listens
        self._private = wanted and self._private_output()

    @property
    def typing(self) -> bool:
        """Whether the items (or "done") are typed rather than said, here and now."""
        return self._reader.action == DONE and self._keyboard(self._reader.round)

    @property
    def allowed(self) -> bool:
        """Whether what the back waits for now may be answered while its own audio plays."""
        if self._reader.action == DONE:
            return self._round_over(self._reader.round)
        return self._private and self._reader.plan.overlap(self._reader.action)

    @property
    def now(self) -> bool:
        """Whether an answer now is given over the card's own audio (it plays, and may)."""
        return self.allowed and not self._card_quiet()

    @property
    def silent(self) -> bool:
        """Whether a round is answered over the card's audio now: nothing of Omnia's is heard."""
        return self._reader.action == DONE and self.now

    def leads_on(self, outcome: Outcome) -> bool:
        """Whether a take of saying it again that is over (``outcome``) goes on to round 1 while
        the card's audio still plays."""
        return outcome.then_done and self._round_over(1) and not self._card_quiet()

    def _round_over(self, asked: int) -> bool:
        """Whether round ``asked``, the one being read, is answered over the card's audio."""
        done = self._reader.done
        return done.over_audio and (self._private or self._keyboard(asked))

    @property
    def may_start(self) -> bool:
        """Whether it may start now: the microphone waits for the spoken verdict too."""
        return self.allowed and (self.typing or not self._saying_verdict())

    @property
    def with_mark(self) -> bool:
        """Whether the next listen opens with the mark, while Omnia still speaks."""
        return self._private and self._reader.plan.at_once and not self.typing
