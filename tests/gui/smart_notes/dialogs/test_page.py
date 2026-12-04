"""Smart Notes' page in its pane: Cancel drops unsaved changes, and a return refreshes providers.

Built with ``__new__`` and the fields these methods read: the controllers it assembles are
covered by ``test_dialog_deps.py``.
"""

from __future__ import annotations

import json
import types

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.smart_notes.dialogs.page import SmartNotesPage  # noqa: E402


def _page() -> SmartNotesPage:
    page = SmartNotesPage.__new__(SmartNotesPage)
    page.drawn = []
    page.pushed = []
    page._host = types.SimpleNamespace(set_html=page.drawn.append)
    page._ctx = types.SimpleNamespace(
        eval_js=page.pushed.append, catalog=lambda: {"providers": ["gemini"]}
    )
    page.html = lambda: "<p>as saved</p>"
    return page


class TestInItsPane:
    def test_cancel_draws_the_page_again_as_saved(self):
        page = _page()

        page._discard()

        assert page.drawn == ["<p>as saved</p>"]

    def test_shown_again_it_re_offers_the_providers_as_they_now_stand(self):
        page = _page()

        page.shown()

        assert page.pushed == [
            "window.__snCatalogRefreshed("
            + json.dumps({"providers": ["gemini"]})
            + ");"
        ]
