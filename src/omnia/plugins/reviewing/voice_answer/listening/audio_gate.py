"""When the side on screen has finished playing its own audio (glue over Anki's signals).

Hands-free listening must not record the card itself, on the question (an answer) or on the
answer (a "done", :mod:`.done`). It waits on the same signals Auto Flip's
``wait_for_audio`` arms on, and reads them the same way:

* ``reviewer_will_play_question_sounds(card, sounds)`` and
  ``reviewer_will_play_answer_sounds``: whether the side plays any ``[sound:]``;
* ``av_player_did_end_playing``: a clip ended, and the side is quiet once ``av_player``'s queue
  is empty too (``anki_compat.audio_still_playing``), since the hook fires per clip;
* the shared HTML5 media watcher (:mod:`omnia.core.reviewer.media_watch`): ``media_busy`` /
  ``media_idle`` for audio the template plays itself.

On top of Auto Flip's, ``av_player_will_play``: a clip starting AFTER the side was shown (the
learner pressed R to hear the question again) makes the side busy again, so a listen that has
not heard speech yet stands down until it ends.

The plugin feeds the hooks and pycmd ops in; each listener (the question's controller, the
answer's "done") is told through the two callbacks it gave :meth:`QuestionAudioGate.subscribe`.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.system import anki_compat


class QuestionAudioGate:
    """Tracks whether the card's own audio is playing, and says when that changes.

    Args:
        still_playing: Whether ``av_player`` still has clips queued (Anki's, by default).
    """

    def __init__(self, still_playing: Optional[Callable[[], bool]] = None) -> None:
        self._still_playing = still_playing or anki_compat.audio_still_playing
        self._av_busy = False
        self._media_busy = False
        self._subscribers: list[tuple[Callable[[], None], Callable[[], None]]] = []

    def subscribe(
        self, on_quiet: Callable[[], None], on_busy: Callable[[], None]
    ) -> None:
        """Also call ``on_quiet`` whenever the audio ends, ``on_busy`` whenever it starts."""
        self._subscribers.append((on_quiet, on_busy))

    @property
    def quiet(self) -> bool:
        """Nothing of the card's own is playing (no clip, no template audio, nothing queued)."""
        return not self._av_busy and not self._media_busy and not self._still_playing()

    # --- what the plugin feeds in -----------------------------------------------------------
    def question_sounds(self, _card: Any, sounds: Any) -> None:
        """A question is about to play ``sounds`` (empty when it plays none)."""
        self._av_busy = bool(sounds)
        # The previous side's template audio died with its page (the watcher re-reports).
        self._media_busy = False

    def answer_sounds(self, card: Any, sounds: Any) -> None:
        """An answer is about to play ``sounds``: read exactly as a question's."""
        self.question_sounds(card, sounds)

    def clip_started(self, *_args: Any) -> None:
        """``av_player`` started a clip."""
        self._av_busy = True
        self._busied()

    def clip_ended(self, *_args: Any) -> None:
        """``av_player`` finished a clip: quiet once its queue is empty too."""
        if self._still_playing():
            return
        self._av_busy = False
        self._quieted()

    def media_busy(self, _data: Any = None, _context: Any = None) -> None:
        """The template's own ``<audio>``/``<video>`` started (the watcher's pycmd op)."""
        self._media_busy = True
        self._busied()

    def media_idle(self, _data: Any = None, _context: Any = None) -> None:
        """Everything the template played has stopped (the watcher's pycmd op)."""
        self._media_busy = False
        self._quieted()

    def _busied(self) -> None:
        for _on_quiet, on_busy in list(self._subscribers):
            on_busy()

    def _quieted(self) -> None:
        if self.quiet:
            for on_quiet, _on_busy in list(self._subscribers):
                on_quiet()
