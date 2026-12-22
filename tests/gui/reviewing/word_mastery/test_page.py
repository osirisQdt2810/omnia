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

    #: What ``copy`` answers (a test sets it).
    copied: dict = {}

    def copy(self, source, target, language, *, replace, before_write=None):
        self.asked.append(("copy", source, target, replace))
        if before_write is not None and self.copied.get("copied"):
            before_write({"note_types": {}})
        return self.copied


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
            "copy",
            "note_type",
            "checks",
            "rule_check",
            "level_preview",
            "play",
            "help",
            "guide-link",
            "save",
            "revert",
            "journey",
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

    def test_copy_hands_the_form_its_note_types_and_saves_once_copied(
        self, built, monkeypatch
    ):
        monkeypatch.setattr(_Form, "copied", {"copied": "Verbs", "warning": ""})

        answer = built.page.ops()["copy"](
            {"from": "Vocab", "to": "Verbs", "replace": True}
        )

        assert answer == {"copied": "Verbs", "warning": ""}
        assert built.forms[0].asked == [("copy", "Vocab", "Verbs", True)]
        # Read again from what is stored, and the settings window told of the save.
        assert len(built.forms) == 2 and built.saved == [True]
        assert built.written == [{"note_types": {}}]

    def test_a_copy_the_form_refuses_is_answered_as_it_is(self, built, monkeypatch):
        refused = {"error": "Not copied — Verbs: no answer field."}
        monkeypatch.setattr(_Form, "copied", refused)

        answer = built.page.ops()["copy"]({"from": "Vocab", "to": "Verbs"})

        assert answer == refused
        assert built.forms[0].asked == [("copy", "Vocab", "Verbs", False)]
        assert len(built.forms) == 1 and built.saved == [] and built.written == []

    def test_revert_carries_the_notice_the_page_asks_for(self, built):
        built.page.ops()["revert"]({"note_type": "Verbs", "notice": "Copied."})
        built.page.ops()["revert"]({"notice": ["not words"]})

        assert [_baked(document)["notice"] for document in built.drawn] == [
            "Copied.",
            "",
        ]

    def test_revert_keeps_each_note_types_card_template_on_screen(self, built):
        built.page.ops()["revert"]({"note_type": "Vocab", "tabs": {"Vocab": "Recall"}})
        built.page.ops()["revert"]({"tabs": "not a map"})

        assert [_baked(document)["tabs"] for document in built.drawn] == [
            {"Vocab": "Recall"},
            {},
        ]


class _Journey:
    """The journey preview as a test says it opens; what it was built with and asked."""

    made: list = []

    def __init__(self, **kwargs) -> None:
        self.kwargs = kwargs
        self.opened: list = []
        self.closed = 0
        self.answer: object = True
        _Journey.made.append(self)

    def open(self, cover, parent):
        self.opened.append((cover, parent))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    def close(self):
        self.closed += 1


class TestTheJourney:
    @staticmethod
    def _wire(built, monkeypatch, *, cover=True, answer: object = True):
        _Journey.made = []

        class Made(_Journey):
            def __init__(self, **kwargs) -> None:
                super().__init__(**kwargs)
                self.answer = answer

        monkeypatch.setattr(page_module, "JourneyPreview", Made)
        covered: list = []
        built.page._host = FrameHost(
            eval_js=lambda _js: None,
            set_html=built.drawn.append,
            parent_widget=lambda: "window",
            cover=covered.append if cover else None,
        )
        setup = types.SimpleNamespace(
            policy="policy", spec=lambda name: f"spec of {name}" if name else None
        )
        built.forms[0].preview_setup = lambda name, state: (
            setup if name == "Vocab" else None
        )
        built.forms[0].style_names = lambda language: {"fill_blanks": "Fill blanks"}
        built.page._inspector = types.SimpleNamespace(
            preview_card=lambda name, template, avoid=0: (name, template, avoid)
        )
        return covered

    def test_it_covers_the_window_with_the_templates_journey(self, built, monkeypatch):
        covered = self._wire(built, monkeypatch)
        op = built.page.ops()["journey"]

        assert op({"name": "Vocab", "template": "Typing", "state": {}}) == {}

        (journey,) = _Journey.made
        assert journey.kwargs["policy"] == "policy"
        assert journey.kwargs["spec"] == "spec of Typing"
        assert journey.kwargs["pick_card"](7) == ("Vocab", "Typing", 7)
        ((cover, parent),) = journey.opened
        cover("the view")
        assert covered == ["the view"] and parent == "window"

    def test_another_preview_closes_the_one_shown_and_so_does_closing_the_page(
        self, built, monkeypatch
    ):
        self._wire(built, monkeypatch)
        op = built.page.ops()["journey"]
        op({"name": "Vocab", "template": "Typing"})
        op({"name": "Vocab", "template": "Recall"})
        first, second = _Journey.made

        built.page.close()

        assert (first.closed, second.closed) == (1, 1)

    def test_no_card_no_setup_or_no_way_to_cover_is_said(self, built, monkeypatch):
        self._wire(built, monkeypatch, answer=False)
        op = built.page.ops()["journey"]
        assert (
            "No card of Typing" in op({"name": "Vocab", "template": "Typing"})["error"]
        )
        assert "error" in op({"name": "Gone", "template": "Typing"})
        assert "error" in op({"name": "Vocab", "template": ""})

        self._wire(built, monkeypatch, cover=False)
        assert "error" in built.page.ops()["journey"](
            {"name": "Vocab", "template": "T"}
        )
        assert _Journey.made == []

    def test_a_card_view_that_fails_leaves_the_settings_with_a_word(
        self, built, monkeypatch
    ):
        self._wire(built, monkeypatch, answer=TypeError("another Anki"))

        answer = built.page.ops()["journey"]({"name": "Vocab", "template": "Typing"})

        assert "could not be shown" in answer["error"]
        assert _Journey.made[0].closed == 1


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
        closed: list[bool] = []
        window._page = types.SimpleNamespace(close=lambda: closed.append(True))
        if wrote:
            window._saved()

        window.done(0)

        assert ended == [result]
        assert closed == [True]  # its journey preview goes with it

    def test_closing_it_first_saves_what_still_waits(self):
        from omnia.gui.reviewing.word_mastery import dialog as window_module

        assert window_module._FLUSH_THEN_CLOSE.startswith("window.omniaFlush(")
        assert "'close'" in window_module._FLUSH_THEN_CLOSE
