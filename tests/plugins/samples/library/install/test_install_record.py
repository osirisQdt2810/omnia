"""The install record, the hand-offs to Memory Stages and the preset features, and a whole install.

Every writer goes through the config repository by SECTION NAME — this plugin may not import
Memory Stages or the features it presets (ADR-019) — so the shape they write is the contract, and
it is pinned here.
"""

from __future__ import annotations

import pytest
from pydantic import BaseModel, Field

from omnia.core.language import i18n
from omnia.plugins.samples.library.catalog import (
    FieldRenameSeed,
    MemoryStageEntry,
    SampleCatalog,
    ScopedPreset,
)
from omnia.plugins.samples.library.install.coordinator import SampleLibrary
from omnia.plugins.samples.library.install.installer import InstallMode
from omnia.plugins.samples.library.install.ledger import (
    InstalledRecord,
    InstallLedger,
    NoteTypeEntryLink,
    NoteTypeScopeLink,
    SampleStatus,
)
from omnia.plugins.samples.library.install.note_type import NoteTypeNames
from omnia.plugins.samples.library.install.tools import (
    ToolChange,
    UserToolFolder,
    fingerprint,
)
from tests.plugins.samples.library.library_fakes import (
    FakeCollection,
    FakeRepo,
    write_sample,
)

ROLES = MemoryStageEntry(
    {"B": {"answer_field": "Word", "cue_style": "random"}, "C": {"unlocks_after": "B"}}
)


@pytest.fixture()
def catalog(tmp_path):
    write_sample(tmp_path / "samples")
    return SampleCatalog(tmp_path / "samples")


@pytest.fixture()
def sample(catalog):
    return catalog.get("vocab")


class TestStatus:
    def _status(self, sample, sections, names):
        return InstallLedger(FakeRepo(sections)).status(sample, names)

    def test_not_installed(self, sample):
        assert self._status(sample, {}, []) is SampleStatus.NOT_INSTALLED

    def test_a_name_in_use_by_a_note_type_the_library_did_not_install(self, sample):
        assert self._status(sample, {}, ["Vocab"]) is SampleStatus.NAME_TAKEN

    def test_installed_at_this_version(self, sample):
        record = InstalledRecord("1.0.0", "Vocab").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}

        assert self._status(sample, sections, ["Vocab"]) is SampleStatus.INSTALLED

    def test_installed_at_an_older_version_offers_the_update(self, sample):
        record = InstalledRecord("0.9", "Vocab (Omnia sample)").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}

        assert (
            self._status(sample, sections, ["Vocab (Omnia sample)"])
            is SampleStatus.OUTDATED
        )

    def test_tools_missing_on_this_computer_while_the_collection_has_it(self, sample):
        # The record and the note type arrive by sync; the tool files never do.
        record = InstalledRecord("1.0.0", "Vocab").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}
        ledger = InstallLedger(FakeRepo(sections))

        assert (
            ledger.status(sample, ["Vocab"], missing_tools=["say-it"])
            is SampleStatus.TOOLS_MISSING
        )

    def test_an_update_outranks_missing_tools_because_it_writes_them(self, sample):
        record = InstalledRecord("0.9", "Vocab").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}

        assert (
            InstallLedger(FakeRepo(sections)).status(sample, ["Vocab"], ["say-it"])
            is SampleStatus.OUTDATED
        )

    def test_a_record_whose_note_type_was_deleted_is_not_installed(self, sample):
        record = InstalledRecord("1.0.0", "Vocab").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}

        assert self._status(sample, sections, []) is SampleStatus.NOT_INSTALLED

    def test_an_unreadable_record_is_ignored(self, sample):
        sections = {"sample_library": {"installed": {"vocab": "garbage"}}}

        assert self._status(sample, sections, []) is SampleStatus.NOT_INSTALLED


class TestRecognisingTheSampleInTheCollection:
    """The note type the sample was exported from is the sample: not "someone else's"."""

    FIELDS = ("Word", "Meaning", "Example", "Word (audio)")
    TEMPLATES = ("Recognise", "Recall")

    def _status(self, sample, same_name, sections=None):
        ledger = InstallLedger(FakeRepo(sections or {}))
        return ledger.status(sample, ["Vocab"], same_name=same_name)

    def test_every_field_and_card_type_is_a_match(self, sample):
        names = NoteTypeNames(self.FIELDS, self.TEMPLATES)

        assert self._status(sample, names) is SampleStatus.IN_COLLECTION

    def test_extra_fields_and_card_types_of_the_users_still_match(self, sample):
        names = NoteTypeNames(("Mine", *self.FIELDS), (*self.TEMPLATES, "My own card"))

        assert self._status(sample, names) is SampleStatus.IN_COLLECTION

    @pytest.mark.parametrize(
        "fields,templates",
        [
            (("Word", "Meaning", "Example"), TEMPLATES),  # a field missing
            (FIELDS, ("Recognise",)),  # a card type missing
            (FIELDS, ("Recognise", "recall")),  # a case-only difference is not exact
            (FIELDS, ("Word -> Mean", "Mean->Word")),  # other card type names
        ],
    )
    def test_anything_less_is_another_note_type_with_the_name(
        self, sample, fields, templates
    ):
        names = NoteTypeNames(fields, templates)

        assert self._status(sample, names) is SampleStatus.NAME_TAKEN

    def test_without_a_look_inside_it_stays_another_note_type(self, sample):
        assert self._status(sample, None) is SampleStatus.NAME_TAKEN

    def test_a_record_still_wins(self, sample):
        record = InstalledRecord("1.0.0", "Vocab").to_dict()
        sections = {"sample_library": {"installed": {"vocab": record}}}
        names = NoteTypeNames(self.FIELDS, self.TEMPLATES)

        assert self._status(sample, names, sections) is SampleStatus.INSTALLED

    def test_both_statuses_explain_the_choices(self):
        assert "Mark as installed" in SampleStatus.IN_COLLECTION.explanation
        assert "copy" in SampleStatus.NAME_TAKEN.explanation
        assert "update" in SampleStatus.NAME_TAKEN.explanation
        assert SampleStatus.INSTALLED.explanation == ""


class TestInstallLedger:
    def test_saving_keeps_other_samples_and_other_keys(self):
        repo = FakeRepo(
            {"sample_library": {"installed": {"other": {"x": 1}}, "future": True}}
        )

        InstallLedger(repo).save("vocab", InstalledRecord("1.0.0", "Vocab", {"t": "h"}))

        section = repo.sections["sample_library"]
        assert section["installed"]["other"] == {"x": 1}
        assert section["future"] is True
        assert InstallLedger(repo).record("vocab") == InstalledRecord(
            "1.0.0", "Vocab", {"t": "h"}
        )


class TestGuideLanguage:
    """The library's guides are read in Omnia's one language (``core/language/i18n``)."""

    def test_the_guides_follow_omnias_language(self, catalog, tmp_path):
        library = SampleLibrary.build(
            FakeRepo(), catalog, UserToolFolder(tmp_path / "t")
        )

        assert library.guide_language == "en"
        i18n.set_language("vi")
        assert library.guide_language == "vi"


class TestTheMemoryStageLink:
    def test_a_new_entry_is_enabled_with_the_samples_roles(self):
        repo = FakeRepo()

        assert NoteTypeEntryLink(repo, "memory_stage").write("Vocab", ROLES)

        assert repo.sections["memory_stage"]["note_types"]["Vocab"] == {
            "enabled": True,
            "templates": {
                "B": {"answer_field": "Word", "cue_style": "random"},
                "C": {"unlocks_after": "B"},
            },
        }

    def test_the_users_choices_and_other_note_types_are_kept(self):
        stored = {
            "note_types": {
                "Vocab": {
                    "enabled": False,
                    "x": 1,
                    "templates": {"B": {"answer_field": "", "mine": 2}, "D": {"a": 1}},
                },
                "Other": {"enabled": True},
            },
            "hold_below": 0.7,
        }
        repo = FakeRepo({"memory_stage": stored})

        NoteTypeEntryLink(repo, "memory_stage").write("Vocab", ROLES)

        section = repo.sections["memory_stage"]
        assert section["note_types"]["Vocab"] == {
            "enabled": False,
            "x": 1,
            "templates": {
                # "(none)" is the learner's choice; only what the table lacks is filled in.
                "B": {"answer_field": "", "mine": 2, "cue_style": "random"},
                "C": {"unlocks_after": "B"},
                "D": {"a": 1},
            },
        }
        assert section["note_types"]["Other"] == {"enabled": True}
        assert section["hold_below"] == 0.7

    def test_nothing_is_written_when_nothing_would_change(self):
        repo = FakeRepo()
        link = NoteTypeEntryLink(repo, "memory_stage")
        link.write("Vocab", ROLES)

        assert not link.write("Vocab", ROLES)
        assert len(repo.writes) == 1

    def test_no_roles_write_nothing(self):
        repo = FakeRepo()

        assert not NoteTypeEntryLink(repo, "memory_stage").write(
            "Vocab", MemoryStageEntry()
        )
        assert repo.writes == []

    def test_a_note_types_value_that_is_not_a_map_is_left_alone(self):
        repo = FakeRepo({"memory_stage": {"note_types": ["newer", "shape"]}})

        assert not NoteTypeEntryLink(repo, "memory_stage").write("Vocab", ROLES)
        assert repo.sections["memory_stage"]["note_types"] == ["newer", "shape"]


class TestMemoryStageEntryKeys:
    """The template keys a sample may set, restated from Memory Stages (ADR-019, ADR-027)."""

    def test_a_template_table_that_is_not_a_table_is_left_alone(self):
        stored = {"enabled": True, "templates": {"B": ["newer", "shape"]}}
        repo = FakeRepo({"memory_stage": {"note_types": {"Vocab": stored}}})

        NoteTypeEntryLink(repo, "memory_stage").write("Vocab", ROLES)

        entry = repo.sections["memory_stage"]["note_types"]["Vocab"]
        assert entry["templates"]["B"] == ["newer", "shape"]
        assert entry["templates"]["C"] == {"unlocks_after": "B"}

    @pytest.mark.parametrize(
        "held",
        [
            {"back_audio_swaps": [{"from": "A", "to": "B"}], "swap_from": "D"},
            {"back_audio": ["A", "", "B"], "swap_to": "F"},
        ],
    )
    def test_a_setting_held_under_its_older_name_is_never_filled_again(self, held):
        # The learner kept a back swap and a front swap under older keys (either front key
        # alone stands for the pair): a sample's lists would win over them on read, so
        # neither is added.
        sample = MemoryStageEntry.from_dict(
            {
                "templates": {
                    "T": {
                        "back_swaps": [
                            {"from": "A", "to": "B"},
                            {"from": "A", "to": "C"},
                        ],
                        "front_swaps": [{"from": "D", "to": "E"}],
                    }
                }
            }
        )
        stored = {"templates": {"T": dict(held)}}

        table = sample.merged_into(stored)["templates"]["T"]

        assert "back_swaps" not in table and "front_swaps" not in table
        assert table == held

    def test_the_restated_keys_are_memory_stages_own(self):
        import dataclasses

        from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
            TemplateSpec,
        )
        from omnia.plugins.samples.library.catalog import TEMPLATE_KEYS

        own = {f.name for f in dataclasses.fields(TemplateSpec)} - {"name"}
        assert set(TEMPLATE_KEYS) == own

    def test_the_entrys_own_thresholds_fill_only_what_the_learner_lacks(self):
        sample = MemoryStageEntry.from_dict(
            {
                "unlock_stability_days": 10,
                "unlock_retrievability": 0.85,
                "daily_unlock_cap": 10,
                "templates": {"C": {"unlocks_after": "B"}},
            }
        )
        stored = {"enabled": False, "unlock_stability_days": 30.0}

        assert sample.merged_into(None) == {
            "enabled": True,
            "unlock_stability_days": 10.0,
            "unlock_retrievability": 0.85,
            "daily_unlock_cap": 10,
            "templates": {"C": {"unlocks_after": "B"}},
        }
        merged = sample.merged_into(stored)
        assert merged["enabled"] is False
        assert merged["unlock_stability_days"] == 30.0
        assert merged["unlock_retrievability"] == 0.85

    def test_thresholds_alone_are_something_to_set_up(self):
        entry = MemoryStageEntry.from_dict({"daily_unlock_cap": 5})

        assert not entry.is_empty
        assert entry.merged_into(None) == {"enabled": True, "daily_unlock_cap": 5}

    def test_the_restated_entry_keys_are_what_memory_stages_reads(self):
        from omnia.plugins.reviewing.memory_stage.stages.forms.policy import _MAX_DAYS
        from omnia.plugins.reviewing.memory_stage.stages.template_spec import (
            _MAX_DAILY_UNLOCK_CAP,
            NoteTypeSetup,
        )
        from omnia.plugins.samples.library.catalog import ENTRY_KEYS

        entry = MemoryStageEntry.from_dict(
            {
                "unlock_stability_days": 3,
                "unlock_retrievability": 0.5,
                "daily_unlock_cap": 4,
            }
        ).merged_into(None)
        setup = NoteTypeSetup.of("V", entry, [], [])

        assert setup.policy.secure_stability_days == 3
        assert setup.policy.secure_retrievability == 0.5
        assert setup.daily_unlock_cap == 4
        assert ENTRY_KEYS == {
            "unlock_stability_days": _MAX_DAYS,
            "unlock_retrievability": 1.0,
            "daily_unlock_cap": _MAX_DAILY_UNLOCK_CAP,
        }

    @pytest.mark.parametrize(
        "data",
        [
            {"unlock_stability_days": -1},
            {"unlock_stability_days": "10"},
            {"unlock_retrievability": 1.5},
            {"unlock_retrievability": True},
            {"daily_unlock_cap": 2.5},
            {"daily_unlock_cap": 20_000},
            {"choice_below": 0.7},
        ],
    )
    def test_the_entrys_own_thresholds_are_type_checked(self, data):
        from omnia.plugins.samples.library.catalog.validation import ManifestError

        with pytest.raises(ManifestError):
            MemoryStageEntry.from_dict(data)

    def test_the_manifest_block_is_type_checked(self):
        from omnia.plugins.samples.library.catalog.validation import (
            ManifestError,
        )

        pairs = [
            {"from": "A", "to": "B"},
            {"from": "A", "to": "C", "both": True, "with": [{"from": "D", "to": "E"}]},
        ]
        good = MemoryStageEntry.from_dict(
            {"templates": {"T": {"swap_share": 0.7, "back_swaps": pairs}}}
        )
        # Written out: every group with its linked pairs (``with``, empty for none).
        assert good.templates["T"]["back_swaps"] == [
            {"from": "A", "to": "B", "with": []},
            {"from": "A", "to": "C", "both": True, "with": [{"from": "D", "to": "E"}]},
        ]
        assert good.field_names() == {"A", "B", "C", "D", "E"}
        for bad in (
            {"core_templates": ["T"]},
            {"templates": {"T": {"unknown": 1}}},
            {"templates": {"T": {"swap_share": 2}}},
            {"templates": {"T": {"back_audio": ["A", "B", "C"]}}},
            {"templates": {"T": {"front_swaps": {"from": "A", "to": "B"}}}},
            {"templates": {"T": {"front_swaps": [{"from": "A"}]}}},
            {"templates": {"T": {"front_swaps": [{"from": "A", "to": "A"}]}}},
            {"templates": ["T"]},
        ):
            with pytest.raises(ManifestError):
                MemoryStageEntry.from_dict(bad)


#: The note type ids the fake collection knows, by name.
_IDS = {"IS": 11, "V": 22}


def _scope_link(repo, model=None) -> NoteTypeScopeLink:
    """Voice Answer's link; ``model``: the settings model presets are checked with (none:
    written as declared)."""
    return NoteTypeScopeLink(repo, "voice_answer", _IDS.get, lambda _section: model)


class TestTheVoiceAnswerLink:
    """A sample presets Voice Answer's note type settings: only what a scope lacks."""

    FIELDS = ScopedPreset(
        cards={"*": {"answer_fields": "Back, Say", "key_phrases_field": "Keys"}}
    )

    def test_a_new_note_type_gets_the_preset_as_its_own_settings(self):
        repo = FakeRepo()

        assert _scope_link(repo).write("IS", self.FIELDS)

        assert repo.sections["voice_answer"]["note_type_overrides"] == {
            "11": {
                "name": "IS",
                "values": {"answer_fields": "Back, Say", "key_phrases_field": "Keys"},
            }
        }

    def test_the_learners_values_and_other_keys_are_kept(self):
        stored = {
            "language": "en",
            "note_type_overrides": {
                # "(none)" is a choice; "later" is a newer build's key.
                "11": {"name": "IS", "values": {"key_phrases_field": "", "later": 1}},
                "5": {"name": "Basic", "values": {"answer_fields": "Back"}},
            },
        }
        repo = FakeRepo({"voice_answer": stored})

        _scope_link(repo).write("IS", self.FIELDS)

        section = repo.sections["voice_answer"]
        assert section["note_type_overrides"]["11"]["values"] == {
            "key_phrases_field": "",
            "later": 1,
            "answer_fields": "Back, Say",
        }
        assert section["note_type_overrides"]["5"] == stored["note_type_overrides"]["5"]
        assert section["language"] == "en"

    def test_a_scope_that_has_everything_writes_nothing(self):
        values = {"answer_fields": "Say", "key_phrases_field": ""}
        stored = {"note_type_overrides": {"11": {"name": "IS", "values": values}}}
        repo = FakeRepo({"voice_answer": stored})

        assert not _scope_link(repo).write("IS", self.FIELDS)
        assert repo.writes == []

    def test_no_preset_or_no_note_type_writes_nothing(self):
        repo = FakeRepo()

        assert not _scope_link(repo).write("IS", ScopedPreset())
        assert not _scope_link(repo).write("Missing", self.FIELDS)
        assert repo.writes == []


class TestTheVoiceAnswerLinkPerCard:
    """A preset that names cards with its note type off answers only those by voice, unless
    the learner decided."""

    CARDS = ScopedPreset(
        cards={"m2w": {"key_phrases_field": "Word", "stem": False}}, off=("",)
    )

    def test_the_note_type_is_switched_off_and_each_named_card_on(self):
        repo = FakeRepo()

        assert _scope_link(repo).write("V", self.CARDS)

        assert repo.sections["voice_answer"]["note_type_overrides"]["22"] == {
            "name": "V",
            "values": {},
            "enabled": False,
            "cards": {
                "m2w": {
                    "values": {"key_phrases_field": "Word", "stem": False},
                    "enabled": True,
                }
            },
        }

    def test_every_card_is_the_note_types_own(self):
        repo = FakeRepo()

        _scope_link(repo).write("V", ScopedPreset(cards={"*": {"stem": False}}))

        assert repo.sections["voice_answer"]["note_type_overrides"]["22"] == {
            "name": "V",
            "values": {"stem": False},
        }

    def test_the_learners_cards_are_kept_and_only_what_they_lack_is_filled(self):
        stored = {
            "note_type_overrides": {
                "22": {
                    "name": "V",
                    "values": {"stem": True},
                    "cards": {
                        "m2w": {"values": {"stem": True}},
                        "w2m": {"values": {"language": "en"}},
                    },
                }
            }
        }
        repo = FakeRepo({"voice_answer": stored})

        _scope_link(repo).write("V", self.CARDS)

        entry = repo.sections["voice_answer"]["note_type_overrides"]["22"]
        # The learner's scopes keep their switches (none stored: on), whatever the preset says.
        assert entry["values"] == {"stem": True} and "enabled" not in entry
        assert entry["cards"] == {
            "m2w": {"values": {"key_phrases_field": "Word", "stem": True}},
            "w2m": {"values": {"language": "en"}},
        }

    def test_only_a_scope_this_write_creates_gets_its_switch(self):
        # The learner's note type is switched on (nothing stored); the card is new.
        stored = {"note_type_overrides": {"22": {"name": "V", "values": {}}}}
        repo = FakeRepo({"voice_answer": stored})

        _scope_link(repo).write("V", self.CARDS)

        entry = repo.sections["voice_answer"]["note_type_overrides"]["22"]
        assert "enabled" not in entry
        # On, as its note type is: a card stores only how it differs.
        assert "enabled" not in entry["cards"]["m2w"]

    def test_a_learners_switch_is_never_touched(self):
        stored = {
            "note_type_overrides": {
                "22": {
                    "name": "V",
                    "values": {},
                    "enabled": False,
                    "cards": {"m2w": {"values": {}, "enabled": False}},
                }
            }
        }
        repo = FakeRepo({"voice_answer": stored})

        _scope_link(repo).write("V", self.CARDS)

        entry = repo.sections["voice_answer"]["note_type_overrides"]["22"]
        assert entry["enabled"] is False
        assert entry["cards"]["m2w"]["enabled"] is False


class TestTheScopeLinkReadsWithTheFeaturesModel:
    """A preset is written only when every scope of it parses with the feature's own model."""

    class _Speed(BaseModel):
        rate: float = Field(1.0, ge=0.5, le=2.0)

    def test_a_preset_the_model_reads_is_written(self):
        repo = FakeRepo()
        preset = ScopedPreset(cards={"*": {"rate": 1.5}}, off=("C",))

        assert _scope_link(repo, self._Speed).write("V", preset)

    def test_a_preset_the_model_refuses_writes_nothing_and_says_why(self, caplog):
        repo = FakeRepo()
        preset = ScopedPreset(cards={"*": {"rate": 1.5}, "C": {"rate": 9}})

        with caplog.at_level("WARNING"):
            assert not _scope_link(repo, self._Speed).write("V", preset)

        assert repo.writes == []
        assert "voice_answer preset for 'C' does not parse" in caplog.text

    def test_by_default_the_registered_features_model_reads_it(self):
        import omnia.plugins  # noqa: F401  (registers every feature)

        repo = FakeRepo()
        link = NoteTypeScopeLink(repo, "audio_speed", _IDS.get)

        assert not link.write("V", ScopedPreset(cards={"*": {"rate": "fast"}}))
        assert link.write("V", ScopedPreset(cards={"*": {"rate": 1.25}}))

    def test_a_feature_this_build_lacks_is_written_as_declared(self):
        repo = FakeRepo()
        link = NoteTypeScopeLink(repo, "not_in_this_build", _IDS.get)

        assert link.write("V", ScopedPreset(cards={"*": {"anything": [1]}}))


class TestAWholeInstall:
    @pytest.fixture()
    def repo(self):
        return FakeRepo()

    @pytest.fixture()
    def library(self, repo, catalog, tmp_path):
        return SampleLibrary.build(
            repo, catalog, UserToolFolder(tmp_path / "user_files" / "tools")
        )

    def _install(self, library, sample, col, mode=InstallMode.CREATE, replace=()):
        installer = library.installer(sample)
        plan = installer.plan(col, mode)
        installer.apply(col, plan)
        actions = library.tool_plan(sample)
        return library.finish(sample, plan, actions, replace=replace)

    def test_tools_roles_and_the_record_land_and_the_report_says_so(
        self, library, sample, tmp_path
    ):
        col = FakeCollection()

        report = self._install(library, sample, col)

        tool = tmp_path / "user_files" / "tools" / "say-it.py"
        assert tool.read_text(encoding="utf-8").startswith("# omnia-user-tool:")
        assert library.status(sample, col.models.names()) is SampleStatus.INSTALLED
        assert library.installed_as(sample) == "Vocab"
        assert report.memory_stage_written
        assert report.loads_tools
        # Not "restart Anki": the settings window starts a running Smart Notes again, and one
        # that is off loads them when it is turned on.
        assert (
            report.lines()[-1] == "Smart Notes uses the new tools as soon as it is on."
        )

    def test_reinstalling_an_untouched_tool_needs_no_question(
        self, library, sample, tmp_path
    ):
        col = FakeCollection()
        self._install(library, sample, col)

        [action] = library.tool_plan(sample)

        assert action.change is ToolChange.SAME
        assert not self._install(library, sample, col, InstallMode.UPDATE).loads_tools

    def test_an_edited_tool_is_a_conflict_and_keeping_it_is_remembered(
        self, library, sample, tmp_path
    ):
        col = FakeCollection()
        self._install(library, sample, col)
        tool = tmp_path / "user_files" / "tools" / "say-it.py"
        tool.write_text("# my version\n", encoding="utf-8")

        assert library.conflicts(library.tool_plan(sample)) == ["say-it"]
        report = self._install(library, sample, col, InstallMode.UPDATE)

        assert report.tools.kept == ["say-it"]
        assert tool.read_text(encoding="utf-8") == "# my version\n"
        assert "Your own versions kept: say-it." in report.lines()
        # Not recorded as the library's: the next update must ask again, not overwrite.
        assert library.conflicts(library.tool_plan(sample)) == ["say-it"]

    def test_the_record_fingerprints_what_was_written(self, repo, library, sample):
        col = FakeCollection()
        self._install(library, sample, col)

        record = InstallLedger(repo).record("vocab")

        assert record.tools == {"say-it": fingerprint(sample.tools["say-it"])}


class TestMarkAsInstalled:
    """The collection already holds the sample: record it, change nothing."""

    @pytest.fixture()
    def library(self, catalog, tmp_path):
        return SampleLibrary.build(
            FakeRepo(), catalog, UserToolFolder(tmp_path / "tools")
        )

    def _collection_with_the_sample(self):
        col = FakeCollection()
        col.models.add_existing(
            "Vocab",
            ["Word", "Meaning", "Example", "Word (audio)"],
            ["Recognise", "Recall"],
        )
        return col

    def _same_name(self, col):
        model = col.models.by_name("Vocab")
        return NoteTypeNames(
            tuple(f["name"] for f in model["flds"]),
            tuple(t["name"] for t in model["tmpls"]),
        )

    def test_records_the_sample_and_leaves_the_collection_alone(
        self, library, sample, tmp_path
    ):
        col = self._collection_with_the_sample()
        tools = UserToolFolder(tmp_path / "tools")
        tools.directory.mkdir(parents=True)
        tools.path_for("say-it").write_text(sample.tools["say-it"], encoding="utf-8")
        names = col.models.names()
        assert library.status(sample, names, self._same_name(col)) is (
            SampleStatus.IN_COLLECTION
        )

        record = library.mark_installed(sample)

        assert col.log == []
        assert record == InstalledRecord(
            "1.0.0", "Vocab", {"say-it": fingerprint(sample.tools["say-it"])}
        )
        assert library.status(sample, names, self._same_name(col)) is (
            SampleStatus.INSTALLED
        )

    def test_a_tool_that_is_not_the_samples_stays_the_users(
        self, library, sample, tmp_path
    ):
        tools = UserToolFolder(tmp_path / "tools")
        tools.directory.mkdir(parents=True)
        tools.path_for("say-it").write_text("# mine\n", encoding="utf-8")

        record = library.mark_installed(sample)

        assert record.tools == {}
        assert library.conflicts(library.tool_plan(sample)) == ["say-it"]

    def test_a_missing_tool_then_shows_as_missing_on_this_computer(
        self, library, sample
    ):
        col = self._collection_with_the_sample()

        library.mark_installed(sample)

        assert library.status(sample, col.models.names()) is (
            SampleStatus.TOOLS_MISSING
        )

    def test_an_update_from_in_your_collection_records_the_install(
        self, library, sample
    ):
        col = self._collection_with_the_sample()
        installer = library.installer(sample)
        # what the dialog does: no record yet, so the update targets the sample's own name
        plan = installer.plan(
            col, InstallMode.UPDATE, target_name=library.installed_as(sample) or ""
        )
        installer.apply(col, plan)

        library.finish(sample, plan, library.tool_plan(sample))

        assert library.installed_as(sample) == "Vocab"
        assert library.status(sample, col.models.names()) is SampleStatus.INSTALLED


class TestASecondComputer:
    """Computer A installed the sample; computer B has the synced collection and config but
    an empty tools folder. B must be told so, and fixed WITHOUT touching its collection.
    """

    @pytest.fixture()
    def synced(self, catalog, sample, tmp_path):
        computer_a = UserToolFolder(tmp_path / "a" / "tools")
        repo = FakeRepo()
        col = FakeCollection()
        library_a = SampleLibrary.build(repo, catalog, computer_a)
        installer = library_a.installer(sample)
        plan = installer.plan(col, InstallMode.CREATE)
        installer.apply(col, plan)
        library_a.finish(sample, plan, library_a.tool_plan(sample))
        computer_b = UserToolFolder(tmp_path / "b" / "tools")
        return SampleLibrary.build(repo, catalog, computer_b), col, computer_b

    def test_b_sees_its_tools_missing(self, synced, sample):
        library_b, col, _ = synced

        assert library_b.missing_tools(sample) == ["say-it"]
        assert library_b.status(sample, col.models.names()) is (
            SampleStatus.TOOLS_MISSING
        )

    def test_install_tools_fixes_b_without_a_collection_change(self, synced, sample):
        library_b, col, tools_b = synced
        log_before = list(col.log)

        report = library_b.install_tools(sample, library_b.tool_plan(sample))

        assert col.log == log_before  # no undo entry, no note type rewrite
        assert tools_b.read("say-it") == sample.tools["say-it"]
        assert library_b.status(sample, col.models.names()) is SampleStatus.INSTALLED
        assert report.lines()[0] == "“Vocab”: its tools are on this computer now."
        assert report.loads_tools

    def test_install_tools_keeps_the_record_and_respects_a_kept_conflict(
        self, synced, sample, tmp_path
    ):
        library_b, _, tools_b = synced
        tools_b.directory.mkdir(parents=True)
        tools_b.path_for("say-it").write_text("# B's own\n", encoding="utf-8")

        report = library_b.install_tools(sample, library_b.tool_plan(sample))

        assert report.tools.kept == ["say-it"]
        assert library_b.installed_as(sample) == "Vocab"
        assert library_b.conflicts(library_b.tool_plan(sample)) == ["say-it"]


class TestInstalledNoteTypes:
    """The note types the Features pane may add a sample feature to: installed samples'."""

    def _library(self, catalog, sections, tmp_path) -> SampleLibrary:
        return SampleLibrary.build(
            FakeRepo(sections), catalog, UserToolFolder(tmp_path / "tools")
        )

    def _record(self, note_type: str) -> dict:
        record = {"version": "1.0.0", "note_type": note_type, "tools": {}}
        return {"sample_library": {"installed": {"vocab": record}}}

    def test_the_note_type_the_record_names_when_the_collection_has_it(
        self, catalog, sample, tmp_path
    ):
        library = self._library(catalog, self._record("Vocab copy"), tmp_path)

        assert library.installed_note_types(["Vocab copy", "Basic"]) == {
            "Vocab copy": sample
        }

    def test_a_recorded_note_type_that_was_deleted_is_not(self, catalog, tmp_path):
        library = self._library(catalog, self._record("Gone"), tmp_path)

        assert library.installed_note_types(["Vocab"]) == {}

    def test_a_sample_only_in_the_collection_is_not_installed(self, catalog, tmp_path):
        # "In your collection": a note type of its name, but the library never installed it.
        library = self._library(catalog, {}, tmp_path)

        assert library.installed_note_types(["Vocab"]) == {}


class TestRetiredFieldsInAStoredEntry:
    """ADR-102: a stored Memory Stages entry naming a retired field is renamed on update."""

    _STORED = {
        "enabled": True,
        "threshold": 3,
        "templates": {
            "word2mean": {
                "back_swaps": [
                    {
                        "from": "Definition (audio filename)",
                        "to": "Example 1 (audio filename)",
                    }
                ],
                "answer_field": "Definition (audio filename)",
                "cue_style": "random",
            },
            "odd": ["newer", "shape"],
        },
    }
    _SEED = FieldRenameSeed(
        {
            "Definition (audio filename)": "Definition (audio)",
            "Example 1 (audio filename)": "Example 1 (audio)",
        }
    )

    def test_the_backs_older_swap_list_is_renamed_too(self):
        stored = {
            "templates": {
                "word2mean": {
                    "back_audio_swaps": [
                        {
                            "from": "Definition (audio filename)",
                            "to": "Example 1 (audio)",
                        }
                    ]
                }
            }
        }

        merged = self._SEED.merged_into(stored)

        assert merged["templates"]["word2mean"]["back_audio_swaps"] == [
            {"from": "Definition (audio)", "to": "Example 1 (audio)"}
        ]

    def test_the_swaps_before_adr_093_are_renamed_too(self):
        stored = {
            "templates": {
                "word2mean": {
                    "swap_from": "Definition (audio filename)",
                    "swap_to": "Kept",
                    "back_audio": ["Example 1 (audio filename)", "", 3],
                }
            }
        }

        table = self._SEED.merged_into(stored)["templates"]["word2mean"]

        assert (table["swap_from"], table["swap_to"]) == ("Definition (audio)", "Kept")
        assert table["back_audio"] == ["Example 1 (audio)", "", 3]

    def test_swaps_and_field_keys_are_renamed_and_the_rest_kept(self):
        merged = self._SEED.merged_into(self._STORED)

        table = merged["templates"]["word2mean"]
        assert table["back_swaps"] == [
            {"from": "Definition (audio)", "to": "Example 1 (audio)"}
        ]
        assert table["answer_field"] == "Definition (audio)"
        assert table["cue_style"] == "random"
        assert merged["templates"]["odd"] == ["newer", "shape"]
        assert merged["threshold"] == 3

    def test_no_entry_writes_nothing(self):
        repo = FakeRepo()
        link = NoteTypeEntryLink(repo, "memory_stage")

        assert not link.has_entry("Vocab")
        assert repo.writes == []

    def test_a_stored_entry_is_found_and_rewritten(self):
        repo = FakeRepo({"memory_stage": {"note_types": {"Vocab": self._STORED}}})
        link = NoteTypeEntryLink(repo, "memory_stage")

        assert link.has_entry("Vocab")
        assert link.write("Vocab", self._SEED)
        stored = repo.sections["memory_stage"]["note_types"]["Vocab"]
        assert stored["templates"]["word2mean"]["back_swaps"][0]["to"] == (
            "Example 1 (audio)"
        )

    def test_an_empty_seed_is_empty(self):
        assert FieldRenameSeed({}).is_empty
