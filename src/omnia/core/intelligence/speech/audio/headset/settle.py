"""The audio that follows a profile switch, held until it is over (:class:`AudioSettle`).

When a Bluetooth headset's own microphone closes, the system switches it from its call profile
back to its music one (and the other way when it opens), and a clip that starts during that
switch loses its start: "Correct" is heard as "rect". So the next audio waits until the switch
is seen over (:class:`~.switch.ProfileSwitch`): the speakers are read every
:data:`POLL_MS` (:meth:`~.probe.HeadsetProbe.output`) until they are back in their music
profile, then a short margin passes, and the audio plays at once. When no switch is seen,
nothing waits; when none can be seen at all, the audio waits a fixed time.

What waits:

* **Anki's player**: in front of whatever it is asked to play, a silence
  (:meth:`AudioSettle.settled`, through the one wrap of its ``play_tags``,
  ``anki_compat.wrap_audio_play``), cut the moment the hold ends: taken out of the queue, or
  stopped when it is playing, so the next clip starts. The silence lasts as long as the
  longest hold (:data:`~.switch.CAP_S`), so it never runs out first. Every clip goes through
  the player, whoever plays it: the card's own sounds when a side shows, a feature's clips said
  after a take. Whatever waits for the card's audio (a hands-free listen, an Auto Flip
  countdown) waits for the silence with it, and hears it end once, like any clip. A feature
  that puts clips in front of a side's sounds itself asks for the silence first
  (:meth:`AudioSettle.lead_in`), so it is not held twice.
* **A template's own HTML5 audio**: the page's media watcher holds its plays
  (:meth:`AudioSettle.page_hold`) until the hold ends (:meth:`AudioSettle.page_release`, asked
  by whoever ran the page's script, told through :meth:`AudioSettle.when_settled`).

Pure: no ``aqt``/``anki`` import (Anki's player and its sound tags are reached through
``anki_compat``; the speakers are read through Qt lazily).
"""

from __future__ import annotations

import time
from collections.abc import Callable
from pathlib import Path
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.audio.headset.probe import HeadsetProbe
from omnia.core.intelligence.speech.audio.headset.speakers import (
    CALL,
    MUSIC,
    OutputProfile,
    OutputState,
)
from omnia.core.intelligence.speech.audio.headset.switch import CAP_S, ProfileSwitch
from omnia.core.intelligence.speech.audio.wav import SAMPLE_WIDTH, WavClip
from omnia.core.reviewer.media_watch import MediaWatch
from omnia.core.system import anki_compat

logger = get_logger("speech_input")

#: How often the speakers are read while a switch is watched, in milliseconds.
POLL_MS = 25
#: The silence's format: 8 kHz mono (it is long, and silent).
_RATE = 8_000
#: Less than this left of the hold, nothing is held.
_LEAST_S = 0.05


class AudioSettle:
    """Holds the next audio while a headset switches profile, until it is seen over.

    Main thread only.

    Args:
        folder: Where the silence is written (created when first needed).
        timer: ``(milliseconds, callback)``, a one-shot timer on the main thread.
        output: Reads what the speakers are doing now (None: a :class:`HeadsetProbe`'s).
        clock: Monotonic seconds.
        tag: Turns a file path into what Anki's player queues (None:
            ``anki_compat.sound_tag``).
        drop: Takes a clip out of Anki's player: ``(tag, playing)``, stopped when it is the
            one playing (None: ``anki_compat.drop_audio``).
    """

    #: Who it wraps Anki's player, and holds the page's plays, as.
    OWNER = "audio_settle"

    def __init__(
        self,
        folder: Path,
        timer: Callable[[int, Callable[[], None]], None],
        *,
        output: Optional[Callable[[], Optional[OutputState]]] = None,
        clock: Callable[[], float] = time.monotonic,
        tag: Optional[Callable[[str], Any]] = None,
        drop: Optional[Callable[[Any, bool], None]] = None,
    ) -> None:
        self._folder = folder
        self._timer = timer
        self._output = output or HeadsetProbe().output
        self._tag = tag
        self._drop = drop
        self._profile = OutputProfile()
        self._switch = ProfileSwitch(clock)
        # The silences put in front of a list during this hold, and the one playing now.
        self._leads: list[Any] = []
        self._playing: Any = None
        # Each poll carries the hold it was armed for: a later one, or none, ignores it.
        self._hold = 0
        self._settled: list[Callable[[], None]] = []
        self._installed = False
        self._told_fixed = False

    def when_settled(self, callback: Callable[[], None]) -> None:
        """Also call ``callback`` each time a hold ends (the page's plays may go)."""
        self._settled.append(callback)

    def mic_closed(self) -> None:
        """The microphone closed: the headset switches back to its music profile."""
        self._begin(MUSIC)

    def mic_opened(self) -> None:
        """The microphone opened and stays open: the headset switches to its call profile."""
        self._begin(CALL)

    def remaining(self) -> float:
        """The most the hold may still last, in seconds (0 when nothing is held)."""
        return self._switch.remaining()

    def lead_in(self) -> list[Any]:
        """What goes in front of the next clips while the hold lasts: a silence, cut when it
        ends (``[]``: nothing is held, or the silence cannot be written)."""
        if self.remaining() < _LEAST_S:
            return []
        try:
            path = self._silence()
        # Boundary: a silence that cannot be written costs the hold, never the audio.
        except OSError as exc:
            logger.warning("speech_input: could not hold the audio: %s", exc)
            return []
        lead = (self._tag or anki_compat.sound_tag)(str(path))
        self._leads.append(lead)
        return [lead]

    def settled(self, tags: list[Any]) -> list[Any]:
        """``tags`` as Anki's player should play them: with :meth:`lead_in` in front while the
        hold lasts (a new list: ``tags``, often a card's own cached list, is untouched), unless
        they are none or already start with it."""
        if not tags or any(tags[0] is lead for lead in self._leads):
            return tags
        return [*self.lead_in(), *tags]

    def page_hold(self) -> str:
        """The script that holds a template's own HTML5 plays until the hold ends (``""``:
        nothing is held)."""
        left = self.remaining()
        return MediaWatch.hold_script(left, self.OWNER) if left >= _LEAST_S else ""

    @classmethod
    def page_release(cls) -> str:
        """The script that lets the page's plays held by :meth:`page_hold` go."""
        return MediaWatch.release_script(cls.OWNER)

    def clip_started(self, tag: Any = None, *_args: Any) -> None:
        """Anki's player starts ``tag``: the silence playing now, or none."""
        self._playing = tag if any(tag is lead for lead in self._leads) else None

    def clip_ended(self, *_args: Any) -> None:
        """Anki's player finished a clip."""
        self._playing = None

    def install(self) -> None:
        """Put :meth:`settled` in front of Anki's player and follow which clip it plays, with
        the speakers, read now, in their music profile (the microphone is closed).
        Idempotent. Until a switch is seen, nothing is held: the clips play as they are.
        """
        self._profile.remember(self._output())
        if not self._installed:
            anki_compat.wrap_audio_play(self.settled, self.OWNER)
            for hook, callback in self._hooks():
                anki_compat.subscribe_hook(hook, callback)
            self._installed = True

    def uninstall(self) -> None:
        """Take it off again: nothing more is held, and a silence still in front is cut.
        Safe when not installed."""
        if self._installed:
            anki_compat.restore_audio_play(self.OWNER)
            for hook, callback in self._hooks():
                anki_compat.unsubscribe_hook(hook, callback)
            self._installed = False
        self._hold += 1
        self._switch.stop()
        self._cut()

    def _hooks(self) -> list[tuple[str, Callable[..., Any]]]:
        """Anki's player's hooks that say which clip it plays."""
        return [
            ("av_player_will_play", self.clip_started),
            ("av_player_did_end_playing", self.clip_ended),
        ]

    def _begin(self, toward: str) -> None:
        """A switch toward ``toward`` starts now: hold the audio while it is seen under way."""
        if not self._installed:
            return
        profile = self._profile.of(self._output())
        if profile is None and not self._told_fixed:
            self._told_fixed = True
            logger.info(
                "speech_input: the speakers' profile cannot be read here: the audio waits "
                "a fixed time after each switch"
            )
        self._switch.begin(profile, toward)
        self._hold += 1
        if self.remaining() > 0:
            self._poll(self._hold)
        else:
            self._end()

    def _poll(self, hold: int) -> None:
        """Read the speakers while the switch is under way; end the hold once it is over."""
        if hold != self._hold:
            return
        if self._switch.watching:
            self._switch.observe(self._profile.of(self._output()))
        if self.remaining() <= 0:
            self._end()
            return
        self._timer(POLL_MS, lambda: self._poll(hold))

    def _end(self) -> None:
        """The hold is over: the silences are cut, and the page's plays may go."""
        self._switch.stop()
        if self._switch.cut:
            logger.info("speech_input: the audio held no longer: %s", self._switch.cut)
        self._cut()
        for callback in list(self._settled):
            callback()

    def _cut(self) -> None:
        """The silences put in front leave Anki's player: the next clip starts."""
        drop = self._drop or anki_compat.drop_audio
        for lead in self._leads:
            drop(lead, lead is self._playing)
        self._leads = []
        self._playing = None

    def _silence(self) -> Path:
        """A WAV of silence as long as the longest hold, written the first time."""
        path = self._folder / f"settle-{round(CAP_S)}s.wav"
        if not path.is_file():
            self._folder.mkdir(parents=True, exist_ok=True)
            frames = bytes(SAMPLE_WIDTH * _RATE * round(CAP_S))
            partial = path.with_suffix(".part")
            partial.write_bytes(WavClip(1, SAMPLE_WIDTH, _RATE, frames).to_bytes())
            partial.replace(path)
        return path
