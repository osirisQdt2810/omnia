"""Stand-ins for the tests of Add Tapes: old notes, a tool that reads sounds, models."""

from __future__ import annotations

from collections.abc import Sequence
from pathlib import Path

from omnia.core.intelligence.providers.stt.provider import Transcript
from omnia.plugins.samples.sample.dictation_notebook.add_tapes.reading import (
    OldLine,
    OldTape,
)
from tests.plugins.samples.sample.movie_listening.add_film.fakes import (
    levels,
    write_wav,
)

#: "A", a sentence, "B", a sentence.
SPOKEN = [(1.0, 1.4), (2.0, 3.6), (4.4, 4.7), (5.4, 7.0)]
LINES = (
    OldLine("A", "The waiter's carrying a tray.", "Người phục vụ đang bưng khay."),
    OldLine("B", "Some chairs are being stacked.", "Mấy chiếc ghế đang được xếp."),
)
HEARD = "A. The waiter's carrying a tray. B. Some chairs are being stacked."


def old_tape(number: int = 1, **more) -> OldTape:
    values = {"photo": f"{number}.jpg", "answer": "A", "lines": LINES, **more}
    return OldTape(number, f"Set 9 Test 02: {number}", f"{number}.mp3", **values)


class Tool:
    """Reads every sound as :data:`SPOKEN`, one named in ``flat`` as silence."""

    def __init__(self, flat: Sequence[str] = ()) -> None:
        self.flat, self.asked = flat, []

    def sounds(self, requests, on_done=lambda _n: None):
        self.asked.append(len(requests))
        found = []
        for request in requests:
            write_wav(request.wav, 8)
            found.append(levels(8, [] if request.film.name in self.flat else SPOKEN))
        return found


class Ear:
    """A speech model that says ``replies`` one after another, then the script."""

    def __init__(self, *replies) -> None:
        self.replies, self.heard = list(replies), 0

    def transcribe(self, audio, *, mime="audio/wav", language=""):
        self.heard += 1
        reply = self.replies.pop(0) if self.replies else HEARD
        if isinstance(reply, Exception):
            raise reply
        return Transcript(reply)


class Writer:
    """A text model with one answer."""

    def __init__(self, reply) -> None:
        self.reply = reply

    def generate_text(self, prompt, *, system):
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def sounds_in(folder: Path, *numbers: int) -> Path:
    """A media folder with the sounds of the tapes ``numbers``."""
    folder.mkdir(exist_ok=True)
    for number in numbers:
        (folder / f"{number}.mp3").write_bytes(b"x")
    return folder
