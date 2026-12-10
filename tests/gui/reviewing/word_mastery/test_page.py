"""Memory Stages' page in its pane: its document, and the ops it answers (page.MemoryStagesPage).

No Qt: the page is built over a stand-in host and form; what the form decides is tested in
``test_form``.
"""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.gui.reviewing.word_mastery import page as page_module  # noqa: E402
from omnia.gui.reviewing.word_mastery.page import (  # noqa: E402
    MemoryStagesPage,
    build_memory_stages_html,
)
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402


class _Form:
    """A form that answers what a test says, and records what it was asked."""

    def __init__(self, saved: dict) -> None:
        self.saved = saved
        self.asked: list = []

    def payload(self, language: str) -> dict:
        return {"language": language, "ui": {"heading": "Memory Stages </script>"}}

    def note_type(self, name: str, language: str) -> dict:
        self.asked.append(("note_type", name, language))
        return {"name": name}

    def checks(self, name, state, language):
        self.asked.append(("checks", name, state, language))
        return ["a warning"]

    def help(self, kind, target, language, shown=None):
        self.asked.append(("help", kind, target, shown))
        return {"html": "<p>x</p>"}

    def save(self, edit, language, *, before_write=None):
        self.asked.append(("save", edit))
        if before_write is not None and self.saved.get("saved"):
            before_write({"note_types": {}})
        return self.saved


def _baked(document: str) -> dict:
    """The payload a drawn document carries."""
    baked = document.split("window.__MS = ", 1)[1].split(";\n", 1)[0]
    return json.loads(baked.replace("<\\/", "</"))


@pytest.fixture
def built(monkeypatch):
    """The page, its host's redraws, its save callbacks, and the forms it read."""
    forms: list[_Form] = []
    answers = {"save": {"saved": True}}

    def read(_self):
        forms.append(_Form(answers["save"]))
        return forms[-1]

    monkeypatch.setattr(MemoryStagesPage, "_read", read)
    drawn: list[str] = []
    saved: list[bool] = []
    written: list = []
    page = MemoryStagesPage(
        types.SimpleNamespace(),
        FrameHost(
            eval_js=lambda _js: None,
            set_html=drawn.append,
            parent_widget=lambda: None,
        ),
        on_saved=lambda: saved.append(True),
        before_write=written.append,
    )
    return types.SimpleNamespace(
        page=page,
        forms=forms,
        drawn=drawn,
        saved=saved,
        answers=answers,
        written=written,
    )


class TestItsOps:
    def test_it_answers_its_ops(self, built):
        assert set(built.page.ops()) == {
            "note_type",
            "checks",
            "help",
            "guide-link",
            "save",
            "revert",
            "preview",
        }

    def test_a_note_types_editor_and_its_check_are_the_forms(self, built):
        ops = built.page.ops()

        assert ops["note_type"]({"name": "Vocab"}) == {"name": "Vocab"}
        assert ops["checks"]({"name": "Vocab", "state": {"roles": {}}}) == ["a warning"]
        assert ops["help"]({"kind": "setting", "target": "hold_below", "shown": 3}) == {
            "html": "<p>x</p>"
        }
        assert built.forms[0].asked[1][2] == {"roles": {}}

    def test_a_save_reads_the_settings_again_and_re_applies_without_a_redraw(
        self, built
    ):
        answer = built.page.ops()["save"]({"edit": {"chosen": []}})

        assert answer == {"saved": True}
        assert built.forms[0].asked == [("save", {"chosen": []})]
        assert len(built.forms) == 2 and built.saved == [True]
        # The page stays as the learner left it: saving as it changes, it is never redrawn.
        assert built.drawn == []

    def test_what_a_save_writes_is_handed_over_for_the_windows_undo(self, built):
        built.page.ops()["save"]({"edit": {}})

        assert built.written == [{"note_types": {}}]

    def test_a_refused_save_changes_nothing(self, built):
        built.forms[0].saved = {"error": "Not saved — Vocab: no main card type."}

        answer = built.page.ops()["save"]({"edit": {}})

        assert answer == {"error": "Not saved — Vocab: no main card type."}
        assert built.drawn == [] and built.saved == [] and built.written == []
        assert len(built.forms) == 1

    def test_revert_draws_it_anew_from_what_is_stored(self, built):
        assert built.page.ops()["revert"]({}) == {}

        assert len(built.forms) == 2 and len(built.drawn) == 1

    def test_revert_draws_it_on_the_note_type_that_was_on_screen(self, built):
        built.page.ops()["revert"]({"note_type": "Vocab"})
        built.page.ops()["revert"]({})

        assert [_baked(document)["shown"] for document in built.drawn] == ["Vocab", ""]


class _Session:
    """Anki's previewer as a test says it opens; every card it was asked to show."""

    def __init__(self, error=None) -> None:
        self.error = error
        self.shown: list = []

    def show(self, card, plan):
        if self.error is not None:
            raise self.error
        self.shown.append((card.id, plan))
        return "resilient"


class TestThePreview:
    @staticmethod
    def _wire(built, cards, session):
        asked = []

        def preview_card(name, template, avoid=0):
            asked.append(avoid)
            return cards.pop(0) if cards else None

        built.page._inspector = types.SimpleNamespace(preview_card=preview_card)
        built.page._preview = session
        built.forms[0].preview_plan = lambda *args, **kwargs: ("plan", args, kwargs)
        return asked

    def test_each_press_opens_another_random_card_in_anki_s_previewer(self, built):
        session = _Session()
        cards = [types.SimpleNamespace(id=5), types.SimpleNamespace(id=9)]
        asked = self._wire(built, cards, session)
        op = built.page.ops()["preview"]
        data = {"name": "Vocab", "template": "Typing", "form": "cue", "front": None}

        assert op(data) == {"answer": "resilient"}
        assert op(data) == {"answer": "resilient"}

        assert asked == [0, 5]  # the second press avoids the card just shown
        assert [card for card, _plan in session.shown] == [5, 9]
        _tag, args, kwargs = session.shown[0][1]
        assert args[:2] == ("Vocab", "Typing") and kwargs["form"] == "cue"

    def test_no_card_or_no_previewer_is_said(self, built):
        self._wire(built, [], _Session())
        assert "error" in built.page.ops()["preview"]({"template": "Typing"})

        self._wire(built, [types.SimpleNamespace(id=5)], _Session(AttributeError()))
        assert "error" in built.page.ops()["preview"]({"template": "Typing"})


class TestItsTermsAreTheSharedGlossarys:
    """A term's link, and the Terms button, open the shared glossary in the guide viewer."""

    _HREF = "../glossary/README.md#stage"

    def test_in_the_settings_window_it_is_read_over_the_pane(self, monkeypatch):
        monkeypatch.setattr(MemoryStagesPage, "_read", lambda _self: _Form({}))
        followed: list = []
        page = MemoryStagesPage(
            types.SimpleNamespace(),
            FrameHost(
                eval_js=lambda _js: None,
                set_html=lambda _html: None,
                parent_widget=lambda: None,
                show_guide_link=lambda path, href: followed.append((path, href)),
            ),
        )

        assert page.ops()["guide-link"]({"href": self._HREF}) == {}
        # Read from Memory Stages' guide page, as that guide's own links are.
        assert followed == [("memory-stages/README.md", self._HREF)]

    def test_in_a_window_of_its_own_a_guide_window_opens_beside_it(
        self, built, monkeypatch
    ):
        from omnia.gui.shell.guides import dialog as guide_dialog

        opened: list = []
        monkeypatch.setattr(
            guide_dialog,
            "open_guide_link",
            lambda path, href, parent: opened.append((path, href, parent)),
        )

        assert built.page.ops()["guide-link"]({"href": self._HREF}) == {}
        assert opened == [("memory-stages/README.md", self._HREF, None)]


class TestItsDocument:
    def test_the_payload_is_baked_in_and_cannot_end_the_script(self):
        html = build_memory_stages_html(
            {"ui": {"heading": "Memory Stages </script>"}}, dark=True
        )
        baked = html.split("window.__MS = ", 1)[1].split(";\n", 1)[0]

        assert "omnia-dark" in html and "</script>" not in baked
        assert json.loads(baked.replace("<\\/", "</"))["ui"]["heading"].endswith(
            "</script>"
        )

    def test_it_is_drawn_on_the_tokens_in_its_hue(self):
        html = build_memory_stages_html({}, dark=False)

        assert "--accent" in html and 'data-hue="' in html
        assert "function t(" in html  # the page speaks Omnia's language

    def test_it_carries_the_shared_saving_as_it_changes(self):
        html = build_memory_stages_html({}, dark=False)

        assert "function omniaAutoSave(" in html

    def test_the_window_shell_hosts_the_same_page(self):
        from omnia.gui.reviewing.word_mastery import dialog

        assert dialog.WordMasteryDialog.__name__ == "WordMasteryDialog"
        assert page_module.MemoryStagesPage is dialog.MemoryStagesPage


class TestTheWindowOfItsOwn:
    """Saving as it changes, the window stays open; closed, it is re-applied once it saved."""

    @pytest.mark.parametrize(("wrote", "result"), [(True, 1), (False, 0)])
    def test_it_closes_as_accepted_once_anything_was_saved(
        self, monkeypatch, wrote, result
    ):
        from omnia.gui.reviewing.word_mastery import dialog as window_module

        ended: list[int] = []
        monkeypatch.setattr(
            window_module.WebDialog,
            "done",
            lambda _self, r: ended.append(r),
            raising=False,
        )
        window = window_module.WordMasteryDialog.__new__(
            window_module.WordMasteryDialog
        )
        window._wrote = False
        if wrote:
            window._saved()

        window.done(0)

        assert ended == [result]

    def test_closing_it_first_saves_what_still_waits(self):
        from omnia.gui.reviewing.word_mastery import dialog as window_module

        assert window_module._FLUSH_THEN_CLOSE.startswith("window.omniaFlush(")
        assert "'close'" in window_module._FLUSH_THEN_CLOSE
