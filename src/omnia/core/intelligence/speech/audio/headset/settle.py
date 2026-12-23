"""The audio that follows a profile switch, held until it is over (:class:`AudioSettle`).

When a Bluetooth headset's own microphone closes, the system switches it from its call profile
back to its stereo one (and the other way when it opens), and a clip that starts during that
second loses its start: "Correct" is heard as "rect". So, for a wait after each switch, the next
audio waits:

* **Anki's player**: in front of whatever it is asked to play, a silence lasting what is left of
  the wait (:meth:`AudioSettle.settled`, through the one wrap of its ``play_tags``,
  ``anki_compat.wrap_audio_play``). Every clip goes through it, whoever plays it: the card's
  own sounds when a side shows, a feature's clips said after a take. Whatever waits for the
  card's audio (a hands-free listen, an Auto Flip countdown) waits for the silence with it. A
  feature that puts clips in front of a side's sounds itself asks for the silence first
  (:meth:`AudioSettle.lead_in`), so it is not held twice.
* **A template's own HTML5 audio**: the page's media watcher holds its plays for what is left
  (:meth:`AudioSettle.page_hold`).

The silences are WAV files written once per length (a tenth of a second at a time), as a pause
is: Anki's player plays a queue of files.

Pure: no ``aqt``/``anki`` import (Anki's player and its sound tags are reached through
``anki_compat``).
"""

from __future__ import annotations

import math
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.wav import SAMPLE_WIDTH, WavClip
from omnia.core.reviewer.media_watch import MediaWatch
from omnia.core.system import anki_compat

logger = get_logger("speech_input")

#: The silences' format: 16 kHz mono.
_RATE = 16_000
#: Less than this left of the wait, nothing is held.
_LEAST_S = 0.05


class AudioSettle:
    """Holds the next audio for what is left of a wait, after a headset starts switching.

    Main thread only.

    Args:
        folder: Where the silences are written (created when first needed).
        clock: Monotonic seconds.
        tag: Turns a file path into what Anki's player queues (None:
            ``anki_compat.sound_tag``).
    """

    #: Who it wraps Anki's player as (``anki_compat.wrap_audio_play``).
    OWNER = "audio_settle"

    def __init__(
        self,
        folder: Path,
        *,
        clock: Callable[[], float] = time.monotonic,
        tag: Optional[Callable[[str], Any]] = None,
    ) -> None:
        self._folder = folder
        self._clock = clock
        self._tag = tag
        self._wait_s = 0.0
        self._until = 0.0
        # The silence last put in front of a list: a list that starts with it is held already.
        self._lead: Any = None
        self._installed = False

    def wait(self, seconds: float) -> None:
        """Hold the audio for ``seconds`` after each switch from now on (0: hold nothing)."""
        self._wait_s = max(0.0, float(seconds))

    def switched(self) -> None:
        """The headset starts switching profile now (a microphone opened or closed)."""
        if self._wait_s > 0:
            self._until = self._clock() + self._wait_s

    def remaining(self) -> float:
        """Seconds left of the wait (0 when nothing is held)."""
        return max(0.0, self._until - self._clock())

    def lead_in(self) -> list[Any]:
        """What goes in front of the next clips: a silence for what is left of the wait,
        rounded up to a tenth of a second (``[]``: nothing is held, or it cannot be written).
        """
        left = self.remaining()
        if left < _LEAST_S:
            return []
        try:
            # Up to the next tenth; a hair's float error over one (0.5000001) is that tenth.
            path = self._silence(math.ceil(left * 10 - 1e-6) / 10)
        # Boundary: a silence that cannot be written costs the wait, never the audio.
        except OSError as exc:
            logger.warning("speech_input: could not hold the audio: %s", exc)
            return []
        self._lead = (self._tag or anki_compat.sound_tag)(str(path))
        return [self._lead]

    def settled(self, tags: list[Any]) -> list[Any]:
        """``tags`` as Anki's player should play them: with :meth:`lead_in` in front while the
        wait runs (a new list: ``tags``, often a card's own cached list, is untouched), unless
        they are none or already start with it."""
        if not tags or (self._lead is not None and tags[0] is self._lead):
            return tags
        return [*self.lead_in(), *tags]

    def page_hold(self) -> str:
        """The script that holds a template's own HTML5 plays for what is left of the wait
        (``""``: nothing is held)."""
        left = self.remaining()
        return MediaWatch.hold_script(left) if left >= _LEAST_S else ""

    def install(self) -> None:
        """Put :meth:`settled` in front of Anki's player. Idempotent."""
        if not self._installed:
            anki_compat.wrap_audio_play(self.settled, self.OWNER)
            self._installed = True

    def uninstall(self) -> None:
        """Take it off again (nothing more is held). Safe when not installed."""
        if self._installed:
            anki_compat.restore_audio_play(self.OWNER)
            self._installed = False
        self._until = 0.0

    def _silence(self, seconds: float) -> Path:
        """A WAV of ``seconds`` of silence, written the first time it is asked for."""
        millis = round(seconds * 1000)
        path = self._folder / f"settle-{millis}ms.wav"
        if not path.is_file():
            self._folder.mkdir(parents=True, exist_ok=True)
            frames = b"\x00" * (SAMPLE_WIDTH * (_RATE * millis // 1000))
            partial = path.with_suffix(".part")
            partial.write_bytes(WavClip(1, SAMPLE_WIDTH, _RATE, frames).to_bytes())
            partial.replace(path)
        return path
