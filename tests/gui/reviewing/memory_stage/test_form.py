"""Memory Stages' settings page: what it draws, checks and saves (form.MemoryStagesForm).

Over a real config repository (what Save writes is read back from the files) and a stand-in for
the collection (:class:`_Inspector`). The page reports what the learner did; whether that is a
change is decided here, so an untouched note type, template or number is written back exactly as
it was stored.
"""

from __future__ import annotations

import copy
from collections.abc import Mapping
from typing import Any, Optional

import pytest

from omnia.core.components.config import ConfigLoader, ConfigRepository
from omnia.gui.reviewing.memory_stage.form import MemoryStagesForm
from omnia.plugins.reviewing.memory_stage.asking.setup_checks import SetupWarning
from omnia.plugins.reviewing.memory_stage.asking.template_spec import SwapPair

_ENTRY = {
    "enabled": True,
    "choice_below": 0.655,
    "a_future_key": 1,
    "templates": {
        "Typing": {"answer_field": "Front", "from_the_future": "x"},
        "Synonyms": {"unlocks_after": "Typing"},
        "Renamed": {"answer_field": "Old"},
    },
}


class _Inspector:
    """The collection, as a test says it is; every check it ran, and what it found."""

    def __init__(
        self, collection: list[str], *, found: Optional[Mapping[str, list[str]]] = None
    ) -> None:
        self.collection = collection
        self.found = dict(found or {})
        # Findings a test writes out in full, by note type.
        self.warnings: dict[str, list[SetupWarning]] = {}
        self.checked: list[tuple[str, Any]] = []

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
        return ["Front", "Back", "Example"]

    @staticmethod
    def sample_notes(_name: str) -> list[dict[str, str]]:
        return [
            {"Front": w, "Back": f"meaning of {w}", "Example": f"I am {w} today."}
            for w in ("resilient", "curious", "fragile", "stubborn")
        ]

    @staticmethod
    def swap_choices(_name: str) -> dict[str, Any]:
        return {
            "Typing": {"front": {"Back": ["Example"]}, "back": {}},
            "Synonyms": {"front": {}, "back": {}},
        }

    @staticmethod
    def open_cards(_name: str) -> dict[str, tuple[int, int]]:
        return {"Typing": (40, 40), "Synonyms": (3, 40)}

    def check(self, name: str, setup: Any) -> list[SetupWarning]:
        self.checked.append((name, setup))
        if name in self.warnings:
            return list(self.warnings[name])
        # Every value any sentence quotes: a sentence takes the ones it names.
        quoted = {"template": "T", "field": "F", "after": "A", "source": "S"}
        return [
            SetupWarning.of(code, templates="T → U → T", **quoted)
            for code in self.found.get(name, [])
        ]


@pytest.fixture
def repo(config_dir) -> ConfigRepository:
    return ConfigRepository(ConfigLoader(config_dir))


def _form(repo, stored, collection, *, found=None, **section):
    repo.update_section(
        "memory_stage", {"note_types": copy.deepcopy(stored), **section}
    )
    inspector = _Inspector(collection, found=found)
    return MemoryStagesForm(repo, inspector), inspector


def _stored(repo) -> dict[str, Any]:
    return repo.raw_section("memory_stage")["note_types"]


def _state(form: MemoryStagesForm, name: str) -> dict[str, Any]:
    """The block's state as the page starts it from what Python sent: untouched."""
    data = form.note_type(name, "en")
    return {
        "thresholds": {row["key"]: row["value"] for row in data["thresholds"]},
        "penalties": {row["key"]: row["value"] for row in data["penalties"]},
        "templates": {t["name"]: dict(t["values"]) for t in data["templates"]},
    }


class TestWhatThePageDraws:
    def test_the_enabled_note_types_are_listed_and_a_lost_one_marked(self, repo):
        stored = {"Vocab": _ENTRY, "Verbs": {"enabled": False}, "Gone": _ENTRY}
        form, _ = _form(repo, stored, ["Vocab", "Verbs", "Basic"])

        types = form.payload("en")["noteTypes"]

        assert types["chosen"] == ["Vocab", "Gone"]
        assert types["missing"] == ["Gone"]

    def test_the_listed_ones_switched_off_and_every_stored_setup(self, repo):
        stored = {
            "Vocab": {**_ENTRY, "running": False},
            "Verbs": {"enabled": False, "running": False},
            "Words": {"enabled": True},
        }
        form, _ = _form(repo, stored, ["Vocab", "Verbs", "Words", "Basic"])

        types = form.payload("en")["noteTypes"]

        # Off: listed and switched off (a removed one is not listed at all).
        assert types["off"] == ["Vocab"]
        # A copy onto any of these replaces its setup, so the picker says so.
        assert types["stored"] == ["Vocab", "Verbs", "Words"]

    def test_the_global_settings_in_the_learners_units(self, repo):
        form, _ = _form(repo, {}, [], hold_below=0.855, choice_spoken_penalty=0.2)

        rows = {row["key"]: row for row in form.payload("en")["global"]}

        assert rows["hold_below"]["value"] == 85.5
        assert rows["choice_spoken_penalty"]["value"] == 20.0
        assert rows["release_to_front"]["value"] is True
        assert rows["hold_below"]["group"] == "unlocking"
        assert rows["release_to_front"]["group"] == "unlocking"
        assert rows["choice_spoken_penalty"]["group"] == "everywhere"
        assert "slow_answer_ms" not in rows

    def test_the_thresholds_one_line_per_kind(self, repo):
        form, _ = _form(repo, {}, [])

        lines = form.payload("en")["lines"]

        assert [line["label"] for line in lines] == [
            "Choice",
            "Type",
            "Secure",
            "Notes unlocked per day",
        ]
        assert [part["key"] for part in lines[1]["parts"]] == [
            "type_stability_days",
            "type_retrievability",
        ]
        assert [part["prefix"] for part in lines[1]["parts"]] == ["from S ≥", "R ≥"]
        assert [line["group"] for line in lines] == [
            "forms",
            "forms",
            "unlocking",
            "unlocking",
        ]
        assert lines[2]["hint"].startswith("A secure card unlocks")

    def test_a_note_types_block(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        data = form.note_type("Vocab", "en")

        thresholds = {row["key"]: row["value"] for row in data["thresholds"]}
        assert (
            thresholds["choice_below"] == 65.5 and thresholds["daily_unlock_cap"] == 10
        )
        assert [p["key"] for p in data["penalties"]] == [
            "fill_blanks",
            "first_last",
            "first_half",
            "scramble",
        ]
        templates = {t["name"]: t for t in data["templates"]}
        assert list(templates) == ["Typing", "Synonyms", "Renamed"]
        assert templates["Renamed"]["stale"] is True
        assert templates["Typing"]["values"]["answer_field"] == "Front"
        assert templates["Typing"]["values"]["swap_share"] == 70.0
        assert templates["Typing"]["values"]["front_swaps"] == []
        assert templates["Typing"]["swaps"]["front"] == {"Back": ["Example"]}
        assert templates["Renamed"]["swaps"] == {"front": {}, "back": {}}
        assert templates["Synonyms"]["values"]["unlocks_after"] == "Typing"
        # How many of each template's cards are open now, for its tab's status.
        assert templates["Synonyms"]["cards"] == [3, 40]
        assert templates["Renamed"]["cards"] == [0, 0]
        assert data["fields"] == ["Front", "Back", "Example"]
        assert data["checks"] == []


class TestSaving:
    def _save(self, form, state=None, name="Vocab", **edit):
        posted = {"chosen": [name], "noteTypes": {name: state} if state else {}, **edit}
        return form.save(posted, "en")

    def test_a_change_merges_only_what_changed(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY, "Other": {"enabled": True}}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "scramble"
        state["thresholds"]["type_stability_days"] = 10

        assert self._save(form, state, chosen=["Vocab", "Other"]) == {
            "saved": True,
            "warning": "",
        }

        stored = _stored(repo)
        assert stored["Other"] == {"enabled": True}
        entry = stored["Vocab"]
        assert entry["choice_below"] == 0.655  # untouched: exactly as stored
        assert entry["type_stability_days"] == 10.0
        assert entry["a_future_key"] == 1
        assert entry["templates"]["Typing"] == {
            "answer_field": "Front",
            "from_the_future": "x",
            "cue_style": "scramble",
        }
        assert entry["templates"]["Renamed"] == {"answer_field": "Old"}
        assert "cue_penalties" not in entry

    def test_a_swap_list_is_written_whole_with_complete_pairs_only(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["front_swaps"] = [
            {"from": "Back", "to": "Example"},
            {"from": "Back", "to": ""},
        ]

        self._save(form, state)

        typing = _stored(repo)["Vocab"]["templates"]["Typing"]
        assert typing["front_swaps"] == [{"from": "Back", "to": "Example", "with": []}]
        assert "back_swaps" not in typing

    def test_an_incomplete_pair_alone_changes_nothing(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["back_swaps"] = [{"from": "", "to": ""}]

        self._save(form, state)

        assert _stored(repo)["Vocab"] == _ENTRY

    def test_old_swap_keys_show_as_pairs_and_stay_stored(self, repo):
        typing = {"answer_field": "Front", "swap_from": "Back", "swap_to": "Example"}
        entry = {**_ENTRY, "templates": {**_ENTRY["templates"], "Typing": typing}}
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])
        state = _state(form, "Vocab")
        assert state["templates"]["Typing"]["front_swaps"] == [
            {"from": "Back", "to": "Example", "with": []}
        ]
        state["templates"]["Typing"]["front_swaps"] = []

        self._save(form, state)

        stored = _stored(repo)["Vocab"]["templates"]["Typing"]
        assert stored["front_swaps"] == [] and stored["swap_from"] == "Back"

    def test_an_untouched_block_writes_nothing(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        self._save(form, _state(form, "Vocab"))
        assert _stored(repo)["Vocab"] == _ENTRY

    def test_a_penalty_change_merges_onto_the_stored_ones(self, repo):
        entry = {**_ENTRY, "cue_penalties": {"scramble": 0.2, "newer": 1}}
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])
        state = _state(form, "Vocab")
        state["penalties"]["first_last"] = 4

        self._save(form, state)

        assert _stored(repo)["Vocab"]["cue_penalties"] == {
            "scramble": 0.2,
            "newer": 1,
            "first_last": 0.04,
        }

    def test_a_blocking_finding_is_not_saved(self, repo):
        form, _ = _form(
            repo, {"Vocab": _ENTRY}, ["Vocab"], found={"Vocab": ["unlock_cycle"]}
        )
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["unlocks_after"] = "Synonyms"

        result = self._save(form, state)

        assert "error" in result and result["error"].startswith("Not saved")
        assert _stored(repo)["Vocab"] == _ENTRY

    def test_a_warning_is_saved_and_said(self, repo):
        form, _ = _form(
            repo, {"Vocab": _ENTRY}, ["Vocab"], found={"Vocab": ["overlay_cloze"]}
        )
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "first_half"

        result = self._save(form, state)

        assert result["saved"] and result["warning"].startswith("Saved, but")

    def test_a_warning_about_one_pair_stays_under_that_pair(self, repo):
        form, inspector = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        inspector.warnings["Vocab"] = [
            SetupWarning.of("swap_not_on_front", template="Typing", field="Example"),
        ]
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["front_swaps"] = [
            {"from": "Back", "to": "Example"}
        ]

        result = self._save(form, state)

        # Saved, and the page's check line under the pair says it: no callout over the page.
        assert result == {"saved": True, "warning": ""}
        assert form.checks("Vocab", state, "en")[0]["pair"]["to"] == "Example"

    def test_the_check_runs_on_the_edit(self, repo):
        form, inspector = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Synonyms"]["answer_field"] = "Back"

        form.checks("Vocab", state, "en")

        _name, setup = inspector.checked[-1]
        assert setup.spec("Synonyms").answer_field == "Back"

    def test_an_old_entry_saved_writes_its_translated_templates(self, repo):
        old = {
            "enabled": True,
            "core_templates": ["Typing"],
            "relation_templates": ["Synonyms"],
            "answer_field": "Front",
        }
        form, _ = _form(repo, {"Vocab": old}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "scramble"

        self._save(form, state)

        templates = _stored(repo)["Vocab"]["templates"]
        assert templates["Typing"] == {"answer_field": "Front", "cue_style": "scramble"}
        assert templates["Synonyms"] == {"unlocks_after": "Typing"}

    def test_adding_a_note_type_writes_only_its_flag(self, repo):
        form, _ = _form(repo, {}, ["Vocab", "Basic"])

        self._save(form, name="Basic")

        assert _stored(repo) == {"Basic": {"enabled": True}}

    def test_removing_a_note_type_keeps_its_setup(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        form.save({"chosen": [], "noteTypes": {}}, "en")

        assert _stored(repo)["Vocab"] == {**_ENTRY, "enabled": False}

    def test_switching_a_note_type_off_writes_only_its_switch(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        result = self._save(form, off=["Vocab"])

        assert result == {"saved": True, "warning": ""}
        assert _stored(repo)["Vocab"] == {**_ENTRY, "running": False}

    def test_switching_it_on_again_drops_the_switch(self, repo):
        form, _ = _form(repo, {"Vocab": {**_ENTRY, "running": False}}, ["Vocab"])

        self._save(form, off=[])

        assert _stored(repo)["Vocab"] == _ENTRY

    def test_a_page_sending_no_switches_keeps_them(self, repo):
        form, _ = _form(repo, {"Vocab": {**_ENTRY, "running": False}}, ["Vocab"])

        self._save(form)

        assert _stored(repo)["Vocab"]["running"] is False

    def test_a_switch_and_an_edit_are_written_together(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "scramble"

        self._save(form, state, off=["Vocab"])

        entry = _stored(repo)["Vocab"]
        assert entry["running"] is False
        assert entry["templates"]["Typing"]["cue_style"] == "scramble"

    def test_an_answer_field_finding_stays_under_it(self, repo):
        form, inspector = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        inspector.warnings["Vocab"] = [
            SetupWarning.of(
                "answer_empty_some", template="Typing", field="Front", count=1, total=4
            ),
        ]
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "first_half"

        result = self._save(form, state)

        # Saved, and the line under the answer field says it: no callout over the page.
        assert result == {"saved": True, "warning": ""}
        (line,) = form.checks("Vocab", state, "en")
        assert (line["row"], line["pair"], line["template"]) == (
            "answer_field",
            None,
            "Typing",
        )
        assert line["text"] == (
            "“Front” is empty in 1 of 4 notes checked; Memory Stages asks nothing on "
            "those cards."
        )

    def test_global_settings_untouched_stay_exact(self, repo):
        form, _ = _form(repo, {}, [], hold_below=0.855)

        form.save(
            {"chosen": [], "global": {"hold_below": 85.5, "choice_spoken_penalty": 30}},
            "en",
        )

        section = repo.raw_section("memory_stage")
        assert section["hold_below"] == 0.855
        assert section["choice_spoken_penalty"] == 0.3


class TestCopying:
    def test_the_setup_is_copied_whole_and_managed(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab", "Words"])

        result = form.copy("Vocab", "Words", "en")

        assert result == {"copied": "Words", "warning": ""}
        assert _stored(repo)["Words"] == _ENTRY
        assert _stored(repo)["Vocab"] == _ENTRY

    def test_the_switch_is_not_copied_and_the_target_keeps_its_own(self, repo):
        source = {**_ENTRY, "running": False}
        target = {"enabled": True, "running": False, "choice_below": 0.5}
        form, _ = _form(
            repo, {"Vocab": source, "Words": target}, ["Vocab", "Words", "Verbs"]
        )

        form.copy("Vocab", "Verbs", "en")
        assert _stored(repo)["Verbs"] == _ENTRY
        # The page reads the settings again after a copy.
        form, _ = _form(repo, _stored(repo), ["Vocab", "Words", "Verbs"])
        form.copy("Vocab", "Words", "en", replace=True)

        assert _stored(repo)["Words"] == {**_ENTRY, "running": False}

    def test_a_stored_setup_switched_off_is_asked_about_too(self, repo):
        off = {"enabled": False, "choice_below": 0.5}
        form, _ = _form(repo, {"Vocab": _ENTRY, "Words": off}, ["Vocab", "Words"])

        assert form.copy("Vocab", "Words", "en") == {"exists": "Words"}
        assert _stored(repo)["Words"] == off

    def test_a_stored_empty_setup_is_asked_about_too(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY, "Words": {}}, ["Vocab", "Words"])

        assert form.copy("Vocab", "Words", "en") == {"exists": "Words"}
        assert _stored(repo)["Words"] == {}

    def test_a_managed_target_is_asked_about_first(self, repo):
        other = {"enabled": True, "choice_below": 0.5}
        form, _ = _form(repo, {"Vocab": _ENTRY, "Words": other}, ["Vocab", "Words"])

        assert form.copy("Vocab", "Words", "en") == {"exists": "Words"}
        assert _stored(repo)["Words"] == other

        form.copy("Vocab", "Words", "en", replace=True)
        assert _stored(repo)["Words"] == _ENTRY

    def test_a_target_the_check_blocks_is_not_written(self, repo):
        form, inspector = _form(
            repo,
            {"Vocab": _ENTRY},
            ["Vocab", "Words"],
            found={"Words": ["unlock_cycle"]},
        )

        result = form.copy("Vocab", "Words", "en")

        assert result["error"].startswith("Not copied — Words")
        assert "Words" not in _stored(repo)
        assert inspector.checked[-1][0] == "Words"

    def test_a_warning_is_copied_and_said(self, repo):
        form, _ = _form(
            repo,
            {"Vocab": _ENTRY},
            ["Vocab", "Words"],
            found={"Words": ["overlay_cloze"]},
        )

        assert form.copy("Vocab", "Words", "en")["warning"].startswith("Copied, but")

    @pytest.mark.parametrize(
        "source, target",
        [("Gone", "Words"), ("Vocab", "Vocab"), ("Vocab", "Elsewhere")],
    )
    def test_no_setup_itself_or_a_missing_target_is_refused(self, repo, source, target):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab", "Words"])

        assert "error" in form.copy(source, target, "en")
        assert set(_stored(repo)) == {"Vocab"}


class TestTheJourneysSetup:
    def test_it_is_the_note_types_setup_on_the_edit(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["front_swaps"] = [
            {"from": "Back", "to": "Example"}
        ]
        state["thresholds"]["type_stability_days"] = 10

        setup = form.preview_setup("Vocab", state)

        typing = setup.spec("Typing")
        assert typing.answer_field == "Front"
        assert typing.front_swaps == (SwapPair("Back", "Example"),)
        assert setup.policy.type_stability_days == 10

    def test_without_an_edit_it_is_as_stored(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        setup = form.preview_setup("Vocab", None)

        assert setup.spec("Synonyms").unlocks_after == "Typing"

    def test_nothing_for_a_note_type_the_page_does_not_list(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        assert form.preview_setup("Nope", None) is None

    def test_the_hint_styles_names_are_in_the_pages_language(self, repo):
        form, _ = _form(repo, {}, [])

        assert form.style_names("en")["fill_blanks"] == "Fill blanks"
        assert form.style_names("vi")["scramble"] == "Xáo chữ"


class TestFindingsAboutOnePair:
    def test_a_finding_about_a_pair_names_it_and_the_rest_name_none(self, repo):
        stored = {
            "Vocab": {
                "enabled": True,
                "templates": {
                    "Typing": {
                        "answer_field": "Front",
                        "back_swaps": [{"from": "Back", "to": "Example"}],
                    }
                },
            }
        }
        form, inspector = _form(repo, stored, ["Vocab"])
        inspector.warnings["Vocab"] = [
            SetupWarning.of("field_empty_all", template="Typing", field="Example"),
            SetupWarning.of("field_empty_all", template="Typing", field="Front"),
            SetupWarning.of("overlay_cloze"),
        ]

        lines = form.checks("Vocab", None, "en")

        assert [line["pair"] for line in lines] == [
            {
                "template": "Typing",
                "side": "back_swaps",
                "from": "Back",
                "to": "Example",
            },
            None,  # the answer field is no pair's
            None,
        ]
        # Each finding names its card template, so a blocking one marks that tab.
        assert [line["template"] for line in lines] == ["Typing", "Typing", ""]
        # None of these sits under a setting.
        assert [line["row"] for line in lines] == ["", "", ""]
        assert lines == form.note_type("Vocab", "en")["checks"]


class TestHelp:
    def test_a_numbers_page_has_its_facts_line(self, repo):
        form, _ = _form(repo, {}, [])

        page = form.help("setting", "choice_below", "en", 60)

        assert "Now: 60 %" in page["html"] and "Default: 70 %" in page["html"]
        assert form.help("setting", "nope", "en") == {}


class TestTheFormTicksAndLevelTwo:
    """A card template's ticks and Level 2: sent in the learner's units, merged on save."""

    def _save(self, form, state):
        return form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

    def test_a_template_with_neither_shows_every_form_ticked_and_no_answers(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        values = _state(form, "Vocab")["templates"]["Typing"]

        assert values["forms"] == {"choice": True, "cue": True, "type": True}
        assert values["level_two"]["targets"] == []
        assert values["level_two"]["entry_stability_days"] == 30.0
        assert values["level_two"]["entry_retrievability"] == 90.0  # in %

    def test_an_unticked_form_is_written_and_nothing_else(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["forms"] = {
            "choice": False,
            "cue": True,
            "type": True,
        }

        self._save(form, state)

        typing = _stored(repo)["Vocab"]["templates"]["Typing"]
        # Level 2 keeps the ticks it had (Level 1's until now): stored on their own.
        assert typing == {
            "answer_field": "Front",
            "from_the_future": "x",
            "forms": {"choice": False, "cue": True, "type": True},
            "level_two": {"forms": {"choice": True, "cue": True, "type": True}},
        }

    def test_an_added_answer_writes_level_two_in_stored_units(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        level_two = dict(state["templates"]["Typing"]["level_two"])
        level_two["targets"] = [
            {"id": "a", "label": "Synonym", "field": "Back", "items": {"mode": "auto"}}
        ]
        level_two["entry_retrievability"] = 85
        state["templates"]["Typing"]["level_two"] = level_two

        self._save(form, state)

        stored = _stored(repo)["Vocab"]["templates"]["Typing"]["level_two"]
        assert stored["entry_retrievability"] == pytest.approx(0.85)
        assert stored["entry_stability_days"] == 30.0
        assert stored["targets"][0]["field"] == "Back"
        assert stored["targets"][0]["label"] == "Synonym"

    def test_a_stored_level_two_keeps_its_unknown_keys_and_untouched_entry(self, repo):
        typing = {
            "answer_field": "Front",
            "level_two": {
                "entry_retrievability": 0.905,
                "from_the_future": 1,
                "targets": [{"id": "a", "label": "Synonym", "field": "Back"}],
            },
        }
        entry = {**_ENTRY, "templates": {**_ENTRY["templates"], "Typing": typing}}
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])
        state = _state(form, "Vocab")
        level_two = dict(state["templates"]["Typing"]["level_two"])
        level_two["move_up_after"] = 2
        state["templates"]["Typing"]["level_two"] = level_two

        self._save(form, state)

        stored = _stored(repo)["Vocab"]["templates"]["Typing"]["level_two"]
        assert stored["move_up_after"] == 2
        assert stored["from_the_future"] == 1
        assert stored["entry_retrievability"] == 0.905  # exactly as stored

    def test_an_untouched_level_two_writes_nothing(self, repo):
        typing = {
            "answer_field": "Front",
            "level_two": {
                "targets": [{"id": "a", "label": "Synonym", "field": "Back"}]
            },
        }
        entry = {**_ENTRY, "templates": {**_ENTRY["templates"], "Typing": typing}}
        form, _ = _form(repo, {"Vocab": entry}, ["Vocab"])

        self._save(form, _state(form, "Vocab"))

        assert _stored(repo)["Vocab"] == entry

    def test_the_preview_setup_follows_the_edited_level_two(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        level_two = dict(state["templates"]["Typing"]["level_two"])
        level_two["targets"] = [{"id": "a", "label": "Synonym", "field": "Back"}]
        state["templates"]["Typing"]["level_two"] = level_two

        setup = form.preview_setup("Vocab", state)

        assert [t.field for t in setup.spec("Typing").level_two.targets] == ["Back"]


class TestSwapWhen:
    """When a template swaps: linked to the Type line until set, stored only when changed."""

    def _save(self, form, state):
        return form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}}, "en")

    def test_a_template_starts_linked_to_the_type_line(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])

        values = _state(form, "Vocab")["templates"]["Typing"]

        assert values["swap_by_type"] is True
        assert (values["swap_stability_days"], values["swap_retrievability"]) == (
            7.0,
            85.0,
        )

    def test_its_own_numbers_are_stored_in_stored_units(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"].update(
            swap_by_type=False, swap_stability_days=2, swap_retrievability=80
        )

        self._save(form, state)

        typing = _stored(repo)["Vocab"]["templates"]["Typing"]
        assert typing["swap_by_type"] is False
        assert typing["swap_stability_days"] == 2
        assert typing["swap_retrievability"] == pytest.approx(0.8)

    def test_an_untouched_template_writes_no_swap_key(self, repo):
        form, _ = _form(repo, {"Vocab": _ENTRY}, ["Vocab"])
        state = _state(form, "Vocab")
        state["templates"]["Typing"]["cue_style"] = "scramble"

        self._save(form, state)

        typing = _stored(repo)["Vocab"]["templates"]["Typing"]
        assert not {"swap_by_type", "swap_stability_days"} & set(typing)
