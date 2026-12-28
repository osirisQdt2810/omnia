"""The Add a film window.

- ``window``: :class:`AddFilmWindow`, its steps and the work between them.
- ``form``: :class:`FilmForm`, what is chosen: the request, what stands in its way, what it comes to.
- ``options``: :class:`Options`, the choices of one row, and :class:`LineOptions`, a language's.
- ``part``: :class:`FilmPart`, from where to where, and :class:`Estimate`, how many scenes that is.
- ``sheet``: :class:`SceneSheet`, the scenes made, what the sound check found, the ticks.
- ``stills``: :class:`FilmPictures`, what there is to see of a film and its scenes.
- ``wording``: :class:`Wording`, a film's words and a podcast's.
- ``shelf``: :class:`ShelfWindow`, My films: one picture a film.
- ``web/``: the page's own steps, in the cinema (``../web/cinema.css``).
"""

from __future__ import annotations

from omnia.gui.samples.sample.movie_listening.add_film.window import AddFilmWindow

__all__ = ["AddFilmWindow"]
