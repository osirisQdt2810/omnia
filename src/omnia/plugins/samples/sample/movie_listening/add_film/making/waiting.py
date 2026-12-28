"""The films whose scenes are made and not added yet (:class:`WaitingFilms`). Pure.

Making them takes minutes, so closing the window does not throw them away: they wait on the shelf
until they are added, dropped there, or Anki closes the profile.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Optional

from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import FilmDraft


class WaitingFilms:
    """The drafts put aside, one for each film."""

    def __init__(self) -> None:
        self._drafts: dict[str, FilmDraft] = {}

    def __iter__(self) -> Iterator[FilmDraft]:
        return iter(tuple(self._drafts.values()))

    def put(self, draft: FilmDraft) -> None:
        """Keep ``draft``, in the place of an older one of the same film."""
        self.drop(draft.request.name)
        self._drafts[draft.request.name] = draft

    def take(self, name: str) -> Optional[FilmDraft]:
        """Hand the draft of the film ``name`` over: it waits here no more."""
        return self._drafts.pop(name, None)

    def drop(self, name: str) -> None:
        """Throw the draft of the film ``name`` away."""
        draft = self.take(name)
        if draft is not None:
            draft.discard()

    def clear(self) -> None:
        """Throw all of them away."""
        for name in tuple(self._drafts):
            self.drop(name)
