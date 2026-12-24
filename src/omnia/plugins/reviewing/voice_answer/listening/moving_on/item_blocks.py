"""The note's item fields folded on the back while it asks for an item (:class:`ItemBlocks`,
pure).

"Hide" (``done_hide_items``, on the row of "Fields whose items move on"): the fold opens with
the items step itself, in the same step as its bar (the typing bar, or listening for an item),
never at the flip: while the verdict, its clip, the card's own audio and Say it again still run,
everything on the back stays in view. Then the block of each field the note has items in folds
into a small "Show <field>" button, styled like the AnkiVocabulary card's Note button, and
whatever hides with it (the field's other places, and what "Hide with them" names) is hidden
too, with no button of its own; a click shows that field's blocks and followers. Both are marked
in the card template, by Omnia (:mod:`...cards.item_marks`). Each new bar of the step folds
again, catching up with the page as it is then (a block the template moved, copied or redrew), a
field shown by a click staying shown. The seconds set beside it (``done_hide_seconds``) after
the step's first bar they all show by themselves, and stay shown for the rest of the card; a
right item, the answer given after "Tries at most", or leaving the card shows them sooner. What
round 2 hides is folded from round 1's first bar, and its clock starts with its own.
The snippets are ``gui/reviewing/voice_answer/web/folded.js``; the back listener says when.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from typing import Any

import omnia.gui.reviewing.voice_answer as _gui
from omnia.core.language.i18n import t
from omnia.gui.shell.kit.assets import ScriptSections, read_asset
from omnia.plugins.reviewing.voice_answer.listening.answer_side import DoneSetup
from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

_JS = ScriptSections(_gui.__file__, "web", "folded.js")
#: The folded block's and its button's look, put on the page by the first fold.
CSS = read_asset(_gui.__file__, "web", "folded.css")


class ItemBlocks:
    """Folds and shows the item fields' blocks of the back on screen.

    Args:
        run_js: Runs a statement in the card webview (the reviewer bridge's ``eval``).
        single_shot: ``(ms, callback)``: runs ``callback`` once after ``ms`` (the bridge's).
    """

    def __init__(
        self,
        run_js: Callable[[str], None],
        single_shot: Callable[[int, Callable[[], None]], Any],
    ) -> None:
        self._run_js = run_js
        self._single_shot = single_shot
        # Something was folded on the back on screen, and not shown again yet.
        self._folded = False
        # This round's blocks showed by themselves: its next bars leave them shown.
        self._expanded = False
        # The clock that shows them runs, or has run, for the round on screen.
        self._timed = False
        # What stays folded when it runs out: the fields of the round to come.
        self._later: tuple[str, ...] = ()
        # Which round a running timer was started on: one of an earlier round does nothing.
        self._round = 0

    def fold(self, done: DoneSetup, later: tuple[str, ...] = ()) -> None:
        """Fold the blocks of ``done``'s item fields, once the back is drawn, when it hides
        them ("Hide") and the note has items. Called as the items step opens its bar, each
        time it does: blocks folded already are left as they are. The first one starts the clock
        that shows them (the setup's ``hide_ms``). ``later``: the fields of a round to come, folded
        until it is over."""
        self._later = later
        now = () if self._expanded else self._hidden(done)
        self._draw((*now, *later))
        if now and not self._timed:
            self._timed = True
            shown_in = self._round
            self._single_shot(done.hide_ms, lambda: self._expand(shown_in))

    def next_round(self, done: DoneSetup) -> None:
        """The next round begins: only what it hides (``done``) stays folded, on a clock of its
        own."""
        self._start_round()
        if self._folded:
            self._keep(self._hidden(done))

    @staticmethod
    def _hidden(done: DoneSetup) -> tuple[str, ...]:
        """The fields ``done`` hides: with "Hide", those the note has items in."""
        return done.item_fields if done.hide and done.items else ()

    def _draw(self, names: tuple[str, ...]) -> None:
        """Fold the blocks of ``names`` and show every other one (none: nothing is done)."""
        if not names:
            return
        labels = {name: t("Show {field}", "Hiện {field}", field=name) for name in names}
        spec = json.dumps({"labels": labels, "css": CSS})
        self._run_js(VoiceView.after_render(_JS["FOLD"].replace("__SPEC__", spec)))
        self._folded = True

    def _keep(self, names: tuple[str, ...]) -> None:
        """Only the blocks of ``names`` stay folded."""
        if names:
            self._draw(names)
        else:
            self._show()

    def _expand(self, shown_in: int) -> None:
        """The time is up in the round ``shown_in``: its blocks show by themselves, for the
        rest of it."""
        if shown_in == self._round and self._folded:
            self._expanded = True
            self._keep(self._later)

    def _start_round(self) -> None:
        self._round += 1
        self._expanded = self._timed = False

    def unfold(self) -> None:
        """The items step is over (moving on, or another card): every folded block shows again,
        and the next back starts afresh."""
        self._start_round()
        self._show()

    def _show(self) -> None:
        """Show every folded block again (nothing to do when none is)."""
        if not self._folded:
            return
        self._folded = False
        self._run_js(_JS["UNFOLD"])
