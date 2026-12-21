"""What a sample feature's form shows and what a save writes (ADR-040, ADR-010)."""

from __future__ import annotations

import pytest

from omnia.gui.samples.library.feature_settings import FeatureSettings
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import (
    ConversationViewFeature,
    FeatureDeclarations,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import FakeRepo

_INTERVIEW = "Interview Speaking"


@pytest.fixture(scope="module")
def catalog() -> SampleCatalog:
    return SampleCatalog(REPO_ROOT / "docs" / "samples")


def _settings(catalog, repo: FakeRepo, names=(_INTERVIEW, "Basic")) -> FeatureSettings:
    declarations = FeatureDeclarations(catalog, repo, list(names))
    return FeatureSettings(ConversationViewFeature, declarations, repo)


class TestWhatTheTabShows:
    def test_the_shared_settings_without_the_old_flat_fields(self, catalog):
        keys = [f.key for f in _settings(catalog, FakeRepo()).form_fields]
        assert keys == [
            "thread_prefix",
            "step_prefix",
            "part_prefix",
            "position",
            "show_later_turns",
            "hide_unreached_answers",
        ]

    def test_one_entry_is_its_switch_and_the_fields_it_reads(self, catalog):
        fields = _settings(catalog, FakeRepo()).entry_fields
        assert [(f.key, f.kind) for f in fields] == [
            ("enabled", "bool"),
            ("question_field", "note_field"),
            ("answer_field", "note_field"),
            ("fallback_field", "note_field"),
            ("follow_ups_field", "note_field"),
            ("key_phrases_field", "note_field"),
            ("mock_field", "note_field"),
            ("rubric_field", "note_field"),
        ]

    def test_the_installed_sample_note_type_is_listed_on(self, catalog):
        rows = _settings(catalog, FakeRepo()).rows()
        assert rows == {
            _INTERVIEW: {
                "enabled": True,
                "question_field": "Prompt",
                "answer_field": "Answer",
                "fallback_field": "Back",
                "follow_ups_field": "FollowUps",
                "key_phrases_field": "KeyPhrases",
                "mock_field": "MockCard",
                "rubric_field": "Back",
            }
        }

    def test_its_old_switch_stored_off_shows_it_off(self, catalog):
        repo = FakeRepo(enabled={"thread_view": False})
        assert _settings(catalog, repo).rows()[_INTERVIEW]["enabled"] is False

    def test_a_note_type_added_starts_on_with_the_fields_it_has(self, catalog):
        repo = FakeRepo({"thread_view": {"question_field": "Front"}})
        row = _settings(catalog, repo).new_row(["Front", "Back"])
        assert row == {
            "enabled": True,
            "question_field": "Front",
            "answer_field": "",
            "fallback_field": "Back",
            "follow_ups_field": "",
            "key_phrases_field": "",
            "mock_field": "",
            "rubric_field": "Back",
        }

    def test_settings_that_do_not_parse_still_open(self, catalog):
        repo = FakeRepo({"thread_view": {"show_later_turns": {"no": 1}}})
        assert _settings(catalog, repo).values()["thread_prefix"] == "thread::"


class TestWhatSaveWrites:
    def test_nothing_changed_writes_nothing(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)

        assert settings.save(settings.values(), settings.rows(), []) == ""
        assert repo.writes == []

    def test_a_changed_shared_setting_writes_only_itself(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)
        form = {**settings.values(), "position": "bottom_left"}

        settings.save(form, settings.rows(), [])

        assert repo.writes == [("thread_view", {"position": "bottom_left"})]

    def test_an_edited_row_writes_its_change_and_its_switch(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)
        rows = settings.rows()
        rows[_INTERVIEW]["answer_field"] = "Say"

        settings.save(settings.values(), rows, [])

        assert repo.sections["thread_view"]["note_types"] == {
            _INTERVIEW: {"enabled": True, "answer_field": "Say"}
        }

    def test_switching_the_samples_note_type_off_is_stored(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)
        rows = settings.rows()
        rows[_INTERVIEW]["enabled"] = False

        settings.save(settings.values(), rows, [])

        assert repo.sections["thread_view"]["note_types"] == {
            _INTERVIEW: {"enabled": False}
        }

    def test_an_added_note_type_writes_its_whole_entry(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)
        rows = {**settings.rows(), "Basic": settings.new_row(["Front", "Back"])}
        rows["Basic"]["question_field"] = "Front"

        settings.save(settings.values(), rows, [])

        assert repo.sections["thread_view"]["note_types"]["Basic"] == {
            "enabled": True,
            "question_field": "Front",
            "answer_field": "",
            "fallback_field": "Back",
            "follow_ups_field": "",
            "key_phrases_field": "",
            "mock_field": "",
            "rubric_field": "Back",
        }

    def test_what_this_build_does_not_draw_survives(self, catalog):
        stored = {
            "future": 1,
            "note_types": {
                "Gone": {"enabled": True},
                "Basic": {"enabled": True, "later": [1]},
                "Odd": "not a table",
            },
        }
        repo = FakeRepo({"thread_view": stored})
        settings = _settings(catalog, repo)
        rows = settings.rows()
        rows["Basic"]["question_field"] = "Front"

        settings.save(settings.values(), rows, [])

        table = repo.sections["thread_view"]["note_types"]
        assert table["Gone"] == {"enabled": True}
        assert table["Odd"] == "not a table"
        assert table["Basic"] == {
            "enabled": True,
            "later": [1],
            "question_field": "Front",
        }
        assert repo.sections["thread_view"]["future"] == 1

    def test_a_removed_note_type_loses_its_entry(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": True}}}})
        settings = _settings(catalog, repo)
        rows = settings.rows()
        del rows["Basic"]

        settings.save(settings.values(), rows, ["Basic"])

        assert repo.sections["thread_view"]["note_types"] == {}

    def test_a_value_the_model_refuses_writes_nothing(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)
        form = {**settings.values(), "show_later_turns": {"not": "a switch"}}

        error = settings.save(form, settings.rows(), [])

        assert "show_later_turns" in error
        assert repo.writes == []


class TestWhatThePagePosts:
    def test_the_form_is_its_note_types_then_its_shared_settings(self, catalog):
        payload = _settings(catalog, FakeRepo()).payload()

        assert (payload["id"], payload["name"]) == ("thread_view", "Conversation View")
        assert payload["description"]
        assert [f["key"] for f in payload["fields"]] == [
            "note_types",
            "thread_prefix",
            "step_prefix",
            "part_prefix",
            "position",
            "show_later_turns",
            "hide_unreached_answers",
        ]

    def test_a_posted_map_edit_lands_as_rows_and_removals(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": True}}}})
        settings = _settings(catalog, repo)
        entry = {**settings.rows()[_INTERVIEW], "answer_field": "Say"}

        error = settings.save_posted(
            {
                **settings.values(),
                "note_types": {"entries": {_INTERVIEW: entry}, "removed": ["Basic"]},
            }
        )

        assert error == ""
        assert repo.sections["thread_view"]["note_types"] == {
            _INTERVIEW: {"enabled": True, "answer_field": "Say"}
        }

    def test_a_map_edit_that_is_not_one_is_read_as_no_edit(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)

        settings.save_posted({"note_types": "garbage", "position": "bottom_left"})

        assert repo.writes == [("thread_view", {"position": "bottom_left"})]


class TestTheFeaturesPanesForm:
    """``pane_payload``: the same values, offering only the installed samples' note types."""

    _NAMES = (_INTERVIEW, "Basic", "AnkiVocabulary")

    def _payload(self, catalog, repo, offer) -> dict:
        from omnia.gui.shell.settings.form.choices.collection import CollectionChoices

        choices = CollectionChoices(
            note_types=tuple(sorted(self._NAMES)),
            fields_by_note_type={
                _INTERVIEW: ("Prompt", "Answer"),
                "Basic": ("Front", "Back"),
                "AnkiVocabulary": ("Word", "Meaning"),
            },
        )
        return _settings(catalog, repo, names=self._NAMES).pane_payload(
            offer, choices=choices
        )

    def test_the_shared_settings_come_first_then_the_note_types(self, catalog):
        payload = self._payload(catalog, FakeRepo(), {"AnkiVocabulary"})

        keys = [f["key"] for f in payload["fields"]]
        assert keys == [
            "thread_prefix",
            "step_prefix",
            "part_prefix",
            "position",
            "show_later_turns",
            "hide_unreached_answers",
            "note_types",
        ]
        assert payload["fields"][-1]["section"] == "Per note type"
        assert payload["fields"][0]["section"] == "For every note type"

    def test_only_an_installed_samples_note_type_can_be_added(self, catalog):
        rows = self._payload(catalog, FakeRepo(), {"AnkiVocabulary"})["fields"][-1]

        assert [(r["name"], r["stored"]) for r in rows["noteTypes"]] == [
            (_INTERVIEW, True),
            ("AnkiVocabulary", False),
        ]

    def test_a_listed_note_type_stays_listed_whatever_it_is(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": True}}}})

        rows = self._payload(catalog, repo, set())["fields"][-1]

        assert [r["name"] for r in rows["noteTypes"]] == [_INTERVIEW, "Basic"]

    def test_the_values_are_the_sample_panes(self, catalog):
        repo = FakeRepo({"thread_view": {"position": "bottom_left"}})
        settings = _settings(catalog, repo, names=self._NAMES)

        pane = {f["key"]: f["value"] for f in settings.pane_payload(set())["fields"]}
        sample = {f["key"]: f["value"] for f in settings.payload()["fields"]}

        assert pane == sample and pane["position"] == "bottom_left"

    def test_removing_a_note_type_never_stored_writes_nothing(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)

        error = settings.save_posted(
            {"note_types": {"entries": {}, "removed": ["AnkiVocabulary"]}}
        )

        assert error == "" and repo.writes == []


class TestASwitchTheFeatureRefuses:
    """A note type switched on is refused, with the reason, while the feature says so; a switch
    already on, or turned off, never is (ADR-124)."""

    class _Refusing(ConversationViewFeature):
        refused: tuple[str, ...] = ()

        @classmethod
        def refusal(cls, note_type: str) -> str:
            return "Not now." if note_type in cls.refused else ""

    def _form(self, catalog, repo, refused):
        declarations = FeatureDeclarations(catalog, repo, [_INTERVIEW, "Basic"])
        feature = type("Refusing", (self._Refusing,), {"refused": refused})
        return FeatureSettings(feature, declarations, repo)

    def test_turning_it_on_is_refused_and_nothing_is_written(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": False}}}})
        form = self._form(catalog, repo, ("Basic",))
        posted = {"note_types": {"entries": {"Basic": {"enabled": True}}}}

        assert form.refusal(posted) == "Not now."

    def test_a_switch_left_as_it_was_is_not_asked(self, catalog):
        repo = FakeRepo()
        form = self._form(catalog, repo, (_INTERVIEW,))
        # Interview Speaking is on already (its sample's declaration).
        posted = {"note_types": {"entries": {_INTERVIEW: {"enabled": True}}}}

        assert form.refusal(posted) == ""

    def test_turning_it_off_is_never_refused(self, catalog):
        form = self._form(catalog, FakeRepo(), (_INTERVIEW,))
        posted = {"note_types": {"entries": {_INTERVIEW: {"enabled": False}}}}

        assert form.refusal(posted) == ""
