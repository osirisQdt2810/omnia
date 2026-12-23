"""The note's item fields folded on the back while it waits for an item (:class:`ItemBlocks`,
pure).

"Hide them until moved on" (``done_hide_items``, on the row of "Fields whose items move on"):
while the back listens for an item (or waits for one typed), each block the card template marks
``data-omnia-field="<field>"`` for a field the note has items in folds into a small "Show
<field>" button, styled like the AnkiVocabulary card's Note button; a click shows that block.
A right item, the answer given after "Tries at most", or leaving the card shows them all again.
A template with no marked block shows everything, as before. The snippets are
``gui/reviewing/voice_answer/web/folded.js``; the back listener says when.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import json
from collections.abc import Callable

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
    """

    def __init__(self, run_js: Callable[[str], None]) -> None:
        self._run_js = run_js
        # Something was folded on the back on screen, and not shown again yet.
        self._folded = False

    def fold(self, done: DoneSetup) -> None:
        """Fold the blocks of ``done``'s item fields, once the back is drawn, when it hides
        them ("Hide them until moved on") and the note has items."""
        if not (done.hide and done.items and done.item_fields):
            return
        labels = {
            name: t("Show {field}", "Hiện {field}", field=name)
            for name in done.item_fields
        }
        spec = json.dumps({"labels": labels, "css": CSS})
        self._run_js(VoiceView.after_render(_JS["FOLD"].replace("__SPEC__", spec)))
        self._folded = True

    def unfold(self) -> None:
        """Show every folded block again (nothing to do when none is)."""
        if not self._folded:
            return
        self._folded = False
        self._run_js(_JS["UNFOLD"])
