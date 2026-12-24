"""The note's item fields folded on the back while it asks for an item (:class:`ItemBlocks`,
pure).

"Hide" (``done_hide_items``, on the row of "Fields whose items move on"): the fold opens with
the items step itself, in the same step as its bar (the typing bar, or listening for an item),
never at the flip: while the verdict, its clip, the card's own audio and Say it again still run,
everything on the back stays in view. Then each block the card template marks
``data-omnia-field="<field>"`` for a field the note has items in folds into a small "Show
<field>" button, styled like the AnkiVocabulary card's Note button, and whatever else the
template marks as giving the field away (``data-omnia-field-also="<field>"``, a follower) is
hidden with it, with no button of its own; a click shows that field's blocks and followers.
Each new bar of the step folds again, catching up with the page as it is then (a block the
template moved, copied or redrew), a field shown by a click staying shown. The seconds set
beside it (``done_hide_seconds``) after the step's first bar they all show by themselves, and
stay shown for the rest of the card; a right item, the answer given after "Tries at most", or
leaving the card shows them sooner. A template with no mark shows everything, as before.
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
        # This back's blocks showed by themselves: its next bars leave them shown.
        self._expanded = False
        # Which back a running timer was started on: one of an earlier back does nothing.
        self._back = 0

    def fold(self, done: DoneSetup) -> None:
        """Fold the blocks of ``done``'s item fields, once the back is drawn, when it hides
        them ("Hide") and the note has items. Called as the items step opens its bar, each
        time it does: blocks folded already are left as they are. The first one starts the clock
        that shows them (the setup's ``hide_ms``)."""
        if self._expanded or not (done.hide and done.items and done.item_fields):
            return
        labels = {
            name: t("Show {field}", "Hiện {field}", field=name)
            for name in done.item_fields
        }
        spec = json.dumps({"labels": labels, "css": CSS})
        self._run_js(VoiceView.after_render(_JS["FOLD"].replace("__SPEC__", spec)))
        if not self._folded:
            self._folded = True
            back = self._back
            self._single_shot(done.hide_ms, lambda: self._expand(back))

    def _expand(self, back: int) -> None:
        """The time is up on ``back``: its blocks show by themselves, for the rest of it."""
        if back == self._back and self._folded:
            self._show()
            self._expanded = True

    def unfold(self) -> None:
        """The items step is over (moving on, or another card): every folded block shows again,
        and the next back starts afresh."""
        self._back += 1
        self._expanded = False
        self._show()

    def _show(self) -> None:
        """Show every folded block again (nothing to do when none is)."""
        if not self._folded:
            return
        self._folded = False
        self._run_js(_JS["UNFOLD"])
