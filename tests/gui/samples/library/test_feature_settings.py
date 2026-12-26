"""What a sample feature's form shows and what a save writes (ADR-040, ADR-010)."""

from __future__ import annotations

import pytest

from omnia.gui.samples.library.feature_settings import FeatureSettings
from omnia.gui.shell.settings.form.choices.model import ModelChoices
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.sample import (
    BandEstimateFeature,
    ConversationViewFeature,
    FeatureDeclarations,
    TeacherNoteFeature,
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
    def test_the_form_is_the_samples_own_entry_then_the_settings(self, catalog):
        payload = _settings(catalog, FakeRepo()).payload([_INTERVIEW])
        rows = payload["fields"][0]

        # The feature is this sample's: nothing to add, no heading that tells one note type
        # from every note type.
        assert rows["fixed"] is True and rows["lone"] is True
        assert [row["name"] for row in rows["noteTypes"]] == [_INTERVIEW]
        assert {f["section"] for f in payload["fields"]} == {""}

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

    def test_a_note_type_that_is_not_there_draws_no_entry(self, catalog):
        payload = _settings(catalog, FakeRepo(), names=()).payload([_INTERVIEW])

        assert "note_types" not in [f["key"] for f in payload["fields"]]

    def test_a_note_type_the_learner_gave_it_to_is_listed_after_the_samples(
        self, catalog
    ):
        stored = {"Basic": {"enabled": True, "question_field": "Front"}}
        repo = FakeRepo({"thread_view": {"note_types": stored}})

        payload = _settings(catalog, repo).payload([_INTERVIEW], ["Basic"])

        # The only page the feature is drawn on: what is stored elsewhere stays in reach.
        *settings, rows = payload["fields"]
        assert rows["fixed"] is True and rows["section"] == "Note types"
        assert [row["name"] for row in rows["noteTypes"]] == [_INTERVIEW, "Basic"]
        assert {f["section"] for f in settings} == {""}
        values = {f["key"]: f["value"] for f in rows["noteTypes"][1]["fields"]}
        assert values["enabled"] is True and values["question_field"] == "Front"

    def test_the_learners_note_type_alone_is_named(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": True}}}})

        payload = _settings(catalog, repo, names=()).payload([_INTERVIEW], ["Basic"])

        # Its entry drawn with no name would pass for the sample's own.
        rows = payload["fields"][-1]
        assert [row["name"] for row in rows["noteTypes"]] == ["Basic"]
        assert "lone" not in rows and rows["section"] == "Note types"

    def test_saving_the_samples_entry_leaves_another_note_types_alone(self, catalog):
        repo = FakeRepo({"thread_view": {"note_types": {"Basic": {"enabled": True}}}})
        settings = _settings(catalog, repo)
        entry = {**settings.rows()[_INTERVIEW], "answer_field": "Say"}

        settings.save_posted(
            {"note_types": {"entries": {_INTERVIEW: entry}, "removed": []}}
        )

        stored = repo.sections["thread_view"]["note_types"]
        assert stored["Basic"] == {"enabled": True}
        assert stored[_INTERVIEW] == {"enabled": True, "answer_field": "Say"}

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


def _values(payload: dict) -> dict:
    """The feature's own settings of a form, without its note types."""
    return {f["key"]: f["value"] for f in payload["fields"] if f["key"] != "note_types"}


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

    def test_the_settings_come_first_then_the_note_types(self, catalog):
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
        assert payload["fields"][-1]["section"] == "Note types"
        assert payload["fields"][0]["section"] == ""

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

        pane = _values(settings.pane_payload(set()))
        sample = _values(settings.payload())

        assert pane == sample and pane["position"] == "bottom_left"

    def test_removing_a_note_type_never_stored_writes_nothing(self, catalog):
        repo = FakeRepo()
        settings = _settings(catalog, repo)

        error = settings.save_posted(
            {"note_types": {"entries": {}, "removed": ["AnkiVocabulary"]}}
        )

        assert error == "" and repo.writes == []


class TestAModelChoice:
    """A model field's provider and mode are its other halves: drawn and saved with it."""

    @staticmethod
    def _of(catalog, repo: FakeRepo) -> FeatureSettings:
        declarations = FeatureDeclarations(catalog, repo, ["IELTS Writing"])
        return FeatureSettings(BandEstimateFeature, declarations, repo)

    def test_provider_and_mode_survive_a_save(self, catalog):
        repo = FakeRepo()
        choice = {"provider": "custom:home", "model": "judge", "mode": "gpu"}

        assert self._of(catalog, repo).save_posted(choice) == ""

        assert repo.writes == [("band_estimate", choice)]
        values = self._of(catalog, repo).values()
        assert {key: values[key] for key in choice} == choice

    def test_the_learners_endpoints_are_offered(self, catalog):
        models = ModelChoices(endpoints=("custom:home",))
        settings = self._of(catalog, FakeRepo())
        for form in (
            settings.payload(models=models),
            settings.pane_payload([], models=models),
            settings.members_payload([], models=models),
        ):
            field = next(f for f in form["fields"] if f["key"] == "model")
            assert "custom:home" in str(field)


class TestAModelForEachNoteTypeAndCard:
    """Teacher's Note's entries hold a model, and so may each card of a note type."""

    _NAME = "IELTS Speaking"

    def _of(self, catalog, repo: FakeRepo) -> FeatureSettings:
        declarations = FeatureDeclarations(catalog, repo, [self._NAME])
        return FeatureSettings(TeacherNoteFeature, declarations, repo)

    def _post(self, catalog, repo: FakeRepo, **entry) -> str:
        shown = self._of(catalog, repo).rows()[self._NAME]
        untouched = {"cards": {"entries": {}, "removed": []}}
        row = {**shown, **untouched, **entry}
        return self._of(catalog, repo).save_posted(
            {"note_types": {"entries": {self._NAME: row}, "removed": []}}
        )

    def test_opening_and_closing_the_form_writes_nothing(self, catalog):
        repo = FakeRepo()

        assert self._post(catalog, repo) == "" and repo.writes == []

    def test_the_note_types_choice_is_stored_whole(self, catalog):
        repo = FakeRepo()
        choice = {"provider": "custom:home", "model": "teacher", "mode": "gpu"}

        assert self._post(catalog, repo, **choice) == ""

        stored = repo.raw_section("teacher_note")["note_types"][self._NAME]
        assert stored == {**choice, "enabled": True}
        assert self._of(catalog, repo).rows()[self._NAME]["provider"] == "custom:home"

    def test_a_cards_choice_lands_in_its_note_types_entry(self, catalog):
        repo = FakeRepo()
        own = {"enabled": True, "model": "big", "provider": "custom:home", "mode": ""}

        self._post(catalog, repo, cards={"entries": {"Talk 2": own}, "removed": []})

        stored = repo.raw_section("teacher_note")["note_types"][self._NAME]
        assert stored["cards"]["Talk 2"]["model"] == "big"

    _OFF = {"enabled": False, "model": "", "provider": "", "mode": ""}

    def _cards(self, repo: FakeRepo) -> dict:
        return repo.raw_section("teacher_note")["note_types"][self._NAME]["cards"]

    def _with_a_card(self) -> FakeRepo:
        entry = {"enabled": True, "cards": {"Talk 2": {"enabled": False, "later": 1}}}
        return FakeRepo({"teacher_note": {"note_types": {self._NAME: entry}}})

    def test_a_stored_card_read_back_as_it_is_writes_nothing(self, catalog):
        repo = self._with_a_card()

        self._post(catalog, repo, cards={"entries": {"Talk 2": self._OFF}})

        assert repo.writes == []

    def test_a_card_put_back_the_way_it_was_is_stored_so(self, catalog):
        """The form is drawn once, and each change is saved on its own."""
        repo = self._with_a_card()
        on = {**self._OFF, "enabled": True}

        self._post(catalog, repo, cards={"entries": {"Talk 2": on}})
        assert self._cards(repo)["Talk 2"]["enabled"] is True
        self._post(catalog, repo, cards={"entries": {"Talk 2": self._OFF}})

        assert self._cards(repo)["Talk 2"] == {"enabled": False, "later": 1}

    def test_a_card_taken_out_and_put_back_is_there_again(self, catalog):
        repo = self._with_a_card()

        self._post(catalog, repo, cards={"entries": {}, "removed": ["Talk 2"]})
        assert self._cards(repo) == {}
        self._post(catalog, repo, cards={"entries": {"Talk 2": self._OFF}})

        assert self._cards(repo)["Talk 2"]["enabled"] is False

    def test_a_note_type_put_back_brings_its_cards(self, catalog):
        repo = FakeRepo({"teacher_note": {"note_types": {}}})
        cards = {"entries": {"Card 1": self._OFF}, "removed": []}
        entry = {"enabled": True, "model": "", "cards": cards}

        self._of(catalog, repo).save_posted(
            {"note_types": {"entries": {"Basic": entry}, "removed": []}}
        )

        stored = repo.raw_section("teacher_note")["note_types"]["Basic"]
        assert stored["cards"]["Card 1"]["enabled"] is False

    def test_the_learners_endpoints_are_offered_in_an_entry(self, catalog):
        models = ModelChoices(endpoints=("custom:home",))
        form = self._of(catalog, FakeRepo()).payload([self._NAME], models=models)

        (entry,) = form["fields"][0]["noteTypes"]
        picker = next(f for f in entry["fields"] if f["key"] == "model")
        assert "custom:home" in str(picker)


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


#: A bundle with Study Path settings of its own (ADR-128), and its two members.
_OWN = {"learned_share": 0.8, "mock_deck": "2 Exam"}


@pytest.fixture
def course(tmp_path) -> SampleCatalog:
    from tests.plugins.samples.library.library_fakes import (
        write_bundle,
        write_member,
    )

    write_member(tmp_path, "vocab", "Vocab")
    write_member(tmp_path, "speak", "Speak")
    features = {
        "study_path": {
            "defaults": _OWN,
            "members": {
                "vocab": {"role": "learn", "card_roles": {"Recall": "mock"}},
                "speak": {"role": "learn"},
            },
        }
    }
    write_bundle(
        tmp_path, "course", ("vocab", "speak"), manifest={"features": features}
    )
    return SampleCatalog(tmp_path)


def _installed(**sections) -> FakeRepo:
    installed = {
        sample_id: {"version": "1.0.0", "note_type": note_type, "tools": {}}
        for sample_id, note_type in (
            ("course", ""),
            ("vocab", "Vocab"),
            ("speak", "Speak"),
        )
    }
    return FakeRepo({"sample_library": {"installed": installed}, **sections})


def _bundle_form(catalog, repo: FakeRepo, pane: str = "course") -> FeatureSettings:
    from omnia.plugins.samples.sample import StudyPathFeature

    declarations = FeatureDeclarations(catalog, repo, ["Vocab", "Speak"])
    return FeatureSettings(StudyPathFeature, declarations, repo, catalog.get(pane))


class TestABundlesOwnSettings:
    """ADR-128: the bundle's form edits ``[study_path].bundles.<id>``, nothing flat."""

    def test_it_opens_on_what_the_bundle_declares_installed_or_not(self, course):
        for repo in (_installed(), FakeRepo()):
            form = _bundle_form(course, repo)

            assert form.bundle == "course"
            values = form.values()
            assert (values["learned_share"], values["mock_deck"]) == (0.8, "2 Exam")
            assert values["learn_deck"] == "1 Learn"  # what it leaves to the model

    def test_its_stored_block_layers_over_that_and_the_flat_keys_do_not(self, course):
        repo = _installed(
            study_path={
                "learned_share": 0.6,
                "daily_mock_unlocks": 4,
                "bundles": {"course": {"mock_deck": "Exams"}},
            }
        )

        values = _bundle_form(course, repo).values()

        assert (values["learned_share"], values["mock_deck"]) == (0.8, "Exams")
        assert values["daily_mock_unlocks"] == 1

    def test_a_save_merges_the_change_into_its_block_alone(self, course):
        repo = _installed(
            study_path={
                "daily_mock_unlocks": 4,
                "bundles": {"course": {"later": 1}, "other": {"x": 2}},
            }
        )

        error = _bundle_form(course, repo).save_posted({"daily_mock_unlocks": 2})

        assert error == ""
        assert repo.sections["study_path"] == {
            "daily_mock_unlocks": 4,
            "bundles": {
                "course": {"later": 1, "daily_mock_unlocks": 2},
                "other": {"x": 2},
            },
        }

    def test_a_member_switch_is_its_note_types_entry(self, course):
        repo = _installed()

        _bundle_form(course, repo).save_posted({"note_types:Vocab": False})

        assert repo.sections["study_path"] == {
            "note_types": {"Vocab": {"enabled": False}}
        }

    def test_a_value_the_model_refuses_writes_nothing(self, course):
        repo = _installed()

        error = _bundle_form(course, repo).save_posted({"learned_share": 5})

        assert error.startswith("Not saved") and repo.writes == []

    @pytest.mark.parametrize("pane", ["", "vocab", "gone"])
    def test_any_other_form_edits_the_shared_settings(self, course, pane):
        repo = _installed()
        form = _bundle_form(course, repo, pane)

        assert form.bundle == ""
        assert form.values()["learned_share"] == 0.9
        form.save_posted({"daily_mock_unlocks": 2})
        assert repo.sections["study_path"] == {"daily_mock_unlocks": 2}

    def test_defaults_that_do_not_parse_read_as_the_features_own(
        self, tmp_path, caplog
    ):
        from tests.plugins.samples.library.library_fakes import (
            write_bundle,
            write_member,
        )

        write_member(tmp_path, "vocab", "Vocab")
        features = {
            "study_path": {
                "defaults": {"learned_share": "most"},
                "members": {"vocab": {"role": "learn"}},
            }
        }
        write_bundle(tmp_path, "course", ("vocab",), manifest={"features": features})
        repo = _installed()

        form = _bundle_form(SampleCatalog(tmp_path), repo)

        assert form.bundle == "course" and form.values()["learned_share"] == 0.9
        assert form.save_posted({"daily_mock_unlocks": 2}) == ""
        assert repo.sections["study_path"]["bundles"] == {
            "course": {"daily_mock_unlocks": 2}
        }
        assert "declares study_path defaults that do not parse" in caplog.text
