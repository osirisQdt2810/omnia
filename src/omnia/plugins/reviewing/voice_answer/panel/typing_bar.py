"""The bar the items of a card's back are typed in, built from ``gui/reviewing/voice_answer/web``
(pure).

When "Answer the items by" is Keyboard on this computer (TODO 78), the back shows this bar where
it would open the microphone. :class:`TypingBar` builds its statements: drawn once Anki has put
the back in ``#qa`` (:meth:`~.view.VoiceView.after_render`), its words handed over as JSON, and
Anki's comparison of what was typed made ready for the page (:meth:`TypingBar.comparison`).
The judging is the back listener's; the keys, Anki's (held while the bar has them).

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import json
import re

import omnia.gui.reviewing.voice_answer as _gui
from omnia.gui.shell.kit.assets import ScriptSections, read_asset
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

_JS = ScriptSections(_gui.__file__, "web", "typed.js")
#: The bar's look (inside ``#qa``, centred under the card).
CSS = read_asset(_gui.__file__, "web", "typed.css")
#: Anki's comparison names its parts by id (``typeans``, ``typearrow``): the back of a typing card
#: has its own, which Answer Grading measures, so the bar's copy goes by class instead.
_IDS = re.compile(r"""\bid=(["']?)(typeans|typearrow)\1""")
_AS_CLASS = {"typeans": "omnia-typed-compare", "typearrow": "omnia-typed-arrow"}


class TypingBar:
    """Builds the typing bar's statements for the card webview."""

    @staticmethod
    def show_js(placeholder: str, title: str) -> str:
        """Draw the bar under the back and give it the keys; one already drawn is kept as it
        is (what is typed in it stays)."""
        bar = {"placeholder": placeholder, "title": title}
        return VoiceView.after_render(_JS["SHOW"].replace("__BAR__", json.dumps(bar)))

    @staticmethod
    def remove_js() -> str:
        """Take the bar off the page."""
        return _JS["REMOVE"]

    @staticmethod
    def comparison(html: str) -> str:
        """Anki's comparison ``html`` as the bar shows it: its ids made classes, so the back
        of a typing card keeps the only ``#typeans`` (Answer Grading measures that one).
        """
        return _IDS.sub(lambda m: f'class="{_AS_CLASS[m.group(2)]}"', html)
