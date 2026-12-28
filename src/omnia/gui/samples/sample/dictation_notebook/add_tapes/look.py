"""The notebook (:func:`notebook`): the look of the sample's own cards, for the window that makes
their tapes. Light in both of Anki's themes. Pure.

The drawing and the colours are the cards' (``docs/samples/shared/notebook``), which are not shipped
as files of their own; the two fonts are copies of theirs, with their licence (``web/OFL.txt``). They
hold English letters alone, so Vietnamese is written in the computer's own.
"""

from __future__ import annotations

from pathlib import Path

from omnia.core.language.i18n import language
from omnia.gui.shell.kit.assets import read_assets
from omnia.gui.shell.kit.maker import MakerLook, as_data_url

_GROUND = "#fffef7"
_FONTS = {"Tapes Print": "baloo-2.woff2", "Tapes Hand": "patrick-hand.woff2"}
_SHEETS = ["room.css", "book.css"]
_SCRIPTS = ["player.js", "deck-list.js", "doubts.js", "page.js"]


def notebook() -> MakerLook:
    """The window's look and its page's script."""
    faces = "\n".join(
        f'@font-face {{ font-family: "{name}"; src: url({_font(file)}) format("woff2"); }}'
        for name, file in _FONTS.items()
    )
    # The print is the heading's in English alone: half a word in another font reads as an error.
    prints = '"Tapes Print", ' if language() == "en" else ""
    face = f"body.notebook {{ --print: {prints}var(--round); }}"
    return MakerLook(
        "notebook",
        "\n".join([faces, read_assets(__file__, "web", names=_SHEETS), face]),
        read_assets(__file__, "web", names=_SCRIPTS),
        _GROUND,
    )


def _font(file: str) -> str:
    path = Path(__file__).parent / "web" / file
    return as_data_url(path.read_bytes(), "font/woff2")
