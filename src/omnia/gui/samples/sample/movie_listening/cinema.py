"""The cinema (:func:`cinema`): the look of the windows that work on films, dark in both of Anki's
themes. Pure.

Add a film, My films and Complete older scenes stand in the same room: its colours, its curtain and its
screen are ``web/cinema.css``; what a window has of its own comes after it.
"""

from __future__ import annotations

from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.kit.maker import MakerLook

#: The dark of the room, there before the page is drawn.
_GROUND = "#2b0d14"


def cinema(css: str, js: str) -> MakerLook:
    """A window in the cinema, with its own sheet ``css`` and script ``js``."""
    room = read_asset(__file__, "web", "cinema.css")
    return MakerLook("cinema", room + "\n" + css, js, _GROUND, dark=True)
