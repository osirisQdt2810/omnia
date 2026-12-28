"""The bar the items of a card's back are typed in, built from ``gui/reviewing/voice_answer/web``
(pure).

When "Answer the items by" is Keyboard on this computer (TODO 78), the back shows this bar where
it would open the microphone. :class:`TypingBar` builds its statements: drawn once Anki has put
the back in ``#qa`` (:meth:`~.view.VoiceView.after_render`), its words handed over as JSON, and
Anki's comparison of what was typed made ready for the page (:meth:`TypingBar.comparison`).
:class:`BarOnPage` is the one on the page now. While it has the keyboard, Anki's typing keys are
held, so Space, Enter and the digits never answer the card; Esc in the bar gives them back. The
judging is the back listener's; :class:`TypedItems` is the bar for the cue a take answers, and what
it is told of the text typed in it.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Sequence
from html import escape
from typing import Any, ClassVar

import omnia.gui.reviewing.voice_answer as _gui
from omnia.gui.shell.kit.assets import ScriptSections, read_asset
from omnia.plugins.reviewing.voice_answer.listening.answer_side.cue import Cue, Outcome
from omnia.plugins.reviewing.voice_answer.listening.answer_side.setup import DoneSetup
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView
from omnia.plugins.reviewing.voice_answer.reviewer.bridge import ReviewerBridge

_JS = ScriptSections(_gui.__file__, "web", "typed.js")
#: The bar's look (inside ``#qa``, centred under the card).
CSS = read_asset(_gui.__file__, "web", "typed.css")
#: Anki's comparison names its parts by id (``typeans``, ``typearrow``): the back of a typing card
#: has its own, which Answer Grading measures, so the bar's copy goes by class instead.
_IDS = re.compile(r"""\bid=(["']?)(typeans|typearrow)\1""")
_AS_CLASS = {"typeans": "omnia-typed-compare", "typearrow": "omnia-typed-arrow"}


def _coloured(word: str, right: bool) -> str:
    """``word`` in the colour Anki's comparison gives right or wrong letters."""
    return f'<span class="{"typeGood" if right else "typeBad"}">{escape(word)}</span>'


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
    def of_list(marks: Sequence[tuple[str, bool]], given: str = "") -> str:
        """Each word of a typed list in Anki's own colours: green (True) or red, with the answer
        ``given`` once the tries ran out under them, as Anki writes one."""
        words = ", ".join(_coloured(word, right) for word, right in marks)
        arrow = f'<br><span class="{_AS_CLASS["typearrow"]}">&darr;</span><br>'
        under = f"{arrow}{_coloured(given, True)}" if given else ""
        return f'<code class="{_AS_CLASS["typeans"]}">{words}{under}</code>'

    @staticmethod
    def comparison(html: str) -> str:
        """Anki's comparison ``html`` as the bar shows it: its ids made classes, so the back
        of a typing card keeps the only ``#typeans`` (Answer Grading measures that one).
        """
        return _IDS.sub(lambda m: f'class="{_AS_CLASS[m.group(2)]}"', html)


class BarOnPage:
    """The typing bar of the back on screen, and Anki's typing keys while it has them.

    Args:
        run_js: Runs a statement in the card webview.
        hold_keys: Keeps the reviewer's typing keys from Anki, or gives them back.
    """

    def __init__(
        self, run_js: Callable[[str], None], hold_keys: Callable[[bool], None]
    ) -> None:
        self._run_js = run_js
        self._hold = hold_keys
        self._up = self._held = False

    @property
    def up(self) -> bool:
        """Whether the bar is on the page."""
        return self._up

    def show(self, placeholder: str, title: str, *, anew: bool = False) -> None:
        """Draw it; one already drawn keeps what is typed in it, unless ``anew``."""
        if anew and self._up:
            self._run_js(TypingBar.remove_js())
        self._up = True
        self._run_js(TypingBar.show_js(placeholder, title))

    def hold_keys(self, held: bool) -> None:
        """The bar took the keyboard (``held``; never while it is not drawn), or gave it up."""
        held = held and self._up
        if held != self._held:
            self._held = held
            self._hold(held)

    def remove(self) -> None:
        """Take it off the page and give the keys back (nothing when it is not there)."""
        if self._up:
            self._up = False
            self._run_js(TypingBar.remove_js())
        self.hold_keys(False)


class TypedItems(BarOnPage):
    """The typing bar of the back on screen, for the cue a take answers.

    Args:
        bridge: The reviewer operations.
    """

    #: What Enter is told while nothing waits for it.
    REFUSED: ClassVar[dict[str, Any]] = {"ok": False}

    def __init__(self, bridge: ReviewerBridge) -> None:
        super().__init__(bridge.eval, bridge.hold_typing_keys)
        self._bridge = bridge

    def ask(self, cue: Cue, *, anew: bool) -> tuple[str, str]:
        """Show the bar asking for ``cue`` (``anew``: it holds another round's item); its words."""
        words = cue.typing_prompt() if isinstance(cue, DoneSetup) else ("", "")
        self.show(*words, anew=anew)
        return words

    def reply(self, cue: Cue, outcome: Outcome, text: str) -> dict[str, Any]:
        """What the page shows of ``text``, judged as ``outcome``: whether it was right, and
        Anki's comparison of it with the answer given once the tries ran out, else with the item
        nearest to it. Of a list, each word is marked on its own instead."""
        marks = cue.marked(text) if isinstance(cue, DoneSetup) else ()
        given = outcome.item if outcome.revealed else ""
        if marks:
            compare = TypingBar.of_list(marks, given)
        else:
            shown = given
            if not shown and isinstance(cue, DoneSetup):
                shown = cue.closest(text)
            told = self._bridge.compare_typed(shown, text) if shown else ""
            compare = TypingBar.comparison(told)
        return {
            "ok": True,
            "right": outcome.move_on and not outcome.revealed,
            "compare": compare,
        }
