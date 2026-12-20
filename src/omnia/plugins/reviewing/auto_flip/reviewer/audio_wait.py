"""Arming once a side's audio has finished: its sounds, and its template's HTML5 media.

Card templates that play audio through their own JS on an HTML5 ``<audio>``/``<video>`` element
(instead of Anki ``[sound:...]`` AV tags) are invisible to ``av_player``, so the wait-for-audio
arming would fire mid-playback. The shared watcher (``core/reviewer/media_watch.py``) reports
``media_busy`` / ``media_idle`` over the ``pycmd`` bridge (routed by the web injector as
``omnia:auto_flip:<op>``); the plugin holds / re-arms its countdown off those events. The watcher
is a core seam because Voice Answer's hands-free listening waits on the same signal.

``anki_compat.audio_still_playing()`` reads ``av_player``'s queue of clips NOT YET started —
``av_player`` pops a clip off that queue the instant it starts, so the queue is already empty
while the LAST clip of a side (e.g. the verdict's pause, then the card's own answer audio: TODO
44) is still audibly playing. Anki's own ``av_player_did_end_playing`` hook fires exactly once a
clip truly ends, so :meth:`on_audio_end` reading the queue there is safe; a side query that does
not come from that hook (:meth:`on_media_idle`, fired by the unrelated HTML5 watcher) is not, and
would arm the side one clip early. :class:`AudioWait` tracks a clip's own start/end the same way
Voice Answer's ``QuestionAudioGate`` already does, so every query of :meth:`playing` — not only
the one from ``on_audio_end`` — agrees with what is actually still sounding.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Any

from omnia.core.reviewer.media_watch import MediaWatch
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.auto_flip.reviewer.timer import FlipTimer


def build_media_watch_js() -> str:
    """Return the media-watcher JS to inject on both reviewer sides (idempotent script)."""
    return MediaWatch.script("auto_flip")


#: Arms one side for a card: ``{"question": arm_question, "answer": arm_answer}``.
Arming = Mapping[str, Callable[[Any], None]]


class AudioWait:
    """The ``wait_for_audio`` path: arm a side only when nothing on it is still playing.

    ``av_player`` reports the card's ``[sound:]`` clips through the sound hooks. A template that
    plays audio through its own HTML5 ``<audio>``/``<video>`` is invisible to it, so a watcher
    script reports ``media_busy`` / ``media_idle`` over ``pycmd`` and the countdown is held while
    such media plays.

    Args:
        timer: The pending step, held while media plays.
        arm: How each side is armed (the plugin's own arming decision).
    """

    def __init__(self, timer: FlipTimer, arm: Arming) -> None:
        self._timer = timer
        self._arm = arm
        # True while the reviewer webview reports HTML5 media playing.
        self.media_busy = False
        # True from the moment a [sound:] clip starts until it ends: av_player pops a clip off
        # its own queue the instant it starts, so that queue is empty while the clip plays —
        # this flag is what still reports it as playing in between.
        self._clip_busy = False

    def playing(self) -> bool:
        """Anything still plays: template media, or a clip playing/queued in ``av_player``."""
        return self.media_busy or self._clip_busy or anki_compat.audio_still_playing()

    def on_clip_started(self, *_args: Any) -> None:
        """``av_player`` started a clip: the side is busy until it ends."""
        self._clip_busy = True

    def on_question_sounds(self, card: Any, sounds: Any) -> None:
        """The question is about to play ``sounds``: arm now only when it plays none."""
        self._new_side(card, sounds, "question")

    def on_answer_sounds(self, card: Any, sounds: Any) -> None:
        """The answer is about to play ``sounds``: arm now only when it plays none."""
        self._new_side(card, sounds, "answer")

    def on_audio_end(self, *_args: Any) -> None:
        """A clip finished: arm the side waited on, once nothing else plays."""
        if self._timer.enter_cancelled:
            return
        # The queue reports what is left to start, excluding the clip that just ended — so
        # check it before clearing this clip's own busy flag.
        if anki_compat.audio_still_playing():
            return  # more clips queued; arm only once they drain
        self._clip_busy = False
        if self.playing():
            return  # HTML5 media still playing; arm only when all are done
        self.arm_pending_side()

    def on_media_busy(self, _data: dict[str, Any], _context: Any) -> None:
        """Template-JS audio started: hold any pending countdown until it finishes.

        Deliberately not a cancel: an Enter-cancelled side stays cancelled, and the held side
        is kept so ``media_idle`` knows what to re-arm.
        """
        self.media_busy = True
        self._timer.hold()

    def on_media_idle(self, _data: dict[str, Any], _context: Any) -> None:
        """Template-JS audio finished: arm the held side (counts the delay from now)."""
        self.media_busy = False
        if self._timer.enter_cancelled or self._timer.armed:
            return
        if self._clip_busy or anki_compat.audio_still_playing():
            return  # a [sound:] clip is playing or queued; on_audio_end arms once it drains
        self.arm_pending_side()

    def arm_pending_side(self) -> None:
        """Arm the shown side if it is the one waited on (its audio just finished)."""
        card = anki_compat.current_card()
        if card is None:
            return
        side = anki_compat.reviewer_side()
        arm = self._arm.get(side) if side else None
        if arm is not None and side == self._timer.pending_side:
            arm(card)

    def _new_side(self, card: Any, sounds: Any, side: str) -> None:
        # A new side is presented: the previous side's Enter cancel is over, and its HTML5
        # media died with its DOM (detached elements cannot reach the document-level
        # listeners), so the side starts "not busy" — the watcher re-reports if it autoplays.
        self._timer.new_side(side)
        self.media_busy = False
        self._clip_busy = False
        if not sounds:
            self._arm[side](card)
