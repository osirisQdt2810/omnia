"""What the learner asked for (:class:`FilmRequest`). Pure."""

from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, Picture

#: Where lines come from.
MODEL, TRACK, FILE, NONE = "model", "track", "file", "none"


@dataclass(frozen=True)
class LineSource:
    """Where one language's lines come from.

    Attributes:
        kind: :data:`MODEL` (a speech model writes the English, a text model the Vietnamese),
            :data:`TRACK` (inside the film), :data:`FILE` or :data:`NONE`.
        track: The track's number in the film, for :data:`TRACK`.
        path: The subtitle file, for :data:`FILE`.
    """

    kind: str
    track: int = -1
    path: Optional[Path] = None


@dataclass(frozen=True)
class FilmRequest:
    """One film, or one podcast episode, to add.

    Attributes:
        film: The film, as probed.
        name: What the learner calls it: the deck and the cards say so.
        sound: The number of the sound track to use.
        english: Where the English lines come from; never :data:`NONE`.
        vietnamese: Where the Vietnamese ones do.
        picture: How the picture is written; None: the sound alone.
        start: Where to begin, in seconds of the film.
        end: Where to stop, or None: at its end.
        compare: Whether a speech model also hears every clip, to compare it with the subtitle.
        named: Whether a text model gives each scene a title and says what is happening in it.
    """

    film: FilmInfo
    name: str
    sound: int
    english: LineSource
    vietnamese: LineSource
    picture: Optional[Picture] = None
    start: float = 0.0
    end: Optional[float] = None
    compare: bool = True
    named: bool = True

    @property
    def until(self) -> float:
        """Where it stops, in seconds of the film."""
        return min(self.end or self.film.duration, self.film.duration)

    @property
    def talk(self) -> bool:
        """Whether it is a podcast: a file with no picture, whose parts are not scenes."""
        return self.film.video < 0

    @property
    def slug(self) -> str:
        """The name as the notes' IDs and the clips' files carry it: plain ASCII."""
        return slug_of(self.name)


def slug_of(name: str) -> str:
    """``name`` in lower-case ASCII words with dashes; a name with none gets a short code."""
    plain = unicodedata.normalize("NFKD", name.replace("đ", "d").replace("Đ", "D"))
    slug = re.sub(r"[^a-z0-9]+", "-", plain.encode("ascii", "ignore").decode().lower())
    slug = slug.strip("-")[:60].strip("-")
    return slug or "film-" + hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
