"""Arming once a side's audio has finished: its sounds, and its template's HTML5 media.

Card templates that play audio through their own JS on an HTML5 ``<audio>``/``<video>`` element
(instead of Anki ``[sound:...]`` AV tags) are invisible to ``av_player``, so the wait-for-audio
arming would fire mid-playback. The shared watcher (``core/reviewer/media_watch.py``) reports
``media_busy`` / ``media_idle`` over the ``pycmd`` bridge (routed by the web injector as
``omnia:auto_flip:<op>``); the plugin holds / re-arms its countdown off those events. The watcher
is a core seam because Voice Answer's hands-free listening waits on the same signal.

Whether a side plays anything at all is decided from ``av_player_will_play_tags(tags, side,
reviewer)``, not from ``reviewer_will_play_question_sounds`` / ``reviewer_will_play_answer_sounds``
(TODO 45). Anki fires the latter once per PLUGIN (each gets to inspect/prepend to the list in
turn — e.g. Voice Answer's verdict announcer prepends a spoken clip + pause), and only fires
``av_player_will_play_tags`` once, with the FINAL list, right before ``av_player`` plays it —
after every such handler has run, whatever order they subscribed in. Reading the per-plugin list
instead would arm (and flip/grade) while the verdict is still being said whenever autoplay is off,
since Anki hands an empty list to every ``reviewer_will_play_*_sounds`` handler in that case and
the clips other plugins add are invisible to it. ``on_question_sounds`` / ``on_answer_sounds``
still record which card the side belongs to (the per-plugin hooks are the only ones carrying it).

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
from typing import Any, Optional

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
        side: The side on screen; by default the reviewer's.
        waits: Whether a card's settings wait for its audio: one that does not is left alone.
    """

    def __init__(
        self,
        timer: FlipTimer,
        arm: Arming,
        side: Callable[[], Optional[str]] = lambda: anki_compat.reviewer_side(),
        waits: Callable[[Any], bool] = lambda _card: True,
    ) -> None:
        self._timer = timer
        self._side = side
        self._arm = arm
        self._waits = waits
        # True while the reviewer webview reports HTML5 media playing.
        self.media_busy = False
        # True from the moment a [sound:] clip starts until it ends: av_player pops a clip off
        # its own queue the instant it starts, so that queue is empty while the clip plays —
        # this flag is what still reports it as playing in between.
        self._clip_busy = False
        # The current side's card, recorded off reviewer_will_play_*_sounds (the only hooks that
        # carry it) for on_will_play_tags to arm with, once it sees the final list.
        self._side_card: Any = None

    def playing(self) -> bool:
        """Anything still plays: template media, or a clip playing/queued in ``av_player``."""
        return self.media_busy or self._clip_busy or anki_compat.audio_still_playing()

    def on_clip_started(self, *_args: Any) -> None:
        """``av_player`` started a clip: the side is busy until it ends."""
        self._clip_busy = True

    def on_question_sounds(self, card: Any, sounds: Any) -> None:
        """The question is about to play: record the card (``sounds`` is per-plugin, not final)."""
        self._new_side(card, "question")

    def on_answer_sounds(self, card: Any, sounds: Any) -> None:
        """The answer is about to play: record the card (``sounds`` is per-plugin, not final)."""
        self._new_side(card, "answer")

    def on_will_play_tags(self, tags: Any, side: Any, _context: Any) -> None:
        """Anki's FINAL list for ``side``: arm now only when nothing will actually play.

        Fired after every ``reviewer_will_play_*_sounds`` handler has had its turn — including
        ones that prepend clips (e.g. Voice Answer's spoken verdict) — so this sees what will
        really play, whatever order the plugins subscribed in.
        """
        if side != self._timer.pending_side:
            return
        card = self._side_card
        if card is not None and not tags and self._waits(card):
            self._arm[side](card)

    def on_audio_end(self, *_args: Any) -> None:
        """A clip finished: arm the side waited on, once nothing else plays."""
        if self._timer.enter_cancelled or not self._waiting():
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
        if not self._waiting():
            return
        self.media_busy = True
        self._timer.hold()

    def on_media_idle(self, _data: dict[str, Any], _context: Any) -> None:
        """Template-JS audio finished: arm the held side (counts the delay from now)."""
        self.media_busy = False
        if self._timer.enter_cancelled or self._timer.armed or not self._waiting():
            return
        if self._clip_busy or anki_compat.audio_still_playing():
            return  # a [sound:] clip is playing or queued; on_audio_end arms once it drains
        self.arm_pending_side()

    def arm_pending_side(self) -> None:
        """Arm the shown side if it is the one waited on (its audio just finished)."""
        card = anki_compat.current_card()
        if card is None:
            return
        side = self._side()
        arm = self._arm.get(side) if side else None
        if arm is not None and side == self._timer.pending_side:
            arm(card)

    def _waiting(self) -> bool:
        """Whether the card on screen waits for its audio."""
        card = self._side_card
        return card is None or self._waits(card)

    def _new_side(self, card: Any, side: str) -> None:
        # A new side is presented: the previous side's Enter cancel is over, and its HTML5
        # media died with its DOM (detached elements cannot reach the document-level
        # listeners), so the side starts "not busy" — the watcher re-reports if it autoplays.
        self._timer.new_side(side)
        self.media_busy = False
        self._clip_busy = False
        self._side_card = card
        # on_will_play_tags arms once it sees the FINAL list for this side.
