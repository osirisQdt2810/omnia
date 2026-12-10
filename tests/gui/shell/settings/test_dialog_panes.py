"""The settings window's settings panes: Grading's tabs, and the AI settings drawn in a frame.

A category's settings are a pane of the settings window (decision items 8 and 10): the settings
sections of Grading, one tab each, are saved by the dialog itself (``save-sections``, with Undo),
and the AI settings page is drawn in its pane's frame, its messages answered through ``embed``.
No Qt: the dialog is built with ``__new__`` over a stand-in manager and a real config repository,
so what is written is read back from the real files.
"""

from __future__ import annotations

import json
import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.gui.shell.kit.embedded import EmbeddedFrames, EmbeddedPage  # noqa: E402
from omnia.gui.shell.settings import dialog as settings_dialog  # noqa: E402
from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog  # noqa: E402
from omnia.gui.shell.settings.form.undo import SettingsUndo  # noqa: E402
from omnia.plugins.grading.answer_grading import AnswerGradingPlugin  # noqa: E402
from omnia.plugins.grading.settings.display_interval import (  # noqa: E402
    DisplayIntervalSetting,
)
from omnia.plugins.grading.settings.grading_status import (  # noqa: E402
    GradingStatusSetting,
)
from tests.conftest import FakeHost  # noqa: E402


class _Page(EmbeddedPage):
    """A page drawn in a frame: it records what it was asked."""

    built = 0

    def __init__(self, host) -> None:
        _Page.built += 1
        self.host = host
        self.asked: list = []
        self.closed = False

    def html(self) -> str:
        return "<html><head></head><body>AI</body></html>"

    def ops(self):
        return {"account_data": lambda data: self.asked.append(data) or {"ok": True}}

    def close(self) -> None:
        self.closed = True


class _FollowingPage(_Page):
    """A page that shows what its running feature computes, as Cultivation's does."""

    follows_feature = True


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


@pytest.fixture
def profile(monkeypatch) -> dict:
    import aqt

    state: dict = {}
    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile=state))
    )
    return state


@pytest.fixture
def dialog(repo, profile):
    _Page.built = 0
    reloaded: list[str] = []
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: [
            AnswerGradingPlugin(),
            GradingStatusSetting(),
            DisplayIntervalSetting(),
        ],
        config=repo,
        reload=reloaded.append,
        provider_view=lambda _id: None,
    )
    window._pane = ""
    window._assistant = None
    window._undo = SettingsUndo()
    window._guide_catalog = types.SimpleNamespace(has=lambda _slug: False)
    window._samples = types.SimpleNamespace(
        sample=lambda _id: None,
        sample_of_pane=lambda _id: None,
        feature=lambda _id: None,
    )
    window._push_card_state = lambda _plugin_id: None
    window.titles = []
    window.setWindowTitle = window.titles.append
    window.pushed = []
    window.eval_js = window.pushed.append
    window._frames = EmbeddedFrames(
        {"settings:AI": _Page},
        eval_js=window.eval_js,
        parent_widget=lambda: window,
    )
    window._pane_scripts = {}
    window.reloaded = reloaded
    return window


class TestTheOps:
    def test_the_panes_ops_are_routed_and_the_old_windows_ops_are_gone(self):
        assert HANDLERS["save-sections"] == "_on_save_sections"
        assert HANDLERS["undo-sections"] == "_on_undo_sections"
        assert HANDLERS["embed"] == "_on_embed"
        assert "ai-settings" not in HANDLERS and "category-settings" not in HANDLERS


class TestOpeningGradingsSettings:
    def test_it_answers_each_tab_titles_the_window_and_is_remembered(
        self, dialog, profile
    ):
        payload = dialog._on_open_pane({"id": "settings:Grading"})

        assert [tab["id"] for tab in payload["tabs"]] == [
            "display_interval",
            "grading_status",
        ]
        assert payload["tabs"][0]["fields"][0]["key"] == "show_interval"
        assert dialog.titles == ["Omnia — Grading settings"]
        assert profile == {"omnia.settings.pane": "settings:Grading"}

    @pytest.mark.parametrize(
        "pane", ["settings:Reviewing", "settings:", "settings:Nope"]
    )
    def test_a_category_without_settings_goes_back_to_the_overview(
        self, dialog, profile, pane
    ):
        assert dialog._on_open_pane({"id": pane}) == {}
        assert dialog.titles == ["Omnia — All-in-One Toolkit"]
        assert profile == {"omnia.settings.pane": ""}


class TestSavingATab:
    def test_each_sent_tab_is_written_and_re_applied(self, dialog, repo):
        answer = dialog._on_save_sections(
            {
                "sections": {
                    "display_interval": {
                        "show_interval": True,
                        "text_color": "#123456",
                    },
                    "grading_status": {"compact": True},
                }
            }
        )

        assert answer == {}
        assert repo.feature_settings("display_interval").show_interval is True
        assert repo.feature_settings("display_interval").text_color == "#123456"
        assert repo.feature_settings("grading_status").compact is True
        assert sorted(dialog.reloaded) == ["display_interval", "grading_status"]

    def test_one_refused_tab_writes_none_of_them(self, dialog, repo):
        answer = dialog._on_save_sections(
            {
                "sections": {
                    "display_interval": {"show_interval": True},
                    "grading_status": {"compact": "not a switch"},
                }
            }
        )

        assert list(answer["errors"]) == ["grading_status"]
        assert answer["errors"]["grading_status"].startswith(
            "Grading Status: not saved"
        )
        assert repo.feature_settings("display_interval").show_interval is False
        assert dialog.reloaded == []

    def test_a_feature_is_never_written_through_a_tab(self, dialog, repo):
        before = repo.raw_section("answer_grading")

        answer = dialog._on_save_sections(
            {"sections": {"answer_grading": {"threshold": 0.1}}}
        )

        assert answer == {}
        assert dialog.reloaded == []
        assert repo.raw_section("answer_grading") == before

    def test_nothing_sent_writes_nothing(self, dialog):
        assert dialog._on_save_sections({"sections": "nonsense"}) == {}
        assert dialog.reloaded == []


class TestUndoingATabsSave:
    def test_the_last_save_is_written_back_and_its_tabs_redrawn(self, dialog, repo):
        dialog._on_save_sections(
            {"sections": {"display_interval": {"text_color": "#123456"}}}
        )

        answer = dialog._on_undo_sections({})

        # Never stored before, so it goes back to the default it read as.
        assert repo.feature_settings("display_interval").text_color == "#c62828"
        assert [tab["id"] for tab in answer["tabs"]] == ["display_interval"]
        assert dialog.reloaded == ["display_interval", "display_interval"]

    def test_with_nothing_saved_nothing_is_written(self, dialog):
        assert dialog._on_undo_sections({}) == {"tabs": []}
        assert dialog.reloaded == []

    def test_a_refused_save_leaves_nothing_to_undo(self, dialog):
        dialog._on_save_sections(
            {"sections": {"display_interval": {"show_interval": "maybe"}}}
        )

        assert dialog._on_undo_sections({}) == {"tabs": []}


class TestTheAiSettingsInAFrame:
    def test_its_page_is_sent_the_first_time_with_its_bridge_and_kept_after(
        self, dialog, profile
    ):
        first = dialog._on_open_pane({"id": "settings:AI"})
        again = dialog._on_open_pane({"id": "settings:AI"})

        assert first["embed"].startswith("<html><head><script>")
        assert "parent.omniaEmbed.send" in first["embed"]
        assert again == {}
        assert _Page.built == 1
        assert dialog.titles == ["Omnia — AI settings", "Omnia — AI settings"]
        assert profile == {"omnia.settings.pane": "settings:AI"}

    def test_its_messages_are_answered_by_its_own_ops(self, dialog):
        dialog._on_open_pane({"id": "settings:AI"})

        answer = dialog._on_embed(
            {
                "id": "settings:AI",
                "message": 'omnia:{"plugin": "ai_settings", "op": "account_data", '
                '"data": {"k": 1}}',
            }
        )

        assert answer == {"ok": True}

    def test_what_it_pushes_runs_in_its_frame(self, dialog):
        dialog._on_open_pane({"id": "settings:AI"})
        page = dialog._frames._pages["settings:AI"]

        page.host.eval_js("window.__snCreditResult({});")

        assert dialog.pushed == [
            'window.omniaEmbed && window.omniaEmbed.run("settings:AI", '
            '"window.__snCreditResult({});");'
        ]

    def test_a_new_page_or_the_window_closing_lets_it_go(self, dialog, monkeypatch):
        dialog._on_open_pane({"id": "settings:AI"})
        page = dialog._frames._pages["settings:AI"]
        monkeypatch.setattr(
            settings_dialog.WebDialog, "done", lambda self, result: None, raising=False
        )

        dialog.done(0)

        assert page.closed
        assert dialog._on_open_pane({"id": "settings:AI"})["embed"]
        assert _Page.built == 2


class TestTheShippedAiSettingsPage:
    def test_the_ai_category_builds_the_ai_settings_page(self, dialog, monkeypatch):
        import omnia.gui.intelligence.settings.page as ai_page

        built: list = []
        monkeypatch.setattr(
            ai_page,
            "AiSettingsPage",
            lambda repo, host, components: built.append((repo, host, components))
            or "the page",
        )

        assert dialog._embedded_pages()["AI"]("the host") == "the page"
        # The hosted components too: a model removed from an endpoint falls their own
        # settings back.
        assert built == [
            (dialog._manager.config, "the host", dialog._manager.components)
        ]


class TestTheSyncPane:
    """Sync is a pane of the whole add-on (decision items 8, 10): its page in a frame."""

    def test_it_is_drawn_once_titled_and_remembered(self, dialog, profile):
        dialog._frames = EmbeddedFrames(
            {"omnia:sync": _Page}, eval_js=dialog.eval_js, parent_widget=lambda: dialog
        )

        first = dialog._on_open_pane({"id": "omnia:sync"})
        again = dialog._on_open_pane({"id": "omnia:sync"})

        assert "parent.omniaEmbed.send" in first["embed"] and again == {}
        assert dialog.titles == ["Omnia — Sync", "Omnia — Sync"]
        assert profile == {"omnia.settings.pane": "omnia:sync"}

    def test_its_page_is_the_sync_page(self, dialog, monkeypatch):
        import omnia.gui.shell.sync.page as sync_page

        monkeypatch.setattr(
            sync_page, "SyncPage", lambda repo, host: ("the page", repo, host)
        )

        assert dialog._omnia_pages()["omnia:sync"]("host") == (
            "the page",
            dialog._manager.config,
            "host",
        )

    def test_the_old_window_op_is_gone(self):
        assert "sync" not in HANDLERS
        assert not hasattr(SettingsDialog, "_on_sync")


class _Cultivation:
    id = "cultivation"
    name = "Cultivation"
    group = "Progress"
    description = "Levels."
    tooltip = ""
    usage = ""

    def has_custom_config_dialog(self) -> bool:
        return True

    def config_schema(self, repo=None) -> list:
        return []


class _SmartNotes(_Cultivation):
    id = "smart_notes"
    name = "Smart Notes"
    group = "AI"


class TestAFeatureDrawnInItsPane:
    """Cultivation's page is drawn in its own pane, on or off (decision item 8).

    Off, it still draws (its settings can be set up, as every feature's can while off); it is
    drawn anew when the feature is switched, since what it shows is what the running feature
    computes.
    """

    @pytest.fixture
    def window(self, dialog, monkeypatch):
        state = {"active": True}
        dialog._manager.components = lambda: [_Cultivation()]
        dialog._manager.is_active = lambda _id: state["active"]
        dialog._manager.set_enabled = lambda _id, on: state.update(active=on) or on
        import omnia.gui.progress.cultivation.page as cultivation_page

        built: list[bool] = []

        def page(plugin, host, *, repo=None, running=True):
            built.append(running)
            return _FollowingPage(host)

        monkeypatch.setattr(cultivation_page, "CultivationPage", page)
        dialog._frames = EmbeddedFrames(
            {"cultivation": dialog._pane_pages.cultivation},
            eval_js=dialog.eval_js,
            parent_widget=lambda: dialog,
        )
        dialog.state = state
        dialog.built = built
        return dialog

    def test_its_pane_draws_its_page_once(self, window, profile):
        first = window._on_open_pane({"id": "cultivation"})
        again = window._on_open_pane({"id": "cultivation"})

        assert "parent.omniaEmbed.send" in first["embed"] and again == {}
        assert window.titles[-1] == "Omnia — Cultivation"

    def test_switched_off_it_still_draws_its_page_for_setting_it_up(
        self, window, profile
    ):
        """It said "You can still set it up" over an empty pane."""
        window.state["active"] = False

        assert window._on_open_pane({"id": "cultivation"})["embed"]
        assert window.built == [False]

    def test_switching_it_off_lets_its_page_go(self, window, profile):
        window._on_open_pane({"id": "cultivation"})
        page = window._frames._pages["cultivation"]

        answer = window._on_toggle({"id": "cultivation", "enabled": False})

        assert answer["active"] is False and answer["pageFollows"] is True
        assert page.closed and "cultivation" not in window._frames._pages

    def test_switched_back_on_its_page_is_asked_for_again(self, window, profile):
        window._on_open_pane({"id": "cultivation"})
        window._on_toggle({"id": "cultivation", "enabled": False})

        answer = window._on_toggle({"id": "cultivation", "enabled": True})

        assert answer["active"] is True and answer["pageFollows"] is True
        assert window._on_open_pane({"id": "cultivation"})["embed"]
        assert window.built == [True, True]

    def test_opened_while_off_switching_it_on_draws_it_anew_running(
        self, window, profile
    ):
        window.state["active"] = False
        window._on_open_pane({"id": "cultivation"})
        page = window._frames._pages["cultivation"]

        answer = window._on_toggle({"id": "cultivation", "enabled": True})

        assert answer["pageFollows"] is True
        assert page.closed and "cultivation" not in window._frames._pages
        window._on_open_pane({"id": "cultivation"})
        assert window.built == [False, True]

    def test_the_shipped_page_says_it_follows_its_feature(self):
        from omnia.gui.progress.cultivation.page import CultivationPage

        assert CultivationPage.follows_feature is True

    def test_a_page_that_sets_its_feature_up_stays_when_it_is_switched_off(
        self, window, profile
    ):
        window._manager.components = lambda: [_Cultivation(), _SmartNotes()]
        window._frames = EmbeddedFrames(
            {"smart_notes": lambda host: _Page(host)},
            eval_js=window.eval_js,
            parent_widget=lambda: window,
        )
        window._on_open_pane({"id": "smart_notes"})
        page = window._frames._pages["smart_notes"]

        answer = window._on_toggle({"id": "smart_notes", "enabled": False})

        assert answer["pageFollows"] is False
        assert not page.closed and "smart_notes" in window._frames._pages

    def test_its_model_says_so_and_its_pane_has_no_open_button(self, window):
        window._status_line = lambda _id: ""
        window._has_guide = lambda _plugin: False
        window._manager.config = types.SimpleNamespace(is_enabled=lambda _id: True)

        model = window._feature(_Cultivation())

        assert model.custom and model.embedded


class TestAPagesLinkToAnotherPane:
    """Smart Notes' link to a subtab of the AI settings opens their pane in this window."""

    def test_the_pane_opens_and_its_page_runs_the_script_once_drawn(
        self, dialog, profile
    ):
        dialog._open_pane_with("settings:AI", "window.aiSettings.showTab('keys');")

        assert dialog.pushed == ['window.omniaSettings.openPane("settings:AI");']
        page = dialog._on_open_pane({"id": "settings:AI"})

        assert page["embed"]
        script = json.dumps("window.aiSettings.showTab('keys');")
        assert dialog.pushed[-1] == (
            f'window.omniaEmbed && window.omniaEmbed.run("settings:AI", {script});'
        )
        assert dialog._pane_scripts == {}

    def test_a_page_already_drawn_runs_it_too(self, dialog, profile):
        dialog._on_open_pane({"id": "settings:AI"})
        dialog._open_pane_with("settings:AI", "x();")

        assert dialog._on_open_pane({"id": "settings:AI"}) == {}
        assert dialog.pushed[-1].endswith('"settings:AI", "x();");')

    def test_smart_notes_pane_draws_its_page(self, dialog, monkeypatch):
        import omnia.gui.intelligence.smart_notes.page as smart_notes_page

        monkeypatch.setattr(
            smart_notes_page, "SmartNotesPage", lambda repo, host: ("page", repo, host)
        )

        assert dialog._feature_pages()["smart_notes"]("host") == (
            "page",
            dialog._manager.config,
            "host",
        )


class TestMemoryStagesInItsPane:
    """Memory Stages' settings page is drawn in its pane, on or off (decision item 8)."""

    def test_its_pane_draws_its_page_and_a_save_re_applies_it(
        self, dialog, monkeypatch
    ):
        import omnia.gui.reviewing.word_mastery.page as memory_stages

        built: dict = {}
        monkeypatch.setattr(
            memory_stages,
            "MemoryStagesPage",
            lambda repo, host, on_saved, before_write, **_kw: built.update(
                on_saved=on_saved, before_write=before_write
            )
            or "the page",
        )
        pushed: list[str] = []
        dialog._push_card_state = pushed.append

        assert "word_mastery" in dialog._feature_pages()
        assert dialog._pane_pages.memory_stages("host") == "the page"
        built["on_saved"]()

        assert dialog.reloaded == ["word_mastery"] and pushed == ["word_mastery"]

    def test_what_its_page_writes_is_remembered_for_undo(self, dialog, monkeypatch):
        import omnia.gui.reviewing.word_mastery.page as memory_stages

        built: dict = {}
        monkeypatch.setattr(
            memory_stages,
            "MemoryStagesPage",
            lambda repo, host, on_saved, before_write, **_kw: built.update(
                before_write=before_write
            ),
        )
        remembered: list = []
        dialog._undo = types.SimpleNamespace(
            remember=lambda repo, sections: remembered.append(sections)
        )

        dialog._pane_pages.memory_stages("host")
        built["before_write"]({"daily_unlock_cap": 3})

        assert remembered == [{"word_mastery": {"daily_unlock_cap": 3}}]

    def test_it_stays_when_memory_stages_is_switched_off(self):
        from omnia.gui.reviewing.word_mastery.page import MemoryStagesPage

        assert MemoryStagesPage.follows_feature is False


class TestNoteMaintenanceInItsPane:
    """Note Maintenance's settings page is drawn in its pane, on or off (decision item 8)."""

    def test_its_pane_draws_its_page_and_a_save_re_applies_it(
        self, dialog, monkeypatch
    ):
        import omnia.gui.editing.note_maintenance.page as note_maintenance

        built: dict = {}
        monkeypatch.setattr(
            note_maintenance,
            "NoteMaintenancePage",
            lambda repo, host, on_saved, before_write, **_kw: built.update(
                on_saved=on_saved, before_write=before_write
            )
            or "the page",
        )
        pushed: list[str] = []
        dialog._push_card_state = pushed.append

        assert "note_maintenance" in dialog._feature_pages()
        assert dialog._pane_pages.note_maintenance("host") == "the page"
        built["on_saved"]()

        assert dialog.reloaded == ["note_maintenance"] and pushed == [
            "note_maintenance"
        ]


class TestNoPaneOpensAWindow:
    """Decision item 8: every feature is set up inside the Omnia window."""

    def test_every_feature_with_settings_of_its_own_draws_them_in_its_pane(self):
        import omnia.plugins  # noqa: F401  (runs every @register)
        from omnia.core.registry import get_registered

        own = {
            plugin_id
            for plugin_id, cls in get_registered().items()
            if cls().has_custom_config_dialog()
        }

        assert own == set(
            SettingsDialog._feature_pages(SettingsDialog.__new__(SettingsDialog))
        )


class TestTheAssistantPane:
    def test_its_conversation_outlives_its_page_and_ends_with_the_window(
        self, dialog, monkeypatch
    ):
        import omnia.gui.shell.assistant as assistant

        sessions: list = []

        class _Session:
            closed = 0

            def __init__(self, manager):
                sessions.append(self)

            def close(self):
                self.closed += 1

        monkeypatch.setattr(assistant, "AssistantSession", _Session)
        monkeypatch.setattr(
            assistant, "AssistantPage", lambda session, host, repo: (session, host)
        )
        monkeypatch.setattr(
            settings_dialog.WebDialog, "done", lambda self, result: None, raising=False
        )

        first = dialog._pane_pages.assistant("host 1")
        second = dialog._pane_pages.assistant("host 2")
        dialog.done(0)

        assert first[0] is second[0] and len(sessions) == 1
        assert sessions[0].closed == 1
