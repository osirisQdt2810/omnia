"""Note Maintenance's page in its pane: its document, and the ops it answers (NoteMaintenancePage).

No Qt: the page is built over a stand-in host and form; what the form decides is tested in
``test_form``.
"""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.system import anki_compat  # noqa: E402
from omnia.gui.editing.note_maintenance.page import (  # noqa: E402
    CollectionNoteTypes,
    NoteMaintenancePage,
    build_note_maintenance_html,
)
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402


class _Form:
    def __init__(self, saved: dict) -> None:
        self.saved = saved
        self.asked: list = []

    def payload(self) -> dict:
        return {
            "noteTypes": {
                "collection": ["Vocab </script>"],
                "chosen": [],
                "missing": [],
            }
        }

    def note_type(self, name: str) -> dict:
        self.asked.append(("note_type", name))
        return {"name": name, "tasks": []}

    def save(self, edit, *, before_write=None):
        self.asked.append(("save", edit))
        if before_write is not None and self.saved.get("saved"):
            before_write({"note_types": {}})
        return self.saved


@pytest.fixture
def built(monkeypatch):
    forms: list[_Form] = []
    answers = {"save": {"saved": True}}

    def read(_self):
        forms.append(_Form(answers["save"]))
        return forms[-1]

    monkeypatch.setattr(NoteMaintenancePage, "_read", read)
    drawn: list[str] = []
    saved: list[bool] = []
    written: list = []
    page = NoteMaintenancePage(
        types.SimpleNamespace(),
        FrameHost(
            eval_js=lambda _js: None, set_html=drawn.append, parent_widget=lambda: None
        ),
        on_saved=lambda: saved.append(True),
        before_write=written.append,
    )
    return types.SimpleNamespace(
        page=page, forms=forms, drawn=drawn, saved=saved, written=written
    )


def _baked(document: str) -> dict:
    """The payload a drawn document carries."""
    baked = document.split("window.__NM = ", 1)[1].split(";\n", 1)[0]
    return json.loads(baked.replace("<\\/", "</"))


class TestItsOps:
    def test_it_answers_its_ops(self, built):
        assert set(built.page.ops()) == {"note_type", "save", "revert"}

    def test_a_note_types_tasks_are_the_forms(self, built):
        assert built.page.ops()["note_type"]({"name": "Vocab"}) == {
            "name": "Vocab",
            "tasks": [],
        }

    def test_a_save_reads_again_and_re_applies_without_a_redraw(self, built):
        answer = built.page.ops()["save"]({"edit": {"chosen": ["Vocab"]}})

        assert answer == {"saved": True}
        assert built.forms[0].asked == [("save", {"chosen": ["Vocab"]})]
        assert len(built.forms) == 2 and built.saved == [True]
        # The page stays as the learner left it: saving as it changes, it is never redrawn.
        assert built.drawn == []

    def test_what_a_save_writes_is_handed_over_for_the_windows_undo(self, built):
        built.page.ops()["save"]({"edit": {}})

        assert built.written == [{"note_types": {}}]

    def test_a_save_that_fails_changes_nothing(self, built):
        built.forms[0].saved = {"error": "db is locked"}

        assert built.page.ops()["save"]({"edit": {}}) == {"error": "db is locked"}
        assert built.drawn == [] and built.saved == [] and len(built.forms) == 1

    def test_revert_draws_it_anew(self, built):
        assert built.page.ops()["revert"]({}) == {}
        assert len(built.forms) == 2 and len(built.drawn) == 1

    def test_revert_draws_it_on_the_note_type_that_was_on_screen(self, built):
        built.page.ops()["revert"]({"note_type": "Vocab"})
        built.page.ops()["revert"]({})

        assert [_baked(document)["shown"] for document in built.drawn] == ["Vocab", ""]


class TestItsDocument:
    def test_the_payload_is_baked_in_and_cannot_end_the_script(self):
        html = build_note_maintenance_html(
            {"noteTypes": {"collection": ["Vocab </script>"]}}, dark=True
        )
        baked = html.split("window.__NM = ", 1)[1].split(";\n", 1)[0]

        assert "omnia-dark" in html and "</script>" not in baked
        assert json.loads(baked.replace("<\\/", "</"))["noteTypes"]["collection"] == [
            "Vocab </script>"
        ]

    def test_it_carries_the_shared_note_type_list(self):
        html = build_note_maintenance_html({}, dark=False)

        assert "function noteTypeList(" in html and ".ntl-item" in html

    def test_it_carries_the_shared_saving_as_it_changes(self):
        html = build_note_maintenance_html({}, dark=False)

        assert "function omniaAutoSave(" in html


class TestTheCollection:
    def test_what_cannot_be_read_reads_as_nothing(self, monkeypatch):
        def fail(*_args):
            raise RuntimeError("no collection")

        monkeypatch.setattr(anki_compat, "note_type_names", fail)
        monkeypatch.setattr(anki_compat, "note_type_field_names", fail)

        assert CollectionNoteTypes.note_types() == []
        assert CollectionNoteTypes.fields("Vocab") == []

    def test_the_window_shell_hosts_the_same_page(self):
        from omnia.gui.editing.note_maintenance import dialog as panel

        assert panel.NoteMaintenanceSettingsDialog.__name__ == (
            "NoteMaintenanceSettingsDialog"
        )
        assert panel.NoteMaintenancePage is NoteMaintenancePage


class TestTheWindowOfItsOwn:
    """Saving as it changes, the window stays open; closed, it is re-applied once it saved."""

    @pytest.mark.parametrize(("wrote", "result"), [(True, 1), (False, 0)])
    def test_it_closes_as_accepted_once_anything_was_saved(
        self, monkeypatch, wrote, result
    ):
        from omnia.gui.editing.note_maintenance import dialog as window_module

        ended: list[int] = []
        monkeypatch.setattr(
            window_module.WebDialog,
            "done",
            lambda _self, r: ended.append(r),
            raising=False,
        )
        window = window_module.NoteMaintenanceSettingsDialog.__new__(
            window_module.NoteMaintenanceSettingsDialog
        )
        window._wrote = False
        if wrote:
            window._saved()

        window.done(0)

        assert ended == [result]

    def test_closing_it_first_saves_what_still_waits(self):
        from omnia.gui.editing.note_maintenance import dialog as window_module

        assert window_module._FLUSH_THEN_CLOSE.startswith("window.omniaFlush(")
        assert "'close'" in window_module._FLUSH_THEN_CLOSE
