"""The Features pane: the features samples share, one tab each (ADR-040, ADR-158).

What it offers to add (the installed samples' note types only), what it says when nothing is
installed, that a note type added here makes its sample's page point to the feature, and that
an existing learner's settings read as stored wherever their feature is drawn now.
"""

from __future__ import annotations

import copy
from pathlib import Path
from typing import Optional

import pytest

from omnia.core.language.guides import GuideCatalog
from omnia.gui.samples.library.leads import CardFronts
from omnia.gui.samples.library.pane import SamplePanes
from omnia.gui.shell.settings.form.choices.collection import CollectionChoices
from omnia.plugins.samples.library.catalog import SampleCatalog
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.library_fakes import FakeRepo

_INTERVIEW = "Interview Speaking"
_VOCAB = "AnkiVocabulary"
_NAMES = (_VOCAB, "Basic", _INTERVIEW)

#: The collection the forms' pickers read.
_CHOICES = CollectionChoices(
    note_types=tuple(sorted(_NAMES)),
    fields_by_note_type={
        _INTERVIEW: ("Prompt", "Answer", "Say", "Back"),
        _VOCAB: ("Word", "Meaning"),
        "Basic": ("Front", "Back"),
    },
)

#: An existing learner's config as it is stored today: Interview Speaking installed (at an older
#: version), Conversation View customised on it and turned off on Basic, the old plugin switch
#: and old flat field kept, an entry for a note type since deleted, one entry that is not a
#: table, and a key a newer Omnia wrote.
_TODAY = {
    "sample_library": {
        "installed": {
            "interview-speaking": {
                "version": "1.3.0",
                "note_type": _INTERVIEW,
                "tools": {},
            }
        }
    },
    "thread_view": {
        "thread_prefix": "mock::",
        "position": "top_right",
        "show_later_turns": True,
        "question_field": "Q",
        "note_types": {
            _INTERVIEW: {"enabled": True, "answer_field": "Say"},
            "Basic": {"enabled": False, "question_field": "Front"},
            "Gone": {"enabled": True},
            "Odd": "not a table",
        },
        "future_key": 7,
    },
}


class _Reader:
    def __init__(self, names: tuple[str, ...] = _NAMES) -> None:
        self.names = list(names)

    def note_types(self) -> list[str]:
        return list(self.names)

    @staticmethod
    def same_name(_sample, _names):
        return None

    def fronts(self, name):
        return CardFronts()

    @staticmethod
    def names_of(_name):
        return None


@pytest.fixture(scope="module")
def catalog() -> SampleCatalog:
    return SampleCatalog(REPO_ROOT / "docs" / "samples")


def _panes(catalog, tmp_path: Path, repo: Optional[FakeRepo] = None) -> SamplePanes:
    return SamplePanes(
        repo if repo is not None else FakeRepo(),
        GuideCatalog(REPO_ROOT / "docs" / "guidance"),
        catalog=catalog,
        tools_dir=tmp_path / "tools",
        reader=_Reader(),
    )


def _installed(*sample_ids: str, catalog: SampleCatalog) -> dict:
    return {
        "sample_library": {
            "installed": {
                sample_id: {
                    "version": catalog.get(sample_id).manifest.version,
                    "note_type": catalog.get(sample_id).note_type.name,
                    "tools": {},
                }
                for sample_id in sample_ids
            }
        }
    }


def _form(payload: dict) -> dict:
    """Conversation View's form of a Features pane payload."""
    return next(f for f in payload["features"] if f["id"] == "thread_view")


def _rows(form: dict) -> dict:
    """Each note type the form's map lists, by name, with its entry's values."""
    (table,) = [f for f in form["fields"] if f["key"] == "note_types"]
    return {
        row["name"]: {
            "stored": row["stored"],
            "inCollection": row["inCollection"],
            **{f["key"]: f["value"] for f in row["fields"]},
        }
        for row in table["noteTypes"]
    }


def _shared(form: dict) -> dict:
    return {f["key"]: f["value"] for f in form["fields"] if f["key"] != "note_types"}


class TestItsTabs:
    def test_one_tab_per_feature_samples_share_with_its_guide(self, catalog, tmp_path):
        tabs = _panes(catalog, tmp_path).features_pane.tabs()

        assert [(tab.id, tab.name) for tab in tabs] == [
            ("thread_view", "Conversation View"),
            ("step_through", "Step-through"),
            ("lesson_walk", "Idea by Idea"),
            ("teacher_note", "Teacher's Note"),
        ]
        assert all(tab.has_guide and tab.description for tab in tabs)


class TestWhatItOffers:
    def test_nothing_installed_offers_nothing_and_says_why(self, catalog, tmp_path):
        payload = _panes(catalog, tmp_path).features_pane.payload(choices=_CHOICES)

        assert payload["note"].startswith("Only the note types of installed samples")
        # Interview Speaking is in the collection under its own name, so it is listed (the
        # sample's declaration), but nothing can be added.
        assert list(_rows(_form(payload))) == [_INTERVIEW]
        assert [r["stored"] for r in _rows(_form(payload)).values()] == [True]

    def test_only_the_installed_samples_note_types_are_offered(self, catalog, tmp_path):
        repo = FakeRepo(_installed("ankivocabulary", catalog=catalog))
        payload = _panes(catalog, tmp_path, repo).features_pane.payload(
            choices=_CHOICES
        )

        rows = _rows(_form(payload))
        assert payload["note"] == ""
        assert {name: row["stored"] for name, row in rows.items()} == {
            _INTERVIEW: True,
            _VOCAB: False,
        }
        assert "Basic" not in rows  # in the collection, but no sample's note type

    def test_a_note_type_offered_starts_on_with_fields_it_has(self, catalog, tmp_path):
        repo = FakeRepo(_installed("ankivocabulary", catalog=catalog))
        payload = _panes(catalog, tmp_path, repo).features_pane.payload(
            choices=_CHOICES
        )

        vocab = _rows(_form(payload))[_VOCAB]
        assert vocab["enabled"] is True
        # Prompt/Answer/Back are not AnkiVocabulary's fields: they start blank.
        assert (vocab["question_field"], vocab["answer_field"]) == ("", "")

    def test_a_section_that_does_not_parse_still_opens(self, catalog, tmp_path):
        repo = FakeRepo({"thread_view": {"note_types": {"X": {"enabled": "no"}}}})

        payload = _panes(catalog, tmp_path, repo).features_pane.payload()

        assert _form(payload)["id"] == "thread_view"


def _listed(panes, sample) -> list[str]:
    """The features the sample's page lists, by id."""
    return [row["target"]["tab"] for row in panes.payload(sample)["used"]]


class TestTheSamplesPagePointsHere:
    def test_adding_a_note_type_makes_its_sample_pane_list_the_feature(
        self, catalog, tmp_path
    ):
        repo = FakeRepo(_installed("ankivocabulary", catalog=catalog))
        panes = _panes(catalog, tmp_path, repo)
        vocab = catalog.get("ankivocabulary")
        # Its own feature (Wordweb by voice) is listed: it declares it.
        assert _listed(panes, vocab) == ["wordweb_voice"]
        entry = {
            "enabled": True,
            "question_field": "Word",
            "answer_field": "Meaning",
            "fallback_field": "",
        }

        error = panes.save_feature(
            panes.feature("thread_view"),
            {"note_types": {"entries": {_VOCAB: entry}, "removed": []}},
        )

        assert error == ""
        stored = repo.sections["thread_view"]["note_types"][_VOCAB]
        # A blank where the default is not blank is a choice, and is kept (NoteTypeMap).
        assert stored == {**entry, "fallback_field": ""}
        payload = panes.payload(vocab, choices=_CHOICES)
        assert [row["target"]["tab"] for row in payload["used"]] == [
            "wordweb_voice",
            "thread_view",
        ]
        assert payload["featuresNote"] == ""
        # One place: the page has the way to it, not a second form of the same entry.
        assert [f["id"] for f in payload["features"]] == ["wordweb_voice"]
        added = payload["used"][1]["target"]
        assert (added["pane"], added["note_type"]) == ("samples:features", _VOCAB)
        rows = _rows(_form(panes.features_pane.payload(choices=_CHOICES)))
        assert rows[_VOCAB]["question_field"] == "Word"

    def test_removing_it_takes_the_feature_off_its_sample_pane(self, catalog, tmp_path):
        sections = _installed("ankivocabulary", catalog=catalog)
        sections["thread_view"] = {"note_types": {_VOCAB: {"enabled": True}}}
        repo = FakeRepo(sections)
        panes = _panes(catalog, tmp_path, repo)
        vocab = catalog.get("ankivocabulary")
        assert _listed(panes, vocab) == ["wordweb_voice", "thread_view"]

        panes.save_feature(
            panes.feature("thread_view"),
            {"note_types": {"entries": {}, "removed": [_VOCAB]}},
        )

        assert repo.sections["thread_view"]["note_types"] == {}
        assert _listed(panes, vocab) == ["wordweb_voice"]

    def test_a_feature_added_to_a_sample_not_installed_is_not_listed_there(
        self, catalog, tmp_path
    ):
        # Not installed: its pane lists only what it declares, whatever is stored.
        repo = FakeRepo({"thread_view": {"note_types": {_VOCAB: {"enabled": True}}}})

        payload = _panes(catalog, tmp_path, repo).payload(catalog.get("ankivocabulary"))

        assert [row["target"]["tab"] for row in payload["used"]] == ["wordweb_voice"]


class TestTodaysSettingsAfterTheUpdate:
    """An existing learner's stored settings read the same, and opening writes nothing."""

    def test_every_page_opens_without_writing(self, catalog, tmp_path):
        repo = FakeRepo(_TODAY, enabled={"thread_view": True})
        panes = _panes(catalog, tmp_path, repo)

        panes.features_pane.payload(choices=_CHOICES)
        panes.payload(catalog.get("interview-speaking"), choices=_CHOICES)
        panes.models()

        assert repo.writes == []
        assert repo.sections == _TODAY

    def test_the_shared_settings_read_as_stored(self, catalog, tmp_path):
        repo = FakeRepo(_TODAY, enabled={"thread_view": True})

        form = _form(_panes(catalog, tmp_path, repo).features_pane.payload())

        assert _shared(form) == {
            "thread_prefix": "mock::",
            "step_prefix": "thread-step::",
            "part_prefix": "thread-part::",
            "position": "top_right",
            "show_later_turns": True,
            "hide_unreached_answers": False,
        }

    def test_each_note_types_entry_reads_as_it_did(self, catalog, tmp_path):
        repo = FakeRepo(_TODAY, enabled={"thread_view": True})

        rows = _rows(
            _form(
                _panes(catalog, tmp_path, repo).features_pane.payload(choices=_CHOICES)
            )
        )

        assert rows[_INTERVIEW] == {
            "stored": True,
            "inCollection": True,
            "enabled": True,
            "question_field": "Prompt",
            "answer_field": "Say",
            "fallback_field": "Back",
            "follow_ups_field": "FollowUps",
            "key_phrases_field": "KeyPhrases",
            "mock_field": "MockCard",
            "rubric_field": "Back",
        }
        assert rows["Basic"]["enabled"] is False
        assert rows["Basic"]["question_field"] == "Front"
        assert rows["Gone"]["inCollection"] is False and rows["Gone"]["stored"]
        assert "Odd" not in rows  # not a table: kept as stored, never drawn

    @pytest.mark.parametrize(
        ("feature_id", "page", "own", "setting"),
        [
            ("wordweb_voice", "ankivocabulary", _VOCAB, ("family_audio_field", "Word")),
            ("band_estimate", "ielts", "IELTS Writing", ("skill", "speaking")),
            ("add_film", "movie-listening", "Movie Listening", None),
        ],
    )
    def test_a_feature_that_left_this_pane_keeps_all_it_had_on_its_samples_page(
        self, catalog, tmp_path, feature_id, page, own, setting
    ):
        """What was set here for a feature of one sample is drawn, and saved, on its page."""
        extra = {"enabled": True, **(dict([setting]) if setting else {})}
        flat = {
            "band_estimate": {"run": "auto"},
            "add_film": {"picture": "clear", "compare": False},
        }.get(feature_id, {})
        section = {**flat, "note_types": {own: {"enabled": False}, "Basic": extra}}
        record = {"version": "1.0.0", "note_type": own, "tools": {}}
        repo = FakeRepo({feature_id: {**copy.deepcopy(section), "future_key": 7}})
        repo.sections["sample_library"] = {
            "installed": {("ielts-writing" if page == "ielts" else page): record}
        }
        panes = _panes(catalog, tmp_path, repo)
        panes._reader.names.append(own)
        choices = CollectionChoices(
            note_types=(own, "Basic"),
            fields_by_note_type={own: ("Word",), "Basic": ("Front", "Word")},
        )

        def drawn() -> dict:
            blocks = panes.payload(catalog.get(page), choices=choices)["features"]
            return next(f for f in blocks if f["id"] == feature_id)

        assert feature_id not in {tab.id for tab in panes.features_pane.tabs()}
        rows = _rows(drawn())
        assert list(rows) == [own, "Basic"]
        assert rows[own]["enabled"] is False
        assert {key: rows["Basic"][key] for key in extra} == extra
        assert {key: _shared(drawn())[key] for key in flat} == flat
        assert repo.writes == []

        error = panes.save_feature(
            panes.feature(feature_id),
            {
                **_shared(drawn()),
                "note_types": {"entries": {"Basic": {**extra, "enabled": False}}},
            },
            pane="sample:" + page,
        )

        assert error == ""
        stored = repo.sections[feature_id]
        assert stored["future_key"] == 7
        assert stored["note_types"] == {
            own: {"enabled": False},
            "Basic": {**extra, "enabled": False},
        }
        assert {key: stored[key] for key in flat} == flat

    def test_study_path_keeps_all_it_had_on_its_courses_pages(self, catalog, tmp_path):
        """Set on the Features pane before: its shared settings, a role given to a course's
        member, and another sample's note type. All of it is Interview Prep's page's now, save
        what is IELTS's own."""
        quiz, reading = "Learning Quiz", "IELTS Reading"
        stored = {
            "learn_stability_days": 5.0,
            "unlock_counter": {"practice": {"day": 3, "count": 1}},
            "note_types": {
                quiz: {"enabled": False},
                _INTERVIEW: {"enabled": True, "role": "learn"},
                _VOCAB: {"enabled": True, "role": "practice", "card_roles": {"x": 1}},
                "Gone": {"enabled": True, "role": "mock"},
                reading: {"enabled": False},
            },
            "bundles": {"ielts": {"learned_share": 0.7}},
        }
        installed = {
            sample_id: {
                "version": "1.0.0",
                "note_type": getattr(catalog.get(sample_id).note_type, "name", ""),
                "tools": {},
            }
            for sample_id in (
                "ankivocabulary",
                "interview-prep",
                "interview-speaking",
                "learning-quiz",
                "ielts",
                "ielts-reading",
            )
        }
        repo = FakeRepo(
            {
                "sample_library": {"installed": installed},
                "study_path": copy.deepcopy(stored),
            }
        )
        panes = _panes(catalog, tmp_path, repo)
        names = (*_NAMES, quiz, reading)
        panes._reader.names = list(names)
        choices = CollectionChoices(
            note_types=names, fields_by_note_type={name: () for name in names}
        )

        def drawn(page: str) -> dict:
            blocks = panes.payload(catalog.get(page), choices=choices)["features"]
            return next(f for f in blocks if f["id"] == "study_path")

        assert "study_path" not in {tab.id for tab in panes.features_pane.tabs()}
        prep, ielts = drawn("interview-prep"), drawn("ielts")
        assert _shared(prep)["learn_stability_days"] == 5.0
        assert _shared(prep)["note_types:Learning Quiz"] is False
        # A member with a role of its own is drawn once, with that role; then the others.
        assert "note_types:" + _INTERVIEW not in _shared(prep)
        roles = {n: (r["enabled"], r["role"]) for n, r in _rows(prep).items()}
        assert roles == {
            _INTERVIEW: (True, "learn"),
            _VOCAB: (True, "practice"),
            "Gone": (True, "mock"),
        }
        assert prep["fields"][-1]["fixed"] is True
        assert _shared(ielts)["learned_share"] == 0.7
        assert _shared(ielts)["note_types:" + reading] is False
        assert "note_types" not in {f["key"] for f in ielts["fields"]}
        vocab = panes.payload(catalog.get("ankivocabulary"), choices=choices)["used"]
        assert vocab[-1]["target"]["tab"] == "study_path"
        assert vocab[-1]["target"]["pane"] == "sample:interview-prep"
        assert repo.writes == []

        error = panes.save_feature(
            panes.feature("study_path"),
            {
                **_shared(prep),
                "note_types": {
                    "entries": {_VOCAB: {"enabled": True, "role": "learn"}},
                    "removed": [],
                },
            },
            pane="sample:interview-prep",
        )

        assert error == ""
        after = copy.deepcopy(stored)
        after["note_types"][_VOCAB]["role"] = "learn"
        assert repo.sections["study_path"] == after

    def test_a_save_from_the_features_pane_keeps_what_it_does_not_draw(
        self, catalog, tmp_path
    ):
        repo = FakeRepo(copy.deepcopy(_TODAY), enabled={"thread_view": True})
        panes = _panes(catalog, tmp_path, repo)

        panes.save_feature(panes.feature("thread_view"), {"position": "bottom_left"})

        stored = repo.sections["thread_view"]
        assert stored["position"] == "bottom_left"
        assert stored["future_key"] == 7 and stored["question_field"] == "Q"
        assert stored["note_types"] == _TODAY["thread_view"]["note_types"]
