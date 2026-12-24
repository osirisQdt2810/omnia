"""The settings window's sample panes: each sample's state, buttons, features and guide (item 11).

No Qt: the dialog is built with ``__new__`` over a stand-in manager, the shipped samples and an
in-memory config, and the root conftest's ``QTimer`` runs a deferred flow inline.
"""

from __future__ import annotations

import types

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.language.guides import GuideCatalog  # noqa: E402
from omnia.gui.samples.library import actions as sample_actions  # noqa: E402
from omnia.gui.samples.library.pane import SamplePanes  # noqa: E402
from omnia.gui.shell.kit.embedded import EmbeddedFrames  # noqa: E402
from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog  # noqa: E402
from omnia.plugins.samples.library.catalog import (  # noqa: E402
    SampleCatalog,
)
from tests.conftest import REPO_ROOT, FakeHost  # noqa: E402
from tests.plugins.samples.library.library_fakes import FakeRepo  # noqa: E402

_INTERVIEW = "Interview Speaking"


class _Reader:
    @staticmethod
    def note_types() -> list[str]:
        return [_INTERVIEW, "Basic"]

    @staticmethod
    def same_name(_sample, _names):
        return None

    @staticmethod
    def names_of(_name):
        return None


@pytest.fixture
def profile(monkeypatch) -> dict:
    import aqt

    state: dict = {}
    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile=state))
    )
    return state


@pytest.fixture
def dialog(tmp_path, profile, monkeypatch):
    repo = FakeRepo()
    guides = GuideCatalog(REPO_ROOT / "docs" / "guidance")
    reloaded: list[str] = []
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(lambda: [], config=repo, reload=reloaded.append)
    window._pane = ""
    window._guide_catalog = guides
    window._samples = SamplePanes(
        repo,
        guides,
        catalog=SampleCatalog(REPO_ROOT / "docs" / "samples"),
        tools_dir=tmp_path / "tools",
        reader=_Reader(),
    )
    window._settings_category = lambda _pane: None
    window._frames = EmbeddedFrames(
        {}, eval_js=lambda _js: None, parent_widget=lambda: None
    )
    window.titles = []
    window.setWindowTitle = window.titles.append
    window.pushed = []
    window.eval_js = window.pushed.append
    window.repo = repo
    window.reloaded = reloaded
    monkeypatch.setattr(
        "omnia.gui.shell.settings.form.choices.collection.CollectionChoices.read",
        lambda: None,
    )
    return window


class TestOpeningASample:
    def test_a_bundle_pane_has_its_study_path_map_under_it(self, dialog, monkeypatch):
        pages = []

        class _Page:
            follows_feature = False

            def __init__(self, host):
                pages.append(host)

            def html(self):
                return "<html><head></head><body>map</body></html>"

            def ops(self):
                return {}

            def shown(self):
                pass

        from omnia.gui.samples.sample.interview_prep.study_path import (
            page as page_module,
        )
        from omnia.gui.shell.settings.ops.pane_pages import PanePages

        monkeypatch.setattr(page_module, "StudyPathPage", _Page)
        dialog._pane_scripts = {}
        dialog._frames = EmbeddedFrames(
            PanePages(dialog).samples(),
            eval_js=lambda _js: None,
            parent_widget=lambda: None,
        )

        answer = dialog._on_open_pane({"id": "sample:interview-prep"})

        assert answer["sample"]["id"] == "interview-prep"
        assert "map" in answer["embed"] and len(pages) == 1
        # Opened again, the frame keeps its page: nothing is sent twice.
        assert "embed" not in dialog._on_open_pane({"id": "sample:interview-prep"})

    def test_its_pane_is_answered_titled_and_remembered(self, dialog, profile):
        answer = dialog._on_open_pane({"id": "sample:interview-speaking"})

        assert answer["sample"]["id"] == "interview-speaking"
        # A note type of its name that is not the sample: its bundle's Install asks.
        assert answer["sample"]["status"]["label"] == "Another note type uses this name"
        assert answer["sample"]["actions"] == []  # installed with Interview Prep
        assert answer["sample"]["partOf"]["id"] == "interview-prep"
        assert answer["sample"]["features"][0]["id"] == "thread_view"
        assert dialog.titles == ["Omnia — Interview Speaking"]
        assert profile["omnia.settings.pane"] == "sample:interview-speaking"

    def test_an_unknown_sample_goes_back_to_the_overview(self, dialog, profile):
        assert dialog._on_open_pane({"id": "sample:nope"}) == {}
        assert profile["omnia.settings.pane"] == ""


class TestItsGuides:
    def test_its_guide_is_its_study_guide_as_tabs(self, dialog):
        guide = dialog._on_guide({"id": "sample:learning-quiz"})

        assert guide["name"] == "Learning Quiz"
        assert [tab["title"] for tab in guide["tabs"]] == [
            "How to use",
            "Watch out",
            "When something looks wrong",
            "Where",
        ]

    def test_a_features_details_is_that_features_guide(self, dialog):
        guide = dialog._on_guide({"id": "thread_view"})

        assert guide["id"] == "thread_view" and guide["name"] == "Conversation View"
        assert guide["tabs"]

    def test_a_web_link_in_a_study_guide_opens_the_browser(self, dialog, monkeypatch):
        opened: list[str] = []
        monkeypatch.setattr(
            "omnia.core.system.anki_compat.open_external_url", opened.append
        )

        answer = dialog._on_guide_link(
            {"path": "learning-quiz/guide.md", "href": "https://example.com/x"}
        )

        assert answer == {} and opened == ["https://example.com/x"]

    def test_a_link_in_a_study_guide_opens_that_guide_page_in_place(self, dialog):
        page = dialog._on_guide_link(
            {
                "path": "ankivocabulary/guide.md",
                "href": "../../guidance/glossary/README.md#suspended",
            }
        )

        assert page["path"] == "glossary/README.md"
        assert page["anchor"] == "suspended"

    @pytest.mark.parametrize(
        "path", ["nope/guide.md", "ankivocabulary/../../secret.md", ""]
    )
    def test_a_link_on_a_page_that_is_no_guide_goes_nowhere(self, dialog, path):
        answer = dialog._on_guide_link(
            {"path": path, "href": "../../guidance/glossary/README.md"}
        )

        assert answer == {}


class TestItsFeatures:
    def test_a_save_is_kept_restarts_the_features_and_can_be_undone(self, dialog):
        dialog._on_open_pane({"id": "sample:interview-speaking"})

        answer = dialog._on_save_sample_feature(
            {"feature": "thread_view", "values": {"thread_prefix": "talk::"}}
        )

        assert answer == {}
        assert dialog.repo.sections["thread_view"]["thread_prefix"] == "talk::"
        assert dialog.reloaded == ["sample_library"]

        undone = dialog._on_undo_sample_feature({})

        assert undone["sample"]["id"] == "interview-speaking"
        assert dialog.repo.sections["thread_view"]["thread_prefix"] == "thread::"
        assert "error" in dialog._on_undo_sample_feature({})

    def test_a_switch_the_feature_refuses_is_not_saved_and_the_pane_redrawn(
        self, dialog, monkeypatch
    ):
        from omnia.plugins.samples.sample import WordwebVoiceFeature

        monkeypatch.setattr(
            WordwebVoiceFeature, "refusal", classmethod(lambda cls, _nt: "Not now.")
        )
        dialog._on_open_pane({"id": "samples:features"})

        answer = dialog._on_save_sample_feature(
            {
                "feature": "wordweb_voice",
                "values": {"note_types": {"entries": {"X": {"enabled": True}}}},
            }
        )

        assert answer["error"] == "Not now."
        (form,) = [
            f
            for f in answer["sampleFeatures"]["features"]
            if f["id"] == "wordweb_voice"
        ]
        (types,) = [f for f in form["fields"] if f["key"] == "note_types"]
        # Drawn again as stored: no note type is switched on in it, X neither.
        assert not (types["value"] or {}).get("entries")
        assert dialog.repo.writes == [] and dialog.reloaded == []

    def test_a_refusal_check_that_fails_says_nothing_was_saved(
        self, dialog, monkeypatch
    ):
        from omnia.plugins.samples.sample import WordwebVoiceFeature

        def broken(cls, _note_type):
            raise OSError("disk")

        monkeypatch.setattr(WordwebVoiceFeature, "refusal", classmethod(broken))
        dialog._on_open_pane({"id": "samples:features"})

        answer = dialog._on_save_sample_feature(
            {
                "feature": "wordweb_voice",
                "values": {"note_types": {"entries": {"X": {"enabled": True}}}},
            }
        )

        assert answer == {
            "error": "Those settings could not be saved — see the Omnia log."
        }
        assert dialog.repo.writes == []

    def test_a_feature_no_sample_brings_is_not_saved(self, dialog):
        answer = dialog._on_save_sample_feature(
            {"feature": "auto_flip", "values": {"enabled": False}}
        )

        assert "error" in answer and dialog.repo.writes == []


class TestTheSamplesCategorysPanes:
    """Samples (drawn up front) and the Features pane (its forms sent when it opens)."""

    def test_samples_sends_nothing_and_is_titled_and_remembered(self, dialog, profile):
        assert dialog._on_open_pane({"id": "samples:library"}) == {}
        assert dialog.titles == ["Omnia — Samples"]
        assert profile["omnia.settings.pane"] == "samples:library"

    def test_the_features_pane_sends_every_features_form(self, dialog, profile):
        answer = dialog._on_open_pane({"id": "samples:features"})

        forms = answer["sampleFeatures"]["features"]
        assert [form["id"] for form in forms] == [
            "thread_view",
            "study_path",
            "step_through",
            "wordweb_voice",
            "band_estimate",
        ]
        # The collection's Interview Speaking was not installed by the library.
        assert answer["sampleFeatures"]["note"]
        assert dialog.titles == ["Omnia — Note type features"]
        assert profile["omnia.settings.pane"] == "samples:features"

    def test_a_save_there_restarts_the_features_and_undo_redraws_it(self, dialog):
        dialog._on_open_pane({"id": "samples:features"})

        answer = dialog._on_save_sample_feature(
            {"feature": "thread_view", "values": {"position": "bottom_left"}}
        )
        undone = dialog._on_undo_sample_feature({})

        assert answer == {} and dialog.reloaded == ["sample_library", "sample_library"]
        assert undone["sampleFeatures"]["features"][0]["id"] == "thread_view"
        assert dialog.repo.sections["thread_view"]["position"] == "card_slot"


class TestItsButtons:
    def test_a_button_runs_its_flow_and_the_pane_is_drawn_again(
        self, dialog, monkeypatch
    ):
        ran: list = []
        restarts: list = []

        class _Actions:
            def __init__(
                self, panes, parent, *, on_done, on_features_changed, on_tools_written
            ):
                self.on_done = on_done
                restarts.append(on_tools_written)

            def run(self, op, sample):
                ran.append((op, sample.id))
                self.on_done(sample.id)

        monkeypatch.setattr(sample_actions, "SampleActions", _Actions)

        assert (
            dialog._on_sample_action({"id": "learning-quiz", "op": "install"}) is None
        )

        assert ran == [("install", "learning-quiz")]
        assert dialog.pushed and dialog.pushed[0].startswith(
            "window.omniaSettings.showSample("
        )
        assert '"id": "learning-quiz"' in dialog.pushed[0]

    def test_tools_a_sample_wrote_restart_a_running_smart_notes(
        self, dialog, monkeypatch
    ):
        """It used to say "Restart Anki so Smart Notes loads the new tools"."""
        reloaded: list = []
        dialog._manager.reload = reloaded.append

        dialog._samples_ops.restart_smart_notes()

        assert reloaded == ["smart_notes"]

    def test_an_unknown_sample_runs_nothing(self, dialog, monkeypatch):
        monkeypatch.setattr(sample_actions, "SampleActions", None)

        assert dialog._on_sample_action({"id": "nope", "op": "install"}) is None

    def test_the_ops_are_routed(self):
        assert HANDLERS["sample-action"] == "_on_sample_action"
        assert "sample-library" not in HANDLERS


class TestABundleWithItsOwnStudyPath:
    """ADR-128: its pane draws its own path's map and saves its own settings."""

    @pytest.fixture
    def course(self, dialog, tmp_path):
        from tests.plugins.samples.library.library_fakes import (
            write_bundle,
            write_member,
        )

        root = tmp_path / "samples"
        write_member(root, "vocab", "Vocab")
        features = {
            "study_path": {
                "defaults": {"learned_share": 0.8},
                "members": {"vocab": {"role": "learn"}},
            }
        }
        write_bundle(root, "course", ("vocab",), manifest={"features": features})
        dialog._samples = SamplePanes(
            dialog.repo,
            dialog._guide_catalog,
            catalog=SampleCatalog(root),
            tools_dir=tmp_path / "tools",
            reader=_Reader(),
        )
        return dialog

    def test_its_map_is_its_own_paths(self, course, monkeypatch):
        from omnia.gui.samples.sample.interview_prep.study_path import (
            page as page_module,
        )
        from omnia.gui.shell.settings.ops.pane_pages import PanePages

        made: list = []
        monkeypatch.setattr(
            page_module, "StudyPathPage", lambda host, **kw: made.append(kw)
        )

        PanePages(course).samples()["sample:course"](FakeHost(lambda: []))

        assert made == [{"path": "course"}]

    def test_the_pane_ids_the_feature_restates_are_the_windows(self):
        """The feature imports no GUI code, so it restates how a sample's pane is named."""
        from omnia.gui.shell.settings.page import SAMPLE_PANE_PREFIX
        from omnia.plugins.samples.sample.interview_prep.study_path.bundles import (
            _PANE_PREFIX,
            DEFAULT_PANE,
        )

        assert _PANE_PREFIX == SAMPLE_PANE_PREFIX
        assert DEFAULT_PANE == SAMPLE_PANE_PREFIX + "interview-prep"

    def test_a_save_on_its_pane_writes_its_own_settings(self, course):
        course._on_open_pane({"id": "sample:course"})

        answer = course._on_save_sample_feature(
            {"feature": "study_path", "values": {"daily_mock_unlocks": 2}}
        )

        assert answer == {}
        assert course.repo.sections["study_path"] == {
            "bundles": {"course": {"daily_mock_unlocks": 2}}
        }
