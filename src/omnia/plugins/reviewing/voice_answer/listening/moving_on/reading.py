"""What Omnia still says once the microphone is open again (:class:`ReadingAloud`, ADR-156).

With "Speak as soon as ✓ or ✗ shows", the back does not wait for its own words: a take is judged,
the listen for the next one opens at once, and the tone or the clip, the word read back and the
prompt of round 2 go on under it, one after another. This is that run. It knows nothing of the
listen: the listener (:class:`~.listener.BackListener`) starts it and ends it, and a take never
hears of its clips ending.

How a run ends:

* **it is said to the end**: Auto Flip, held while an item is said, is let go;
* **the learner speaks** (the listen confirmed speech, never a mere noise), a take with words is
  judged, or a press: :meth:`ReadingAloud.stop` cuts the clip and drops the rest;
* **the card's own audio starts**: :meth:`ReadingAloud.hand_over` gives back what was not said yet,
  for the listener to say once that audio has ended, as it always has;
* **the card goes, or the back is paused**: what is left is dropped, and a clip still being made
  is never said.

A clip that ends late (Anki's player reports a stopped clip a moment after) moves a run on only
while the run waits for one of its own.

No ``aqt`` import: clips go through the speaker, pauses through the timer handed in.
"""

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial
from pathlib import Path
from typing import Any, Optional

from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.listening.items_aloud import Step
from omnia.plugins.reviewing.voice_answer.listening.items_aloud.setup import PAUSE
from omnia.plugins.reviewing.voice_answer.listening.moving_on.speaker import (
    BackSpeaker,
)


class ReadingAloud:
    """Says a run of steps while the microphone listens.

    Args:
        speaker: Makes and plays the back's own clips, and holds Auto Flip.
        done: How the back listens for an item now (its language and sounds).
        timer: ``(milliseconds, callback)``, a one-shot timer on the main thread.
        here: Whether the back the run is about is still on screen.
    """

    def __init__(
        self,
        speaker: BackSpeaker,
        *,
        done: Callable[[], DoneSetup],
        timer: Callable[[int, Callable[[], None]], Any],
        here: Callable[[], bool],
    ) -> None:
        self._speaker = speaker
        self._done = done
        self._timer = timer
        self._here = here
        self._steps: list[Step] = []
        self._on = False
        # One of its clips plays: its end moves the run on.
        self._playing = False
        # Which run a pause or a clip being made belongs to: a late one of another does nothing.
        self._run = 0

    @property
    def on(self) -> bool:
        """Whether something is still being said, or about to be."""
        return self._on

    def begin(self, steps: Sequence[Step], *, said: bool) -> None:
        """Say ``steps`` in turn, after the clip already playing when ``said``."""
        self._run += 1
        self._steps = list(steps)
        self._on = True
        self._playing = said
        if not said:
            self._next()

    def clip_ended(self) -> None:
        """Nothing plays any more: the next step, when it was one of the run's clips."""
        if self._on and self._playing:
            self._playing = False
            self._next()

    def stop(self) -> None:
        """The learner speaks (or asked for quiet): cut the clip, drop what is left."""
        if self._on:
            self.hand_over()
            self._speaker.stop()
            self._speaker.release()

    def hand_over(self) -> list[Step]:
        """End the run where it is, its clip and Auto Flip's hold left alone; what was not said
        yet."""
        left, self._steps = self._steps, []
        self._run += 1
        self._on = self._playing = False
        return left

    def _next(self) -> None:
        if not self._here():
            self.hand_over()  # its card is going or gone: leaving it stops the rest
            return
        if not self._steps:
            self._on = False
            self._speaker.release()
            return
        step = self._steps.pop(0)
        if step.kind == PAUSE:
            self._timer(step.ms, partial(self._paused, self._run))
        else:
            self._speaker.make(step, self._done(), partial(self._ready, self._run))

    def _paused(self, run: int) -> None:
        if run == self._run:
            self._next()

    def _ready(self, run: int, clip: Optional[Path]) -> None:
        """The step's clip is ready (None: there is none): play it, or go on without it."""
        if run != self._run:
            return
        if not self._here():
            self.hand_over()
            return
        # Before the clip starts: the player may say so at once.
        self._playing = clip is not None
        if clip is None or not self._speaker.play(str(clip)):
            self._playing = False
            self._next()
