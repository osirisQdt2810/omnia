"""Note Maintenance's settings page: what it draws and what Save writes (NoteMaintenanceForm).

Over a real config repository (what Save writes is read back raw from storage) and a stand-in
for the collection. The page reports what the learner did — which note types are listed, and
for each one it opened its tasks in the order shown, their ticks and their options — and the
form decides what that changes. ``update_section`` replaces the whole ``note_types`` map, so the
save must carry everything it cannot show: note types this collection lacks, tasks and options a
newer Omnia added, entries that are not tables.
"""

from __future__ import annotations

import copy
import types
from typing import Any, Optional

from omnia.gui.editing.note_maintenance.form import ORDER_STEP, NoteMaintenanceForm
from omnia.plugins.editing.note_maintenance.planning.runner import in_run_order
from omnia.plugins.editing.note_maintenance.tasks.registry import build_tasks

_PLUGIN_ID = "note_maintenance"


class _Reader:
    """The collection, as a test says it is: note types and their fields."""

    def __init__(self, note_types: Optional[dict[str, list[str]]] = None) -> None:
        self._note_types = note_types or {
            "Vocab": ["Word", "Synonyms", "SynonymsNoIPA"]
        }

    def note_types(self) -> list[str]:
        return list(self._note_types)

    def fields(self, name: str) -> list[str]:
        return list(self._note_types.get(name, []))


def _form(
    repo: Any, note_types: Optional[dict[str, list[str]]] = None
) -> NoteMaintenanceForm:
    return NoteMaintenanceForm(repo, _Reader(note_types))


def _state(form: NoteMaintenanceForm, name: str) -> dict[str, Any]:
    """What the page reads back from ``name``'s editor when nothing was changed in it."""

    def value(option: dict[str, Any]) -> Any:
        if option["control"] == "field_map":
            return {
                row["source"]: row["target"] for row in option["rows"] if row["source"]
            }
        return option["value"]

    return {
        "tasks": [
            {
                "id": task["id"],
                "enabled": task["enabled"],
                "options": {o["key"]: value(o) for o in task["options"]},
            }
            for task in form.note_type(name)["tasks"]
        ]
    }


def _saved(repo: Any) -> dict[str, Any]:
    """The stored ``note_types`` map, read RAW — what actually reached storage."""
    return repo.raw_section(_PLUGIN_ID).get("note_types", {})


def _save(form, chosen, opened=()) -> dict[str, Any]:
    return form.save(
        {"chosen": list(chosen), "noteTypes": {n: _state(form, n) for n in opened}}
    )


class TestTheNoteTypes:
    """Which note types the page offers, and which of them are listed as chosen."""

    def test_the_collections_note_types_are_offered(self, config_repo):
        form = _form(config_repo, {"Vocab": ["Word"], "Basic": ["Front", "Back"]})

        assert form.payload()["noteTypes"] == {
            "collection": ["Vocab", "Basic"],
            "chosen": [],
            "missing": [],
        }

    def test_a_configured_note_type_the_collection_lacks_is_still_listed(
        self, config_repo
    ):
        # Renamed, deleted, or another device's. Listing it is what lets the save keep it.
        config_repo.update_section(
            _PLUGIN_ID, {"note_types": {"Gone": {"enable": True}}}
        )

        types_ = _form(config_repo, {"Vocab": ["Word"]}).payload()["noteTypes"]

        assert types_["missing"] == ["Gone"] and types_["chosen"] == ["Gone"]

    def test_the_chosen_list_follows_the_stored_enable(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {"note_types": {"Vocab": {"enable": True}, "Basic": {"enable": False}}},
        )

        form = _form(config_repo, {"Vocab": ["Word"], "Basic": ["Front"]})

        assert form.payload()["noteTypes"]["chosen"] == ["Vocab"]

    def test_a_missing_note_type_removed_from_the_list_is_kept_disabled(
        self, config_repo
    ):
        # Removing it is the old untick: its settings stay, switched off — never deleted.
        config_repo.update_section(
            _PLUGIN_ID,
            {"note_types": {"Gone": {"enable": True, "tasks": {"strip_ipa": {}}}}},
        )

        _save(_form(config_repo, {"Vocab": ["Word"]}), chosen=[])

        assert _saved(config_repo)["Gone"] == {
            "enable": False,
            "tasks": {"strip_ipa": {}},
        }


class TestTheTasks:
    def test_tasks_are_listed_in_run_order_not_registration_order(self, config_repo):
        # Shown in the order they run; a save stamps positions from the order shown, so showing
        # another order would silently reorder a learner's tasks on the next save.
        stored = {
            "strip_ipa": {"enable": True, "order": 10},
            "reformat_synonyms": {"enable": True, "order": 20},
            "extract_audio_file_name": {"enable": True, "order": 30},
            "fill_first_example": {"enable": True, "order": 40},
            "replace_text_all_fields": {"enable": True, "order": 50},
        }
        config_repo.update_section(
            _PLUGIN_ID, {"note_types": {"Vocab": {"enable": True, "tasks": stored}}}
        )

        tasks = _form(config_repo).note_type("Vocab")["tasks"]

        assert [task["id"] for task in tasks] == list(stored)

    def test_a_field_option_offers_the_note_types_fields_and_keeps_a_lost_one(
        self, config_repo
    ):
        form = _form(config_repo, {"Vocab": ["Word", "Notes"]})

        tasks = {t["id"]: t for t in form.note_type("Vocab")["tasks"]}
        field = next(
            o for o in tasks["reformat_synonyms"]["options"] if o["key"] == "field"
        )

        assert field["control"] == "field_picker"
        assert [o["value"] for o in field["options"]][:2] == ["Word", "Notes"]
        assert field["options"][-1]["value"] == "Synonyms"
        assert field["options"][-1]["stale"] is True

    def test_a_field_map_is_two_columns_of_the_note_types_fields(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {
                        "enable": True,
                        "tasks": {"strip_ipa": {"fields": {"Gone": "Word"}}},
                    }
                }
            },
        )

        tasks = {t["id"]: t for t in _form(config_repo).note_type("Vocab")["tasks"]}
        fields = tasks["strip_ipa"]["options"][0]

        assert fields["control"] == "field_map"
        assert fields["rows"] == [{"source": "Gone", "target": "Word"}]
        assert [o["value"] for o in fields["sources"]][1:] == [
            "Word",
            "Synonyms",
            "SynonymsNoIPA",
        ]
        assert fields["targets"][0]["label"] == "(rewrite the source field)"
        assert fields["stale"]["Gone"]["stale"] is True

    def test_a_note_type_with_none_of_its_own_is_seeded_from_the_old_global_map(
        self, config_repo
    ):
        config_repo.update_section(
            _PLUGIN_ID, {"tasks": {"replace_text_all_fields": {"find": "PROMO"}}}
        )

        tasks = {t["id"]: t for t in _form(config_repo).note_type("Vocab")["tasks"]}
        find = next(
            o for o in tasks["replace_text_all_fields"]["options"] if o["key"] == "find"
        )

        assert find["value"] == "PROMO"


class TestAnUntouchedNoteType:
    """Merely looking at a note type is not configuring it."""

    def test_an_unconfigured_note_type_looked_at_gets_no_entry(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID, {"tasks": {"replace_text_all_fields": {"find": "PROMO"}}}
        )
        form = _form(config_repo, {"Basic": ["Front"], "Vocab": ["Word"]})

        _save(form, chosen=[], opened=["Basic", "Vocab"])

        assert _saved(config_repo) == {}

    def test_listing_it_carries_the_old_global_map_over(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID, {"tasks": {"replace_text_all_fields": {"find": "PROMO"}}}
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        saved = _saved(config_repo)["Vocab"]
        assert saved["enable"] is True
        assert saved["tasks"]["replace_text_all_fields"]["find"] == "PROMO"

    def test_an_untouched_save_round_trips_the_stored_positions(self, config_repo):
        stored = {
            "strip_ipa": {"enable": True, "order": 10},
            "reformat_synonyms": {"enable": True, "order": 20},
            "extract_audio_file_name": {"enable": True, "order": 30},
            "fill_first_example": {"enable": True, "order": 40},
            "replace_text_all_fields": {"enable": True, "order": 50},
        }
        config_repo.update_section(
            _PLUGIN_ID, {"note_types": {"Vocab": {"enable": True, "tasks": stored}}}
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        saved = _saved(config_repo)["Vocab"]["tasks"]
        assert {n: s["order"] for n, s in saved.items()} == {
            n: v["order"] for n, v in stored.items()
        }


class TestAnEditedNoteType:
    def test_the_saved_order_is_the_order_shown(self, config_repo):
        form = _form(config_repo)
        state = _state(form, "Vocab")
        state["tasks"].reverse()

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}})

        saved = _saved(config_repo)["Vocab"]["tasks"]
        shown = [task["id"] for task in state["tasks"]]
        assert {n: s["order"] for n, s in saved.items()} == {
            task_id: (row + 1) * ORDER_STEP for row, task_id in enumerate(shown)
        }

    def test_a_task_left_out_by_the_page_keeps_its_place_after_the_others(
        self, config_repo
    ):
        form = _form(config_repo)
        state = _state(form, "Vocab")
        first = state["tasks"].pop(0)

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}})

        saved = _saved(config_repo)["Vocab"]["tasks"]
        assert (
            saved[first["id"]]["order"] == len(state["tasks"]) * ORDER_STEP + ORDER_STEP
        )

    def test_configuring_a_note_type_saves_it_even_unlisted(self, config_repo):
        form = _form(config_repo)
        state = _state(form, "Vocab")
        strip = next(t for t in state["tasks"] if t["id"] == "strip_ipa")
        strip.update(enabled=True, options={"fields": {"IPA": ""}})

        form.save({"chosen": [], "noteTypes": {"Vocab": state}})

        saved = _saved(config_repo)["Vocab"]
        assert saved["enable"] is False
        assert saved["tasks"]["strip_ipa"]["fields"] == {"IPA": ""}
        assert saved["tasks"]["strip_ipa"]["enable"] is True

    def test_options_are_read_as_their_kind_and_bounded(self, config_repo):
        form = _form(config_repo)
        state = _state(form, "Vocab")
        example = next(t for t in state["tasks"] if t["id"] == "fill_first_example")
        example["options"]["threshold"] = 7.5  # past its bound
        replace = next(
            t for t in state["tasks"] if t["id"] == "replace_text_all_fields"
        )
        replace["options"]["find"] = 12  # not text: kept as stored

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}})

        saved = _saved(config_repo)["Vocab"]["tasks"]
        field = next(
            f
            for f in in_run_order(build_tasks({}))
            if f.task_id == "fill_first_example"
        ).config_model.__fields__["threshold"]
        assert saved["fill_first_example"]["threshold"] <= field.field_info.le
        assert saved["replace_text_all_fields"]["find"] == ""

    def test_a_field_map_row_with_no_source_is_dropped(self, config_repo):
        form = _form(config_repo)
        state = _state(form, "Vocab")
        strip = next(t for t in state["tasks"] if t["id"] == "strip_ipa")
        strip["options"]["fields"] = {"": "Word", "Synonyms": ""}

        form.save({"chosen": ["Vocab"], "noteTypes": {"Vocab": state}})

        assert _saved(config_repo)["Vocab"]["tasks"]["strip_ipa"]["fields"] == {
            "Synonyms": ""
        }

    def test_unlisting_a_note_type_keeps_its_settings(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {"enable": True, "tasks": {"strip_ipa": {"order": 7}}}
                }
            },
        )

        _save(_form(config_repo), chosen=[])

        assert _saved(config_repo)["Vocab"] == {
            "enable": False,
            "tasks": {"strip_ipa": {"order": 7}},
        }


class TestSaveKeepsWhatItCannotShow:
    """``update_section`` replaces the whole map, so the save must carry it all."""

    def test_a_note_type_this_collection_does_not_have_survives(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {"note_types": {"Gone": {"enable": True, "tasks": {"strip_ipa": {}}}}},
        )
        form = _form(config_repo)

        _save(form, chosen=["Gone", "Vocab"], opened=["Vocab"])

        assert _saved(config_repo)["Gone"] == {
            "enable": True,
            "tasks": {"strip_ipa": {}},
        }

    def test_a_task_this_build_never_heard_of_survives(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {
                        "enable": True,
                        "tasks": {"a_future_task": {"enable": True, "mode": "beta"}},
                    }
                }
            },
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        assert _saved(config_repo)["Vocab"]["tasks"]["a_future_task"] == {
            "enable": True,
            "mode": "beta",
        }

    def test_an_option_from_a_newer_omnia_survives_and_the_switch_stays(
        self, config_repo
    ):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {
                        "enable": True,
                        "tasks": {
                            "strip_ipa": {"enable": False, "a_future_option": ["kept"]}
                        },
                    }
                }
            },
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        saved = _saved(config_repo)["Vocab"]["tasks"]["strip_ipa"]
        assert saved["a_future_option"] == ["kept"] and saved["enable"] is False

    def test_a_readable_option_is_not_reverted_by_an_unreadable_sibling(
        self, config_repo
    ):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {
                        "enable": True,
                        "tasks": {
                            "replace_text_all_fields": {
                                "enable": True,
                                "order": "whenever",
                                "find": "PROMO",
                                "a_future_option": ["kept"],
                            }
                        },
                    }
                }
            },
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        saved = _saved(config_repo)["Vocab"]["tasks"]["replace_text_all_fields"]
        assert saved["find"] == "PROMO" and saved["enable"] is True
        assert saved["a_future_option"] == ["kept"]

    def test_entries_that_are_not_tables_survive(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Vocab": {"enable": True, "tasks": {"weird": "a string"}},
                    "Weird": "a string",
                }
            },
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        assert _saved(config_repo)["Vocab"]["tasks"]["weird"] == "a string"
        assert _saved(config_repo)["Weird"] == "a string"

    def test_the_pre_note_type_task_map_is_left_exactly_as_stored(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID, {"tasks": {"strip_ipa": {"enable": True, "order": 20}}}
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        assert config_repo.raw_section(_PLUGIN_ID)["tasks"] == {
            "strip_ipa": {"enable": True, "order": 20}
        }

    def test_a_note_type_configured_under_another_case_is_not_forked(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID, {"note_types": {"vocab": {"enable": True, "tasks": {}}}}
        )
        form = _form(config_repo)

        _save(form, chosen=["Vocab"], opened=["Vocab"])

        assert list(_saved(config_repo)) == ["vocab"]


class TestSaveFailure:
    def test_a_backend_error_is_said_and_nothing_claims_success(self, config_repo):
        class _BackendError(Exception):
            """What the collection backend raises — NOT an OSError."""

        def _explode(*_args: Any, **_kwargs: Any) -> None:
            raise _BackendError("db is locked")

        repo = types.SimpleNamespace(
            raw_section=config_repo.raw_section, update_section=_explode
        )

        answer = NoteMaintenanceForm(repo, _Reader()).save({"chosen": ["Vocab"]})

        assert "db is locked" in answer["error"]


class TestTheWindowsUndo:
    def test_what_is_written_is_handed_over_just_before_it_is(self, config_repo):
        handed: list = []

        def before_write(values: Any) -> None:
            handed.append(
                (copy.deepcopy(dict(values)), copy.deepcopy(_saved(config_repo)))
            )

        _form(config_repo).save({"chosen": ["Vocab"]}, before_write=before_write)

        values, stored_then = handed[0]
        assert list(values) == ["note_types"] and "Vocab" in values["note_types"]
        assert stored_then == {}  # not written yet
        assert _saved(config_repo) == values["note_types"]


def test_the_state_helper_reads_what_the_page_would(config_repo):
    form = _form(config_repo)
    state = _state(form, "Vocab")
    fields = _Reader().fields("Vocab")

    assert NoteMaintenanceForm.task_map({}, copy.deepcopy(state), fresh=fields) == (
        NoteMaintenanceForm.task_map({}, None, fresh=fields)
    )


class TestANewNoteTypesTicks:
    """It started with four tasks ticked on example fields ("First Example") it lacked."""

    def test_only_tasks_whose_fields_it_has_start_ticked(self, config_repo):
        ticked = {
            task["id"]: task["enabled"]
            for task in _form(config_repo).note_type("Vocab")["tasks"]
        }

        # Vocab has Synonyms and SynonymsNoIPA, so the two synonym tasks can run.
        assert ticked == {
            "reformat_synonyms": True,
            "strip_ipa": True,
            "extract_audio_file_name": False,
            "fill_first_example": False,
            "replace_text_all_fields": False,
        }

    def test_a_note_type_with_none_of_them_starts_with_nothing_ticked(
        self, config_repo
    ):
        form = _form(config_repo, {"Basic": ["Front", "Back"]})

        assert not any(t["enabled"] for t in form.note_type("Basic")["tasks"])

    def test_merely_looking_at_it_still_writes_nothing(self, config_repo):
        form = _form(config_repo, {"Basic": ["Front", "Back"]})

        _save(form, chosen=[], opened=["Basic"])

        assert _saved(config_repo) == {}

    def test_its_own_saved_ticks_are_kept_as_they_are(self, config_repo):
        config_repo.update_section(
            _PLUGIN_ID,
            {
                "note_types": {
                    "Basic": {
                        "enable": True,
                        "tasks": {"fill_first_example": {"enable": True}},
                    }
                }
            },
        )
        form = _form(config_repo, {"Basic": ["Front", "Back"]})

        tasks = {t["id"]: t["enabled"] for t in form.note_type("Basic")["tasks"]}
        assert tasks["fill_first_example"] is True
