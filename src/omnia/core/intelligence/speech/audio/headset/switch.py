"""When the audio held for one profile switch may play (:class:`ProfileSwitch`).

A switch starts when the microphone closes (the headset goes back to its music profile) or
opens and stays open (it goes to its call profile). The audio after it waits until the output
is seen in the profile it switches to, then :data:`MARGIN_S` more, for the headset's own buffer
to fill:

* **Seen switching**: the hold lasts until it is seen over (plus the margin), at most
  :data:`CAP_S`.
* **Not seen switching** (closing, the output is in its music profile already): nothing is held.
  Opening, the output may take a moment to leave its music profile: it is given
  :data:`OPEN_WINDOW_S` to, and nothing more is held when it does not.
* **The output changed** to another device meanwhile: the hold ends at once.
* **Nothing can be read** (no CoreAudio, no Qt, a read that failed): the audio waits
  :data:`FALLBACK_S` from the switch's start.

The caller reads the profile (:class:`~.speakers.OutputProfile`) and feeds it in, at the start
(:meth:`ProfileSwitch.begin`) and every few milliseconds after (:meth:`ProfileSwitch.observe`).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import time
from collections.abc import Callable
from typing import Optional

from omnia.core.intelligence.speech.audio.headset.speakers import CALL, MUSIC

#: How long the audio waits once the output is back, for the headset's buffer.
MARGIN_S = 0.3
#: The longest a hold waits for the switch to be over.
CAP_S = 300.0
#: How long an opened microphone is given for the output to leave its music profile.
OPEN_WINDOW_S = 2.0
#: How long the audio waits when the switch cannot be seen.
FALLBACK_S = 0.8


class ProfileSwitch:
    """The hold of the audio over one switch at a time.

    Args:
        clock: Monotonic seconds.
    """

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        # The profile switched to, while it is not seen yet ("": no switch is watched).
        self._toward = ""
        self._since = 0.0
        # When the hold ends, once that is known (the switch seen over, or a fixed wait).
        self._until = 0.0
        #: Why the last hold ended early ("": it did not), for the log.
        self.cut = ""

    @property
    def watching(self) -> bool:
        """Whether a switch is under way and not seen over yet."""
        return bool(self._toward)

    def begin(self, profile: Optional[str], toward: str) -> None:
        """A switch toward ``toward`` (:data:`MUSIC` or :data:`CALL`) starts now, with the
        output in ``profile`` (None: it cannot be read)."""
        now = self._clock()
        self._toward = ""
        self._until = 0.0
        self.cut = ""
        if profile is None:
            self._until = now + FALLBACK_S
        elif {profile, toward} == {CALL, MUSIC}:
            # Still in the profile it leaves: the switch is under way.
            self._toward, self._since = toward, now

    def observe(self, profile: Optional[str]) -> None:
        """The output is in ``profile`` now: the switch is seen over, or still under way."""
        if not self._toward:
            return
        now = self._clock()
        if profile == self._toward:
            self._toward, self._until = "", now + MARGIN_S
        elif profile is None:
            # Unreadable now: the fixed wait, counted from the switch's start.
            self.cut = "the output cannot be read"
            self._toward, self._until = "", self._since + FALLBACK_S
        elif profile not in (CALL, MUSIC):
            self._end("the output changed")
        elif profile == MUSIC and now - self._since >= OPEN_WINDOW_S:
            self._end("the output never left its music profile")
        elif now - self._since >= CAP_S:
            self._end("the switch was not seen over")

    def remaining(self) -> float:
        """The most the hold may still last, in seconds (0: nothing is held)."""
        now = self._clock()
        if self._toward:
            return max(0.0, self._since + CAP_S - now)
        return max(0.0, self._until - now)

    def stop(self) -> None:
        """Nothing is held any more."""
        self._toward = ""
        self._until = 0.0

    def _end(self, why: str) -> None:
        self.cut = why
        self.stop()
