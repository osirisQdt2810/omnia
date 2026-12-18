"""The settings window's Qt glue: opening a pane, its title and size, and the pane it reopens on.

No Qt here: each dialog is built with ``__new__`` and the fields its methods read, as the other
settings-dialog tests do.
"""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components.config.fields import ConfigField  # noqa: E402
from omnia.core.plugin import FeaturePlugin  # noqa: E402
from omnia.gui.shell.kit.embedded import EmbeddedFrames  # noqa: E402
from omnia.gui.shell.settings import dialog as settings_dialog  # noqa: E402
from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog  # noqa: E402
from omnia.gui.shell.settings.ops import PanePages  # noqa: E402
from omnia.gui.shell.settings.ops.panes import LastPane  # noqa: E402
from tests.conftest import FakeHost  # noqa: E402


class _Fields(FeaturePlugin):
    id = "auto_flip"
    name = "Auto Flip"
    group = "Reviewing"

    def config_schema(self, repo=None) -> list[ConfigField]:
        return [ConfigField("delay", "Delay", "float", 3.0)]

    def status_summary(self, values, *, describe_shortcut=str) -> str:
        return f"Delay {values.get('delay', 3.0):g} s"

    def settings_preview(self, values, example) -> dict:
        return {"delay": values["delay"], "example": dict(example)}


class _Window(FeaturePlugin):
    id = "smart_notes"
    name = "Smart Notes"
    group = "AI"

    def has_custom_config_dialog(self) -> bool:
        return True


class _Repo:
    def __init__(self) -> None:
        self.sections: dict = {}

    def feature_settings(self, _plugin_id: str):
        return None

    def raw_section(self, section: str) -> dict:
        return dict(self.sections.get(section, {}))

    def is_enabled(self, _plugin_id: str) -> bool:
        return True


@pytest.fixture
def profile(monkeypatch) -> dict:
    """Anki's per-profile state, as ``mw.pm.profile`` holds it."""
    import aqt

    state: dict = {}
    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile=state))
    )
    return state


@pytest.fixture
def dialog(monkeypatch):
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: [_Fields(), _Window()],
        config=_Repo(),
        is_active=lambda _id: True,
        provider_view=lambda _id: None,
    )
    window._pane = ""
    window._samples = types.SimpleNamespace(
        sample=lambda _id: None,
        sample_of_pane=lambda _id: None,
        feature=lambda _id: None,
    )
    window.titles = []
    window.setWindowTitle = window.titles.append
    window._frames = EmbeddedFrames(
        {}, eval_js=lambda js: None, parent_widget=lambda: None
    )
    window._pane_scripts = {}
    monkeypatch.setattr(
        "omnia.gui.shell.settings.form.choices.collection.CollectionChoices.read",
        lambda: None,
    )
    return window


class TestOpeningAPane:
    def test_it_is_routed(self):
        assert HANDLERS["open-pane"] == "_on_open_pane"
        assert HANDLERS["configure"] == "_on_configure"  # kept as its alias

    def test_a_feature_with_settings_answers_its_form_and_titles_the_window(
        self, dialog, profile
    ):
        payload = dialog._on_open_pane({"id": "auto_flip"})

        assert payload["id"] == "auto_flip"
        assert [field["key"] for field in payload["fields"]] == ["delay"]
        assert dialog.titles == ["Omnia — Auto Flip"]
        assert profile == {"omnia.settings.pane": "auto_flip"}

    def test_a_feature_with_a_window_of_its_own_answers_nothing_and_opens_nothing(
        self, dialog, profile
    ):
        opened: list = []
        dialog._open_custom_dialog = opened.append

        assert dialog._on_open_pane({"id": "smart_notes"}) == {}
        assert opened == []
        assert dialog.titles == ["Omnia — Smart Notes"]

    @pytest.mark.parametrize("pane", ["", "gone", None])
    def test_the_overview_or_an_unknown_id_goes_back_to_the_overview(
        self, dialog, profile, pane
    ):
        dialog._pane = "auto_flip"

        assert dialog._on_open_pane({"id": pane}) == {}
        assert dialog.titles == ["Omnia — All-in-One Toolkit"]
        assert profile == {"omnia.settings.pane": ""}


class TestTheLastPane:
    def test_it_is_kept_in_the_profile_and_read_back(self, profile):
        LastPane.remember("voice_answer")

        assert profile == {"omnia.settings.pane": "voice_answer"}
        assert LastPane.remembered() == "voice_answer"

    def test_without_a_profile_nothing_is_kept_and_the_overview_opens(
        self, monkeypatch
    ):
        import aqt

        monkeypatch.setattr(aqt, "mw", None)

        LastPane.remember("voice_answer")
        assert LastPane.remembered() == ""


class TestTheWindow:
    def test_it_opens_at_its_size_and_may_be_made_no_smaller_than_its_minimum(
        self, monkeypatch, profile
    ):
        sized: dict = {}

        def _web_dialog(self, parent=None, **kw):
            sized.update(kw)

        monkeypatch.setattr(settings_dialog.WebDialog, "__init__", _web_dialog)
        monkeypatch.setattr(SettingsDialog, "_render", lambda self, view="": "")
        manager = FakeHost(lambda: [], config=_Repo(), is_active=lambda _id: True)

        SettingsDialog(manager)

        assert (sized["width"], sized["height"]) == (920, 680)
        assert sized["minimum"] == (760, 560)

    def test_it_reopens_on_the_pane_it_was_last_on(self, monkeypatch, profile):
        profile["omnia.settings.pane"] = "auto_flip"
        rendered: list = []
        monkeypatch.setattr(
            settings_dialog.WebDialog, "__init__", lambda self, parent=None, **kw: None
        )
        monkeypatch.setattr(
            SettingsDialog, "_render", lambda self, view="": rendered.append(view) or ""
        )
        manager = FakeHost(
            lambda: [_Fields()], config=_Repo(), is_active=lambda _id: True
        )

        window = SettingsDialog(manager)

        assert rendered == ["auto_flip"]
        assert window._window_title() == "Omnia — Auto Flip"

    def test_a_link_opens_it_on_its_pane_with_a_script_for_that_page(
        self, monkeypatch, profile
    ):
        profile["omnia.settings.pane"] = "auto_flip"
        rendered: list = []
        monkeypatch.setattr(
            settings_dialog.WebDialog, "__init__", lambda self, parent=None, **kw: None
        )
        monkeypatch.setattr(
            SettingsDialog, "_render", lambda self, view="": rendered.append(view) or ""
        )
        manager = FakeHost(lambda: [], config=_Repo(), is_active=lambda _id: True)

        window = SettingsDialog(
            manager, pane="sample:interview-prep", script="window.go()"
        )

        assert rendered == ["sample:interview-prep"]
        assert window._pane_scripts == {"sample:interview-prep": "window.go()"}


class TestEachFeaturesModel:
    def test_it_carries_its_usage_guide_style_and_status_line(self):
        from omnia.gui.shell.settings.page import StatusLines

        class _Plugin(FeaturePlugin):
            id = "answer_grading"
            group = "Grading"
            usage = "Type the answer."
            guide = "answer-grading"

            def status_summary(self, values, *, describe_shortcut=str) -> str:
                return "Pass mark 70%"

        shipped = {"answer-grading"}
        window = types.SimpleNamespace(
            _manager=types.SimpleNamespace(config=_Repo(), is_active=lambda _id: True),
            _guide_catalog=types.SimpleNamespace(has=lambda slug: slug in shipped),
            _status_lines=StatusLines(),
            _plugin=lambda _plugin_id: _Plugin(),
        )
        window._status_line = lambda plugin_id: SettingsDialog._status_line(
            window, plugin_id
        )
        window._has_guide = lambda plugin: SettingsDialog._has_guide(window, plugin)
        window._feature_pages = dict
        window._pane_pages = PanePages(window)

        model = SettingsDialog._feature(window, _Plugin())

        assert (model.usage, model.has_guide) == ("Type the answer.", True)
        assert model.style.hue == "green"
        assert model.status_line == "Pass mark 70%"
        assert not model.custom

        shipped.clear()
        assert not SettingsDialog._feature(window, _Plugin()).has_guide

    def test_a_window_of_its_own_is_marked_so_its_pane_offers_the_button(self):
        window = types.SimpleNamespace(
            _manager=types.SimpleNamespace(config=_Repo(), is_active=lambda _id: True),
            _guide_catalog=types.SimpleNamespace(has=lambda slug: False),
            _status_line=lambda plugin_id: "",
            _has_guide=lambda plugin: False,
            _feature_pages=dict,
            _pane_pages=PanePages(None),
        )

        model = SettingsDialog._feature(window, _Window())

        assert model.custom and model.configurable
        assert model.style.hue == "violet"


class TestAStateIsPushedWithItsLine:
    def test_the_status_line_follows_a_save(self, dialog):
        from omnia.gui.shell.settings.page import StatusLines

        dialog._status_lines = StatusLines()
        saved = types.SimpleNamespace(dict=lambda: {"delay": 5.0})
        dialog._manager.config.feature_settings = lambda _id: saved
        pushed: list = []
        dialog.eval_js = pushed.append

        dialog._push_card_state("auto_flip")

        assert '"line": "Delay 5 s"' in pushed[0]


class TestThePreviewOp:
    def test_it_answers_with_the_features_own_preview(self, dialog):
        assert HANDLERS["preview"] == "_on_preview"

        answer = dialog._on_preview(
            {"id": "auto_flip", "values": {"delay": 4.0}, "example": {"late": 9}}
        )

        assert answer == {"delay": 4.0, "example": {"late": 9}}

    def test_values_it_cannot_read_draw_from_the_values_alone(self, dialog):
        # Half-made values on the page: the plugin refuses them, the page draws without.
        assert dialog._on_preview({"id": "auto_flip", "values": {}}) == {}

    def test_an_unknown_feature_has_none(self, dialog):
        assert dialog._on_preview({"id": "gone", "values": {}}) == {}


class TestClosingSavesFirst:
    def test_the_window_asks_its_page_to_save_before_it_closes(self):
        from omnia.gui.shell.settings.document import SAVE_BEFORE_CLOSE

        assert "omniaBeforeClose" in SAVE_BEFORE_CLOSE

    def test_the_page_saying_it_saved_closes_the_window(self, dialog):
        closed: list = []
        dialog.close_now = lambda: closed.append(True)

        assert HANDLERS["close"] == "_on_close"
        dialog._on_close({})

        assert closed == [True]


class _Written(_Repo):
    """A repository that records what is written, and accepts everything."""

    def __init__(self, stored: dict) -> None:
        super().__init__()
        self.sections = stored
        self.writes: list = []

    def feature_settings(self, plugin_id: str):
        return types.SimpleNamespace(
            dict=lambda: {"delay": 3.0, **self.sections.get(plugin_id, {})}
        )

    def section_rejects(self, _plugin_id: str, _values: dict) -> str:
        return ""

    def update_section(self, section: str, values: dict) -> None:
        self.writes.append((section, dict(values)))
        self.sections.setdefault(section, {}).update(values)


@pytest.fixture
def saving(monkeypatch):
    from omnia.gui.shell.settings.form.undo import SettingsUndo

    window = SettingsDialog.__new__(SettingsDialog)
    repo = _Written({"auto_flip": {"delay": 5.0}})
    reloaded: list = []
    window._manager = FakeHost(
        lambda: [_Fields()],
        config=repo,
        is_active=lambda _id: True,
        reload=reloaded.append,
        provider_view=lambda _id: None,
    )
    window._undo = SettingsUndo()
    window._push_card_state = lambda _id: None
    # The panes that draw a page of their own (none here; a test names one).
    window._framed = set()
    window._frames = types.SimpleNamespace(
        has=lambda pane_id: pane_id in window._framed
    )
    window.reloaded = reloaded
    monkeypatch.setattr(
        "omnia.gui.shell.settings.form.choices.collection.CollectionChoices.read",
        lambda: None,
    )
    return window


class TestUndoingTheLastSave:
    def test_it_is_routed(self):
        assert HANDLERS["undo-config"] == "_on_undo_config"

    def test_it_writes_back_what_the_save_replaced_and_redraws(self, saving):
        assert (
            saving._on_save_config({"id": "auto_flip", "values": {"delay": 8.0}}) == {}
        )

        answer = saving._on_undo_config({})

        repo = saving._manager.config
        assert repo.writes == [
            ("auto_flip", {"delay": 8.0}),
            ("auto_flip", {"delay": 5.0}),
        ]
        assert saving.reloaded == ["auto_flip", "auto_flip"]
        assert answer["id"] == "auto_flip"
        assert [field["key"] for field in answer["payload"]["fields"]] == ["delay"]

    def test_a_save_made_by_a_page_in_its_pane_is_undone_the_same_way(self, saving):

        saving._framed.add("auto_flip")
        repo = saving._manager.config
        # What the page does as it saves (MemoryStagesForm.save, NoteMaintenanceForm.save).
        PanePages(saving).remember("auto_flip")({"delay": 8.0})
        repo.update_section("auto_flip", {"delay": 8.0})

        answer = saving._on_undo_config({})

        assert repo.writes[-1] == ("auto_flip", {"delay": 5.0})
        assert saving.reloaded == ["auto_flip"]
        # The page draws itself anew (06-embed's frameRestored): no form to send it.
        assert answer == {"id": "auto_flip"}

    def test_there_is_only_one_step_back(self, saving):
        saving._on_save_config({"id": "auto_flip", "values": {"delay": 8.0}})
        saving._on_undo_config({})

        assert saving._on_undo_config({}) == {"error": "Nothing to undo."}

    def test_a_refused_save_leaves_nothing_to_undo(self, saving):
        saving._manager.config.section_rejects = lambda _id, _values: "bad"

        assert "error" in saving._on_save_config(
            {"id": "auto_flip", "values": {"delay": -1}}
        )
        assert saving._on_undo_config({}) == {"error": "Nothing to undo."}
