"""Clips said one after another through Anki's player, then what comes next: :class:`ClipQueue`.

A lent turn says its prompt before it listens, and its verdict (with the pause) before it hands
the answer back. Anki's player says when each clip ends (``av_player_did_end_playing``); the
queue is over once nothing is left in it. A clip that never reports its end (a player that
failed) does not hold the turn forever: :data:`TIMEOUT_MS` later it goes on anyway.

No ``aqt`` import: the player and the timer are reached through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from typing import Any, Optional

from omnia.core.system import anki_compat

#: The longest a queue of clips may hold a turn before it goes on.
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

    def play(self, paths: Sequence[str], then: Callable[[], None]) -> None:
        """Say ``paths`` in order, then call ``then`` (at once when there are none)."""
        self.cancel()
        if not paths:
            then()
            return
        self._token += 1
        token = self._token
        self._then = then
        anki_compat.subscribe_hook(_ENDED, self._ended)
        self._timer(TIMEOUT_MS, lambda: self._finish(token))
        self._play(list(paths))

    def cancel(self) -> None:
        """Forget the queue's callback; what plays goes on, unheard by the turn."""
        self._token += 1
        if self._then is not None:
            anki_compat.unsubscribe_hook(_ENDED, self._ended)
        self._then = None

    def _ended(self, *_args: Any) -> None:
        if not self._still_playing():
            self._finish(self._token)

    def _finish(self, token: int) -> None:
        if token != self._token or self._then is None:
            return
        then = self._then
        self._then = None
        anki_compat.unsubscribe_hook(_ENDED, self._ended)
        then()
