"""Memory Stages' settings page: what it draws, checks and saves (form.MemoryStagesForm).

Over a real config repository (what Save writes is read back from the files) and a stand-in for
the collection (:class:`_Inspector`). The page reports what the learner did; whether that is a
change is decided here, so an untouched note type, threshold or overlay is written back exactly
as it was stored.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Optional

import pytest

from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.gui.reviewing.word_mastery.form import MemoryStagesForm
from omnia.plugins.reviewing.word_mastery.stages.setup_checks import SetupWarning

_ROLES = {
    "enabled": True,
    "core_templates": ["Typing"],
    "relation_templates": ["Synonyms"],
    "truth_templates": ["Typing"],
    "a_future_key": 1,
}


class _Inspector:
    """The collection, as a test says it is; every check it ran, and what it found."""

    def __init__(
        self,
        collection: list[str],
        *,
        found: Optional[Mapping[str, list[str]]] = None,
    ) -> None:
        self.collection = collection
        self.found = dict(found or {})
        self.checked: list[tuple[str, Any, Any]] = []

    def note_types(self) -> list[str]:
        return list(self.collection)

    @staticmethod
    def templates(_name: str) -> list[str]:
        return ["Typing", "Synonyms"]

    @staticmethod
    def typed_templates(_name: str) -> list[str]:
        return ["Typing"]

    @staticmethod
    def fields(_name: str) -> list[str]:
        return ["Front", "Back", "Cue"]

    def check(self, name: str, roles: Any, spec: Any) -> list[SetupWarning]:
        self.checked.append((name, roles, spec))
        return [SetupWarning.of(code) for code in self.found.get(name, [])]


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


def _form(
    repo: ConfigRepository,
    stored: Mapping[str, Any],
    collection: list[str],
    **section: Any,
) -> tuple[MemoryStagesForm, _Inspector]:
    repo.update_section("word_mastery", {"note_types": dict(stored), **section})
    inspector = _Inspector(collection)
    return MemoryStagesForm(repo, inspector), inspector


def _stored(repo: ConfigRepository) -> dict[str, Any]:
    return repo.raw_section("word_mastery")["note_types"]


def _state(form: MemoryStagesForm, name: str) -> dict[str, Any]:
    """The editor's state as the page starts it from what Python sent: untouched."""
    data = form.note_type(name, "en")
    return {
        "roles": {t["name"]: t["role"] for t in data["templates"]},
        "overlayTemplates": {t["name"]: t["overlay"] for t in data["templates"]},
        "clicked": [],
        "formats": data["formats"],
        "overlay": {
            "switch": data["overlay"]["switch"],
            "mode": data["overlay"]["mode"],
            **{p["key"]: p["value"] for p in data["overlay"]["pickers"]},
        },
    }


class TestWhatThePageDraws:
    def test_the_enabled_note_types_are_listed_and_a_lost_one_marked(self, repo):
        stored = {
            "Vocab": dict(_ROLES),
            "Verbs": {"enabled": False},
            "Gone": dict(_ROLES),
        }
        form, _ = _form(repo, stored, ["Vocab", "Verbs", "Basic"])

        types = form.payload("en")["noteTypes"]

        assert types["chosen"] == ["Vocab", "Gone"]
        assert types["missing"] == ["Gone"]
        assert types["collection"] == ["Vocab", "Verbs", "Basic"]

    def test_thresholds_are_shown_in_the_learners_units(self, repo):
        form, _ = _form(repo, {}, [], usage_retrievability=0.855, slow_answer_ms=12000)

        rows = {
            row["key"]: row
            for section in form.payload("en")["sections"]
            for row in section["rows"]
        }

        assert rows["usage_retrievability"]["value"] == 85.5
        assert rows["usage_retrievability"]["suffix"].strip() == "%"
        assert rows["slow_answer_ms"]["value"] == 12.0
        assert rows["expose_to_templates"]["unit"] == "switch"

    def test_every_section_is_in_one_column(self, repo):
        form, _ = _form(repo, {}, [])
        payload = form.payload("en")

        drawn = [section_id for column in payload["columns"] for section_id in column]
        assert sorted(drawn) == sorted(section["id"] for section in payload["sections"])

    def test_a_configured_note_types_editor_shows_its_stored_roles(self, repo):
        form, _ = _form(repo, {"Vocab": dict(_ROLES)}, ["Vocab"])

        data = form.note_type("Vocab", "en")

        assert [(t["name"], t["role"]) for t in data["templates"]] == [
            ("Typing", "truth"),
            ("Synonyms", "relation"),
        ]
        assert data["missing"] is False

    def test_a_new_note_type_is_offered_typed_as_truth_the_rest_core(self, repo):
        form, _ = _form(repo, {}, ["Basic"])

        data = form.note_type("Basic", "en")

        assert [(t["name"], t["role"]) for t in data["templates"]] == [
            ("Typing", "truth"),
            ("Synonyms", "core"),
        ]

    def test_a_stored_overlay_switch_is_its_own_and_a_lost_field_kept(self, repo):
        entry = {
            **_ROLES,
            "answer_field": "Gone",
            "overlay_templates": {"Synonyms": True},
        }
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])

        data = form.note_type("Vocab", "en")
        answer = data["overlay"]["pickers"][0]

        assert [(t["name"], t["own"], t["overlay"]) for t in data["templates"]] == [
            ("Typing", False, True),
            ("Synonyms", True, True),
        ]
        assert answer["key"] == "answer_field" and answer["value"] == "Gone"
        assert answer["options"][0] == {"value": "", "label": "(none)", "stale": False}
        assert answer["options"][-1]["stale"] is True


class TestTheNoteTypeList:
    """Adding and removing note types: the saved map must not notice anything else."""

    def test_an_untouched_save_writes_the_map_back_exactly(self, repo):
        stored = {"Vocab": dict(_ROLES), "Gone": {"enabled": True}}
        form, _ = _form(repo, stored, ["Vocab", "Basic"])

        answer = form.save(
            {
                "chosen": ["Vocab", "Gone"],
                "noteTypes": {"Vocab": _state(form, "Vocab")},
            },
            "en",
        )

        assert answer == {"saved": True, "warning": ""}
        assert _stored(repo) == stored

    def test_removing_a_note_type_disables_it_and_keeps_its_roles(self, repo):
        form, _ = _form(repo, {"Vocab": dict(_ROLES)}, ["Vocab"])

        form.save({"chosen": []}, "en")

        assert _stored(repo) == {"Vocab": {**_ROLES, "enabled": False}}

    def test_adding_a_disabled_note_type_back_only_re_enables_it(self, repo):
        form, _ = _form(repo, {"Vocab": {**_ROLES, "enabled": False}}, ["Vocab"])

        form.save({"chosen": ["Vocab"]}, "en")

        assert _stored(repo) == {"Vocab": dict(_ROLES)}

    def test_adding_a_new_note_type_writes_its_offered_roles(self, repo):
        form, _ = _form(repo, {}, ["Vocab", "Basic"])

        form.save({"chosen": ["Basic"]}, "en")

        assert _stored(repo) == {
            "Basic": {
                "enabled": True,
                "core_templates": ["Typing", "Synonyms"],
                "relation_templates": [],
                "truth_templates": ["Typing"],
            }
        }

    def test_a_note_type_never_added_gets_no_entry(self, repo):
        form, _ = _form(repo, {}, ["Vocab", "Basic"])

        form.save({"chosen": []}, "en")

        assert _stored(repo) == {}

    def test_a_name_the_page_may_not_list_is_ignored(self, repo):
        form, _ = _form(repo, {}, ["Vocab"])

        form.save({"chosen": ["Invented"]}, "en")

        assert _stored(repo) == {}


class TestAnEditedNoteType:
    def test_a_changed_role_rewrites_its_lists_and_keeps_its_other_keys(self, repo):
        form, _ = _form(repo, {"Vocab": dict(_ROLES)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["roles"]["Synonyms"] = "core"

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        assert _stored(repo)["Vocab"] == {
            **_ROLES,
            "core_templates": ["Typing", "Synonyms"],
            "relation_templates": [],
        }

    def test_formats_are_written_only_when_changed_and_an_unknown_one_kept(self, repo):
        entry = {**_ROLES, "formats": ["choice", "produce", "from_the_future"]}
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])
        state = _state(form, "Vocab")
        state["formats"] = ["choice"]

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        assert _stored(repo)["Vocab"]["formats"] == ["choice", "from_the_future"]

    def test_no_format_left_reads_as_unchanged(self, repo):
        form, _ = _form(repo, {"Vocab": dict(_ROLES)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["formats"] = []

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        assert "formats" not in _stored(repo)["Vocab"]


class TestTheAnswerOverlay:
    _STORED = {
        **_ROLES,
        "answer_field": "Back",
        "answer_mode": "a mode from the future",
    }

    def test_an_untouched_overlay_writes_nothing(self, repo):
        form, _ = _form(repo, {"Vocab": dict(self._STORED)}, ["Vocab"])

        form.save(
            {"chosen": ["Vocab"], "noteTypes": {"Vocab": _state(form, "Vocab")}}, "en"
        )

        # The unknown stored mode shows as Type and is left as stored.
        assert _stored(repo)["Vocab"] == self._STORED

    def test_changed_pickers_and_mode_are_written(self, repo):
        form, _ = _form(repo, {"Vocab": dict(self._STORED)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["overlay"].update(mode="say", cue_field="Cue", group_field="Front")

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        entry = _stored(repo)["Vocab"]
        assert (entry["answer_mode"], entry["cue_field"], entry["group_field"]) == (
            "say",
            "Cue",
            "Front",
        )

    def test_a_clicked_card_type_switch_is_written_a_following_one_not(self, repo):
        form, _ = _form(repo, {"Vocab": dict(self._STORED)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["overlayTemplates"] = {"Typing": False, "Synonyms": True}
        state["clicked"] = ["Typing"]

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        assert _stored(repo)["Vocab"]["overlay_templates"] == {"Typing": False}

    def test_the_overlay_switch_is_written_when_turned_off(self, repo):
        form, _ = _form(repo, {"Vocab": dict(self._STORED)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["overlay"]["switch"] = False

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

        assert _stored(repo)["Vocab"]["overlay"] is False

    def test_the_check_reads_the_edit(self, repo):
        form, inspector = _form(repo, {"Vocab": dict(self._STORED)}, ["Vocab"])
        state = _state(form, "Vocab")
        state["overlay"].update(mode="say", group_field="Front")

        form.checks("Vocab", state, "en")

        _name, _roles, spec = inspector.checked[-1]
        assert (
            spec.spoken and spec.group_field == "Front" and spec.answer_field == "Back"
        )


class TestTheThresholds:
    def test_an_untouched_threshold_is_written_back_exactly(self, repo):
        form, _ = _form(repo, {}, [], usage_retrievability=0.8555)
        shown = next(
            row["value"]
            for section in form.payload("en")["sections"]
            for row in section["rows"]
            if row["key"] == "usage_retrievability"
        )

        form.save({"chosen": [], "thresholds": {"usage_retrievability": shown}}, "en")

        assert repo.raw_section("word_mastery")["usage_retrievability"] == 0.8555

    def test_a_changed_threshold_is_converted_to_its_stored_unit(self, repo):
        form, _ = _form(repo, {}, [])

        form.save(
            {
                "chosen": [],
                "thresholds": {"usage_retrievability": 90, "slow_answer_ms": 15},
            },
            "en",
        )

        section = repo.raw_section("word_mastery")
        assert section["usage_retrievability"] == 0.9
        assert section["slow_answer_ms"] == 15000

    def test_a_value_that_is_not_a_number_keeps_what_is_stored(self, repo):
        form, _ = _form(repo, {}, [], daily_unlock_cap=7)

        form.save({"chosen": [], "thresholds": {"daily_unlock_cap": None}}, "en")

        assert repo.raw_section("word_mastery")["daily_unlock_cap"] == 7

    def test_a_value_the_model_refuses_is_not_written(self, repo):
        form, _ = _form(repo, {}, [], usage_retrievability=0.85)

        answer = form.save(
            {"chosen": [], "thresholds": {"usage_retrievability": 250}}, "en"
        )

        assert "not saved" in answer["error"]
        assert repo.raw_section("word_mastery")["usage_retrievability"] == 0.85


class TestTheCheckBeforeSaving:
    """A save judges only the note types added or changed since the last one.

    A setup that cannot work is not saved and says why; one that only looks wrong is saved, and
    says what looks wrong.
    """

    _ENTRY = {"enabled": True, "core_templates": ["Typing"], "truth_templates": []}

    def _form(self, repo, found):
        form, inspector = _form(
            repo,
            {"Vocab": dict(self._ENTRY), "Verbs": dict(self._ENTRY)},
            ["Vocab", "Verbs", "Basic"],
        )
        inspector.found = found
        return form

    def test_problems_of_untouched_note_types_do_not_stop_the_save(self, repo):
        form = self._form(repo, {"Vocab": ["no_main"]})

        assert form.save({"chosen": ["Vocab", "Verbs"]}, "en") == {
            "saved": True,
            "warning": "",
        }

    def test_an_added_note_type_that_cannot_work_is_not_saved_and_says_why(self, repo):
        form = self._form(repo, {"Basic": ["no_main"], "Vocab": ["no_main"]})

        answer = form.save({"chosen": ["Vocab", "Verbs", "Basic"]}, "en")

        assert answer == {
            "error": "Not saved — Basic: No card type is Truth or Core, so the note's "
            "strength has nothing to be read from."
        }
        assert "Basic" not in _stored(repo)  # nothing written

    def test_an_added_note_type_that_only_looks_wrong_is_saved_with_the_warning(
        self, repo
    ):
        form = self._form(repo, {"Basic": ["overlay_cloze"], "Vocab": ["no_main"]})

        answer = form.save({"chosen": ["Vocab", "Verbs", "Basic"]}, "en")

        assert answer["saved"] is True and "Basic" in _stored(repo)
        assert answer["warning"].startswith("Saved, but it looks wrong — Basic: ")
        assert (
            "Vocab" not in answer["warning"]
        )  # untouched: its problem is not judged here

    def test_a_changed_note_type_counts_as_edited(self, repo):
        form = self._form(repo, {"Verbs": ["no_main"]})
        state = _state(form, "Verbs")
        state["roles"]["Synonyms"] = "relation"
        untouched = _state(form, "Vocab")

        answer = form.save(
            {
                "chosen": ["Vocab", "Verbs"],
                "noteTypes": {"Verbs": state, "Vocab": untouched},
            },
            "en",
        )

        assert answer["error"].startswith("Not saved — Verbs: ")

    def test_the_values_are_handed_over_just_before_they_are_written(self, repo):
        form = self._form(repo, {})
        handed: list = []

        def before_write(values):
            handed.append((dict(values), dict(_stored(repo))))

        form.save({"chosen": ["Vocab"]}, "en", before_write=before_write)

        values, stored_then = handed[0]
        assert values["note_types"]["Verbs"]["enabled"] is False
        assert stored_then["Verbs"]["enabled"] is True  # not written yet
        assert _stored(repo)["Verbs"]["enabled"] is False

    def test_a_refused_save_hands_nothing_over(self, repo):
        form = self._form(repo, {"Basic": ["no_main"]})
        handed: list = []

        form.save({"chosen": ["Basic"]}, "en", before_write=handed.append)

        assert handed == []


class TestTheExplanations:
    def test_a_settings_page_says_its_value_now_and_how_it_is_stored(self, repo):
        form, _ = _form(repo, {}, [])

        page = form.help("setting", "usage_retrievability", "en", 90)

        assert page["html"].startswith("<h2 ")
        assert (
            "Now: 90 %" in page["html"] and "usage_retrievability = 0.9" in page["html"]
        )

    def test_a_settings_terms_link_to_the_shared_glossary(self, repo):
        form, _ = _form(repo, {}, [])

        page = form.help("setting", "usage_stability_days", "en")["html"]

        assert (
            'data-href="../glossary/README.md#fsrs-stability-and-retrievability"'
            in page
        )
        assert "term:" not in page

    def test_there_are_no_term_or_glossary_pages_of_its_own(self, repo):
        form, _ = _form(repo, {}, [])

        assert form.help("term", "stability", "en") == {}
        assert form.help("glossary", "", "en") == {}
        assert form.help("setting", "nope", "en") == {}
        assert form.help("javascript", "x", "en") == {}

    def test_the_page_is_told_where_its_terms_are_in_the_glossary(self, repo):
        form, _ = _form(repo, {}, [])

        links = form.payload("en")["glossary"]

        assert links == {
            "terms": "../glossary/README.md#omnia--memory-stages",
            "formats": "../glossary/README.md#formats-these-cards-can-show",
        }

    def test_the_vietnamese_page_is_in_vietnamese(self, repo):
        form, _ = _form(repo, {}, [])

        english = form.help("setting", "hold_below", "en")["html"]
        vietnamese = form.help("setting", "hold_below", "vi")["html"]

        assert english != vietnamese
        assert form.payload("vi")["ui"]["heading"]


class TestTheWordsItNeeds:
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_picker_has_its_blank_words_and_a_page(self, language):
        from omnia.gui.reviewing.word_mastery.form import MODES, PICKERS
        from omnia.gui.reviewing.word_mastery.help import HelpBook

        text = HelpBook.shipped().text(language)
        for key, blank in PICKERS:
            assert text.ui[blank].strip() and key in text.settings, key
        for _value, words in MODES:
            assert text.ui[words].strip()
