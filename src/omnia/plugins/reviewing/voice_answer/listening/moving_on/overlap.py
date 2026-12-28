"""Whether the back may listen while something plays (:class:`AudioOverlap`).

Two things play on a back, and the :mod:`..audio_gate` tells them apart: the card's own audio, and
what Omnia says after a take (a tone or a clip for right and wrong, the word read back, the
prompt). Listening over either needs this computer's sound to go to headphones the microphone
cannot hear (``private_output``, read as each back is shown), never a filter on what was heard;
otherwise every listen waits for silence.

**Over the card's audio** (TODO 77, ADR-140, ADR-156): only saying the answer again, with "while the
audio plays" ticked on "When the answer is wrong: say it again" (on by default). That listen starts
over the audio once the spoken verdict ("Correct", "Incorrect") has been said, which is never
stopped or cut, and nothing of Omnia's is said over the card. A take that does not end the listen
(a miss, a silence) shows only on the 🎤 and it listens on at once, a miss counted as a try; a
take that ends it (right, out of tries) shows its mark and what follows waits for the audio to end,
its clip dropped. A take still running as the audio ends is judged as any other; the audio playing
again (R) is the audio playing, not a reason to drop the take. "Say a word to move on" never listens
over the card's audio: the audio starting drops its take and it waits for the end.

**Under what Omnia says** (:attr:`AudioOverlap.with_mark`, "Speak as soon as ✓ or ✗ shows",
ADR-156): both saying it again and "Say a word to move on". The microphone opens with the mark, and
the rest is said meanwhile (:class:`~.reading.ReadingAloud`). Items typed instead of said open no
microphone, so their bar waits as before.

No ``aqt`` import: what this computer does is handed in.
"""

from __future__ import annotations

from collections.abc import Callable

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
    """

    def __init__(
        self,
        reader: BackReader,
        *,
        private_output: Callable[[], bool],
        keyboard: Callable[[int], bool],
        saying_verdict: Callable[[], bool],
    ) -> None:
        self._reader = reader
        self._private_output = private_output
        self._keyboard = keyboard
        self._saying_verdict = saying_verdict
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
        """Whether the listen in progress may run while the back's own audio plays."""
        return self._private and self._reader.plan.overlap(self._reader.action)

    @property
    def may_start(self) -> bool:
        """Whether it may start now: the microphone waits for the spoken verdict too."""
        return self.allowed and not self._saying_verdict()

    @property
    def with_mark(self) -> bool:
        """Whether the next listen opens with the mark, while Omnia still speaks."""
        return self._private and self._reader.plan.at_once and not self.typing
