"""Two languages' lines matched by time (:class:`TranslationPairing`). Pure.

A film's Vietnamese subtitle is cut in other places than its English one: one line may cover two,
or half of one. Each Vietnamese line goes to the English line it shares most time with, so none is
shown twice and none is lost while something is said under it.
"""

from __future__ import annotations

from bisect import bisect_left
from collections import defaultdict
from collections.abc import Sequence
from dataclasses import replace

from omnia.plugins.samples.sample.movie_listening.scene.fields.film_line import FilmLine

#: A translation that shares less of its own time than this belongs to nothing said here.
_LEAST_SHARE = 0.25


class TranslationPairing:
    """Puts translated lines under the lines they translate."""

    def pair(
        self, lines: Sequence[FilmLine], translated: Sequence[FilmLine]
    ) -> list[FilmLine]:
        """``lines`` (in time order), each with the translations said at its time."""
        starts = [line.start for line in lines]
        under: dict[int, list[str]] = defaultdict(list)
        for other in translated:
            near = bisect_left(starts, other.end)
            best, shared = -1, 0.0
            for index in range(max(0, near - 8), near):
                line = lines[index]
                overlap = min(line.end, other.end) - max(line.start, other.start)
                if overlap > shared:
                    best, shared = index, overlap
            if best >= 0 and shared >= _LEAST_SHARE * (other.end - other.start):
                under[best].append(other.text)
        return [
            replace(line, vi=" ".join(under[index])) if index in under else line
            for index, line in enumerate(lines)
        ]
