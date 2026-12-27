"""The page's messages about a line said: :class:`LineRecorder`.

``omnia:scene_shadowing:<op>``, a template contract (append-only), each with ``card_id``:

* ``line {index, line}``: a line is asked now (:meth:`~..measuring.SpokenLine.of`);
* ``record {index, line}``: record it, until a pause or ``stop {}``; ``drop {}`` forgets it;
* ``play {}``: play the last take.

The microphone is Voice Answer's, through the practice it publishes: this computer's choice, its
noise handling and its pause. The page hears ``omniaScene.take({type: "take", index, state})``:
``listening``, ``recording`` once somebody speaks, ``nothing`` when nobody did, ``failed``, and what
:class:`~.measurer.TakeMeasurer` says of the take. Imports Anki only through ``anki_compat``.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any, Optional

from omnia.core.components import services
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.speech.pronunciation import TakeFile
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.movie_listening.scene.page import SceneLink
from omnia.plugins.samples.sample.movie_listening.shadowing.measuring import SpokenLine
from omnia.plugins.samples.sample.movie_listening.shadowing.reviewer.measurer import (
    PRACTICE,
    TakeMeasurer,
)

logger = get_logger("sample_library")

Reply = dict[str, Any]


class LineRecorder:
    """Records the line the page asks, and plays the take back.

    Args:
        link: The scene on screen.
        measurer: Hears the take.
        take: Holds it.
    """

    def __init__(self, link: SceneLink, measurer: TakeMeasurer, take: TakeFile) -> None:
        self._link = link
        self._measurer = measurer
        self._take = take
        self._release: Optional[Callable[[], None]] = None
        #: Counts the recordings, so one that was dropped is no news.
        self._number = 0

    def handlers(self) -> dict[str, Callable[[dict[str, Any], Any], Reply]]:
        """The ops, by name."""
        return {
            "line": self.on_line,
            "record": self.on_record,
            "stop": self.on_stop,
            "drop": self.on_drop,
            "play": self.on_play,
        }

    def on_line(self, data: dict[str, Any], context: Any) -> Reply:
        """A line is asked."""
        card = self._link.card(data, context)
        if card is None:
            return {"ok": False}
        self._ask(data)
        self._measurer.wake(card)
        return {"ok": True}

    def on_record(self, data: dict[str, Any], context: Any) -> Reply:
        """Record the line from now on."""
        card = self._link.card(data, context)
        practice: Any = services.lookup(PRACTICE)
        if card is None or practice is None:
            return {"ok": False}
        index = self._ask(data)
        self.drop()
        number = self._number
        anki_compat.stop_card_audio()

        def report(update: dict[str, Any]) -> None:
            if number != self._number:
                return
            if update.get("done"):
                self._over(card, index, update)
            elif update.get("phase") in ("listening", "recording"):
                self._link.tell("take", index=index, state=update["phase"])

        self._release = practice.record(report)
        return {"ok": True}

    def _over(self, card: Any, index: int, update: dict[str, Any]) -> None:
        self._release = None
        if not self._link.shows(int(card.id)):
            return
        if update.get("error"):
            self._link.tell(
                "take", index=index, state="failed", error=str(update["error"])
            )
        elif not update.get("audio"):
            self._link.tell("take", index=index, state="nothing")
        else:
            self._measurer.measure(card, index, update["audio"])

    def on_stop(self, _data: dict[str, Any], _context: Any) -> Reply:
        """The learner has said it."""
        if self._release is not None:
            self._release()
        return {"ok": True}

    def on_drop(self, _data: dict[str, Any], _context: Any) -> Reply:
        """The line was left, or plays again: what is being recorded is forgotten."""
        self.drop()
        return {"ok": True}

    def on_play(self, data: dict[str, Any], context: Any) -> Reply:
        """Play the last take, in place of whatever plays."""
        card = self._link.card(data, context)
        if card is None or not self._take.holds(int(card.id)):
            return {"ok": False}
        anki_compat.play_audio_files([self._take.path])
        return {"ok": True}

    def drop(self) -> None:
        """Forget the recording under way, if any."""
        self._number += 1
        release, self._release = self._release, None
        practice: Any = services.lookup(PRACTICE)
        if release is not None and practice is not None:
            practice.cancel()

    def forget(self, *_args: Any) -> None:
        """Another card, or none: nothing is recorded, kept or measured any more."""
        self.drop()
        self._measurer.forget()

    def _ask(self, data: dict[str, Any]) -> int:
        index = data.get("index")
        index = index if isinstance(index, int) else -1
        self._measurer.ask(index, SpokenLine.of(data.get("line")))
        return index
