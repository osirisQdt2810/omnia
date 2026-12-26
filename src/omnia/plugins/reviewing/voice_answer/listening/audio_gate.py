"""When the side on screen has finished playing its own audio (glue over Anki's signals).

Hands-free listening must not record the card itself, on the question (an answer) or on the
answer (moving on by voice, :mod:`.answer_side`). It waits on the same signals Auto Flip's
``wait_for_audio`` arms on, and reads them the same way:

* ``reviewer_will_play_question_sounds(card, sounds)`` / ``reviewer_will_play_answer_sounds``:
  a new side is shown (the previous side's template media died with its DOM);
* ``av_player_will_play_tags(tags, side, reviewer)``: Anki's FINAL list for ``side`` — fired
  after every ``reviewer_will_play_*_sounds`` handler (e.g. the verdict announcer's prepend),
  right before ``av_player`` plays it — decides whether the side plays any ``[sound:]`` at all
  (TODO 45; reading the per-plugin list from ``reviewer_will_play_*_sounds`` instead would see
  an empty list and quiet too early whenever autoplay is off and another plugin only adds its
  clips to the final one);
* ``av_player_did_end_playing``: a clip ended, and the side is quiet once ``av_player``'s queue
  is empty too (``anki_compat.audio_still_playing``), since the hook fires per clip;
* the shared HTML5 media watcher (:mod:`omnia.core.reviewer.media_watch`): ``media_busy`` /
  ``media_idle`` for audio the template plays itself.

On top of Auto Flip's, ``av_player_will_play``: a clip starting AFTER the side was shown (the
learner pressed R to hear the question again) makes the side busy again, so a listen that has
not heard speech yet stands down until it ends.

**The card's audio, or Omnia's** (ADR-156). On the back Omnia speaks through the same player: a
tone or a clip for right and wrong, the prompt, the word read back. :attr:`QuestionAudioGate.quiet`
says that nothing plays at all, :attr:`QuestionAudioGate.card_quiet` that nothing of the *card's*
does. Omnia's side is the one that is declared: the back names each file just before it plays it
(:meth:`QuestionAudioGate.own_clip`), and the clip the player then starts under that name is
Omnia's, that once. Everything else is the card's, however it was started: a ``[sound:]`` tag, a
replay with R or a replay button, the template's own HTML5 audio (which never passes through the
player), another feature's clip. So a way of playing nobody thought of shuts the microphone; it
never leaves it open. The verdict said in front of a side's sounds is not declared either: the
answer field keeps its own wait for it.

The plugin feeds the hooks and pycmd ops in; each listener (the question's controller, the
answer side's listener) is told through the two callbacks it gave :meth:`QuestionAudioGate.subscribe`.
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
        # The file Omnia is about to play (``""``: none), and whether what plays now is it.
        self._claimed = ""
        self._own = False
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

    @property
    def card_quiet(self) -> bool:
        """Nothing of the CARD's own is playing: silence, or a clip of Omnia's."""
        return not self._media_busy and (self._own or self.quiet)

    def own_clip(self, path: str) -> None:
        """Omnia is about to play ``path`` through Anki's player: that clip is not the card's."""
        self._claimed = path

    # --- what the plugin feeds in -----------------------------------------------------------
    def question_sounds(self, _card: Any, sounds: Any) -> None:
        """A question side is shown (``sounds`` is per-plugin, not Anki's final list for it).

        Busy is decided from :meth:`on_will_play_tags` instead (TODO 45): this only resets the
        template-media flag, since the previous side's own ``<audio>``/``<video>`` died with its
        page (the watcher re-reports if the new side autoplays).
        """
        self._media_busy = False

    def answer_sounds(self, card: Any, sounds: Any) -> None:
        """An answer side is shown: read exactly as a question's."""
        self.question_sounds(card, sounds)

    def on_will_play_tags(self, tags: Any, side: Any, _context: Any) -> None:
        """Anki's FINAL list for ``side``: busy only when it will actually play something.

        Fired after every ``reviewer_will_play_*_sounds`` handler has had its turn, so a side
        another plugin (e.g. Voice Answer's own verdict) prepended clips to is correctly seen as
        busy, whatever order the plugins subscribed in.
        """
        if side in ("question", "answer"):
            self._av_busy = bool(tags)
            self._own, self._claimed = False, ""

    def clip_started(self, tag: Any = None, *_args: Any) -> None:
        """``av_player`` started a clip: Omnia's when it is the file just named, or what a
        headset's switch puts in front of it (a silence, the file still queued)."""
        queued = self._still_playing()
        named = str(getattr(tag, "filename", "")) == self._claimed
        self._own = bool(self._claimed) and (named or queued)
        if named or not queued:
            self._claimed = ""
        self._av_busy = True
        self._busied()

    def clip_ended(self, *_args: Any) -> None:
        """``av_player`` finished a clip: quiet once its queue is empty too."""
        if self._still_playing():
            return
        self._av_busy = self._own = False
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
