"""One film made into scenes, and the scenes the learner keeps made into notes.

- ``request``: :class:`FilmRequest`, what the learner asked for, and :class:`LineSource`.
- ``sources``: :class:`SourceFinder`, the subtitles a film has beside or inside it.
- ``draft``: :class:`FilmDraft`, the scenes made and checked, not in the collection yet.
- ``job``: :class:`FilmJob`, the work from the film to the draft (off the Qt thread).
- ``notes``: :class:`FilmNotes`, the draft written as a deck, one undo step.
- ``waiting``: :class:`WaitingFilms`, the drafts put aside until they are added.
- ``service``: :class:`AddFilmService`, the running feature.
"""
