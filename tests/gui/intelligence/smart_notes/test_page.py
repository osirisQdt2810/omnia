"""Smart Notes' page in its pane: Cancel drops unsaved changes, and a return refreshes providers.

Cancel keeps the note type that was on screen: the page is drawn again as saved, on it.

Built with ``__new__`` and the fields these methods read: the controllers it assembles are
covered by ``test_dialog_deps.py``.
"""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.system import anki_compat  # noqa: E402
from omnia.gui.intelligence.smart_notes.controllers.config import (  # noqa: E402
    ConfigController,
)
from omnia.gui.intelligence.smart_notes.page import SmartNotesPage  # noqa: E402


def _page() -> SmartNotesPage:
    page = SmartNotesPage.__new__(SmartNotesPage)
    page.drawn = []
    page.pushed = []
    page._host = types.SimpleNamespace(set_html=page.drawn.append)
    page._ctx = types.SimpleNamespace(
        eval_js=page.pushed.append, catalog=lambda: {"providers": ["gemini"]}
    )
    page._document = lambda note_type: f"<p>{note_type} as saved</p>"
    page._tools_payload = lambda: [{"name": "cloze"}]
    return page


class TestInItsPane:
    def test_cancel_draws_the_page_again_as_saved_on_the_note_type_shown(self):
        page = _page()

        page._discard("Verbs")

        assert page.drawn == ["<p>Verbs as saved</p>"]

    def test_the_cancel_op_names_the_note_type_on_screen(self):
        cancelled: list[str] = []
        controller = ConfigController(types.SimpleNamespace(), reject=cancelled.append)

        controller.ops()["cancel"]({"note_type": "Verbs"})
        controller.ops()["cancel"]({})

        assert cancelled == ["Verbs", ""]

    def test_shown_again_it_re_offers_the_providers_and_tools_as_they_now_stand(self):
        # The tools too: another feature's tool comes and goes with its switch (Phrase Check's
        # "Phrase fix"), set in its own pane while this one was hidden.
        page = _page()

        page.shown()

        assert page.pushed == [
            "window.__snCatalogRefreshed("
            + json.dumps({"providers": ["gemini"]})
            + ");",
            "window.__snToolsRefreshed(" + json.dumps([{"name": "cloze"}]) + ");",
        ]


class TestTheNoteTypeItIsDrawnOn:
    """The page is baked on the note type asked for, else on the collection's first."""

    @pytest.fixture
    def page(self, monkeypatch) -> SmartNotesPage:
        monkeypatch.setattr(
            anki_compat, "note_type_names", lambda: ["Basic", "Verbs", "Vocab"]
        )
        page = SmartNotesPage.__new__(SmartNotesPage)
        page._config = types.SimpleNamespace(
            load_payload_for=lambda note_type: {"note_type": note_type}
        )
        return page

    def test_the_note_type_asked_for(self, page):
        assert page._initial_state("Verbs")["note_type"] == "Verbs"

    @pytest.mark.parametrize("asked", ["", "Deleted meanwhile"])
    def test_the_first_when_none_or_one_that_is_gone_is_asked_for(self, page, asked):
        assert page._initial_state(asked) == {
            "note_types": ["Basic", "Verbs", "Vocab"],
            "note_type": "Basic",
        }
