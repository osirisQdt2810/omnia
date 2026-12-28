"""The page of a maker window (:func:`maker_html`): the shared frame in a window's own look.

Pure: no ``aqt``/``anki``.
"""

from __future__ import annotations

import base64
from dataclasses import dataclass

from omnia.gui.shell.kit.assets import (
    read_asset,
    read_assets,
    with_i18n,
    with_sender,
    with_tokens,
)

#: The shared script, in order: a view is written with what stands in ``frame.js``.
_SCRIPTS = ["frame.js", "work.js", "clip.js"]


@dataclass(frozen=True)
class MakerLook:
    """How one window looks and what its page does.

    Attributes:
        name: The class its page wears.
        css: Its sheet: it sets the frame's colours (``--mk-…``) and draws its own steps.
        js: Its script: the views, and the ``new OmniaMaker(…)`` that shows them.
        ground: The colour behind the page, there before it is drawn.
        dark: Whether it is a dark room. A look is the same in both of Anki's themes.
    """

    name: str
    css: str
    js: str
    ground: str
    dark: bool = False


def maker_html(look: MakerLook) -> str:
    """The complete page of ``look``."""
    return read_asset(__file__, "web", "page.html").format(
        theme="omnia-dark" if look.dark else "omnia-light",
        look=look.name,
        css=with_tokens(read_asset(__file__, "web", "frame.css") + "\n" + look.css),
        js=with_i18n(with_sender(maker_script(look.js))),
    )


def maker_script(js: str) -> str:
    """A window's script ``js`` with the shared one it is written with in front of it."""
    return read_assets(__file__, "web", names=_SCRIPTS) + "\n" + js


def as_data_url(data: bytes, mime: str) -> str:
    """``data`` as an address a page can show; ``""`` for none."""
    if not data:
        return ""
    return f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
