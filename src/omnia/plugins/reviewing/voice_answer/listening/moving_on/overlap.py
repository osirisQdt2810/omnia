"""Whether the back may listen while its own audio plays (:class:`AudioOverlap`).

**Listening while the back's audio plays** (TODO 77, ADR-140): with "while the audio plays" ticked on
"When the answer is wrong: say it again" (on by default) or on "Say a word to move on" (off),
and this computer's sound going to headphones the microphone cannot hear (``private_output``,
read as each back is shown; never by filtering what was heard), that listen starts over the
back's audio, once its spoken verdict ("Correct", "Incorrect") has been said, which is never
stopped or cut, and nothing of Omnia's is said over it. While the audio plays, a take that does
not end the listen (a miss, a silence) shows only on the 🎤 (✗ and what was heard) and it listens
on at once, a miss counted as a try; a take that ends it (right, out of tries, an item) shows ✓
or ✗ and what follows waits for the audio to end, then goes on as it would have: saying it again
drops its clip ("Correct", "Not quite"), the items say theirs then ("Correct", the item's
sound). A take still running as the audio ends is judged as any other; the audio playing again
(R) is the audio playing, not a reason to drop the take. Speaking over the audio is optional: a
listen that has heard nothing (a silence, or a take with no words, never a try) as the audio
ends stands down, and the back goes on exactly as it does after its audio: the wait, the prompt
asking for an item (held back while the audio played), then listening.

No ``aqt`` import: what this computer does is handed in.
"""

from __future__ import annotations

from collections.abc import Callable

from omnia.plugins.reviewing.voice_answer.listening.answer_side.plan import DONE
from omnia.plugins.reviewing.voice_answer.listening.moving_on.reader import BackReader


class AudioOverlap:
    """Says whether the listen in progress may run over the back's audio, and may start now.

    Args:
        reader: What the card's back does (its plan and action).
        private_output: Whether this computer's sound goes to headphones the microphone cannot
            hear and opening it switches nothing.
        keyboard: Whether this computer types the items rather than saying them.
        saying_verdict: Whether the answer side's spoken verdict is still being said.
    """

    def __init__(
        self,
        reader: BackReader,
        *,
        private_output: Callable[[], bool],
        keyboard: Callable[[], bool],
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
        and a tick box would listen over its audio."""
        wanted = self._reader.plan.wants_overlap and listens
        self._private = wanted and self._private_output()

    @property
    def typing(self) -> bool:
        """Whether the items (or "done") are typed rather than said, here and now."""
        return self._reader.action == DONE and self._keyboard()

    @property
    def allowed(self) -> bool:
        """Whether the listen in progress may run while the back's own audio plays: its tick
        box is ticked, and the sound goes where the microphone cannot hear it, or the items are
        typed (no microphone hears anything)."""
        if not self._reader.plan.overlap(self._reader.action):
            return False
        return self._private or self.typing

    @property
    def may_start(self) -> bool:
        """Whether it may start now: the microphone waits for the spoken verdict too."""
        return self.allowed and (self.typing or not self._saying_verdict())
