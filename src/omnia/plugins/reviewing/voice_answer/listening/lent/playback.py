"""Clips said one after another through Anki's player, then what comes next: :class:`ClipQueue`.

A lent turn says its prompt before it listens, and its verdict (with the pause) before it hands
the answer back. Anki's player says when each clip ends (``av_player_did_end_playing``); the
queue is over once nothing is left in it. A clip that never reports its end (a player that
failed) does not hold the turn forever: :data:`TIMEOUT_MS` after it started, the turn goes on
anyway. The timeout is per clip, so a long queue is never cut short while it still plays.

No ``aqt`` import: the player and the timer are reached through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Optional

from omnia.core.system import anki_compat

#: The longest one clip may hold a turn before it goes on.
TIMEOUT_MS = 20_000
#: Anki's hook fired after each clip.
_ENDED = "av_player_did_end_playing"


class ClipQueue:
    """Plays a queue of audio files, then calls back once, when all have ended.

    Args:
        play: Plays the files, in order, in place of what was playing.
        still_playing: Whether Anki's player still has clips to play.
        timer: ``(milliseconds, callback)``, a one-shot timer on the main thread.
    """

    def __init__(
        self,
        play: Callable[[list[str]], None] = anki_compat.play_audio_files,
        still_playing: Callable[[], bool] = anki_compat.audio_still_playing,
        timer: Callable[[int, Callable[[], None]], None] = anki_compat.single_shot,
    ) -> None:
        self._play = play
        self._still_playing = still_playing
        self._timer = timer
        self._then: Optional[Callable[[], None]] = None
        self._token = 0
        #: The clip playing now: a timer armed for an earlier one does nothing.
        self._clip = 0

    def play(self, paths: Sequence[str], then: Callable[[], None]) -> None:
        """Say ``paths`` in order, then call ``then`` (at once when there are none)."""
        self.cancel()
        if not paths:
            then()
            return
        self._token += 1
        self._then = then
        anki_compat.subscribe_hook(_ENDED, self._ended)
        self._arm()
        self._play(list(paths))

    def cancel(self) -> None:
        """Forget the queue's callback; what plays goes on, unheard by the turn."""
        self._token += 1
        if self._then is not None:
            anki_compat.unsubscribe_hook(_ENDED, self._ended)
        self._then = None

    def _arm(self) -> None:
        """Give the clip that starts now :data:`TIMEOUT_MS` to end."""
        self._clip += 1
        token, clip = self._token, self._clip
        self._timer(TIMEOUT_MS, lambda: self._finish(token, clip))

    def _ended(self, *_args: Any) -> None:
        if self._still_playing():
            self._arm()
        else:
            self._finish(self._token, self._clip)

    def _finish(self, token: int, clip: int) -> None:
        if token != self._token or clip != self._clip or self._then is None:
            return
        then = self._then
        self._then = None
        anki_compat.unsubscribe_hook(_ENDED, self._ended)
        then()
