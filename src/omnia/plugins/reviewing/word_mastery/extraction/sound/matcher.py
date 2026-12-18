"""Which audio file of a Sound field is one item's (:class:`ClipMatcher`).

Pure: no ``aqt``/``anki`` imports. A Sound field holds several clips (``[sound:bounce_back.mp3]``,
``<audio src="rally.ogg">``, or bare file names); a round plays only the asked item's. A file is
the item's when the item's words are WHOLE consecutive words of its name: the name's stem is cut
into words at every character that is not a letter (``bounce-back_2.mp3`` → ``bounce``, ``back``),
the item likewise, compared without case. So the item ``note`` never matches a file named ``noted``, and a space in
the item matches a ``-`` or ``_`` in the name. Of several files that match, the tightest (fewest
other words in its name) wins, then the first.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from omnia.core.language.notes.audio_tag import AudioTag

#: The audio files a Sound field may name.
AUDIO_EXTENSIONS = frozenset({"mp3", "wav", "ogg", "m4a", "opus", "flac"})
_SOUND = re.compile(r"\[sound:([^\]]+)\]", re.IGNORECASE)
_BARE = re.compile(
    r"[^\s\"'<>\[\]]+\.(?:" + "|".join(sorted(AUDIO_EXTENSIONS)) + r")\b", re.I
)
_WORD = re.compile(r"[^\W\d_]+", re.UNICODE)


class ClipMatcher:
    """Finds an item's clip among a Sound field's files."""

    @staticmethod
    def files(field: str) -> list[str]:
        """The audio file names ``field`` holds, in order, once each."""
        value = field or ""
        found = [*_SOUND.findall(value), *AudioTag.sources(value)]
        rest = _SOUND.sub(" ", value)
        rest = re.sub(r"<[^>]*>", " ", rest)
        found += _BARE.findall(rest)
        names = [name.strip() for name in found if _is_audio(name)]
        return list(dict.fromkeys(name for name in names if name))

    @staticmethod
    def words(text: str) -> list[str]:
        """``text``'s words, compared without case: runs of letters."""
        return [word.casefold() for word in _WORD.findall(text or "")]

    def match(self, answer: str, field: str) -> str:
        """The file of ``field`` that is ``answer``'s; ``""`` when none is."""
        wanted = self.words(answer)
        if not wanted:
            return ""
        best, best_extra = "", None
        for name in self.files(field):
            stem = self.words(PurePosixPath(name).stem)
            if not _contains_run(stem, wanted):
                continue
            extra = len(stem) - len(wanted)
            if best_extra is None or extra < best_extra:
                best, best_extra = name, extra
        return best


def _is_audio(name: str) -> bool:
    return PurePosixPath(name.strip()).suffix.lower().lstrip(".") in AUDIO_EXTENSIONS


def _contains_run(words: list[str], run: list[str]) -> bool:
    """``run`` appears in ``words`` as consecutive whole words."""
    size = len(run)
    return any(words[i : i + size] == run for i in range(len(words) - size + 1))
