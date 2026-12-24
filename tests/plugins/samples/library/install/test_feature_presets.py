"""A whole install writes what a sample presets in each feature, into new scopes only (ADR-129).

The library writes each feature's note type and card settings by section name (ADR-019), each
preset checked with the feature's own model first (read through the component registry). An
update fills only what a scope lacks and switches only the scopes it creates: what the learner
set, and every switch they flipped, stays theirs (ADR-098, ADR-126).
"""

from __future__ import annotations

import pytest

from omnia.core.intelligence.assistant.answering.quick_asks import (
    AskScope,
    QuickAskBook,
)
from omnia.plugins.samples.library.catalog import PRESET_KEYS, SampleCatalog
from omnia.plugins.samples.library.install.coordinator import SampleLibrary
from omnia.plugins.samples.library.install.installer import InstallMode
from omnia.plugins.samples.library.install.ledger import (
    InstallLedger,
    NoteTypeEntryLink,
    NoteTypeScopeLink,
    QuickAskLink,
)
from omnia.plugins.samples.library.install.tools import UserToolFolder
from tests.plugins.samples.library.library_fakes import (
    FakeCollection,
    FakeRepo,
    write_sample,
)

#: One preset of each kind: card values, the note type's own ("*"), a card switched off, and
#: named cards running alone with their note type off.
SETTINGS = {
    "answer_grading": {"cards": {"Recall": {"choice_slow_seconds": 30}}},
    "auto_flip": {"cards": {"*": {"mode": "semi_auto"}}},
    "audio_speed": {"off": ["Recall"]},
    "voice_answer": {"cards": {"Recall": {"answer_fields": "Word"}}, "off": [""]},
}


QUICK_ASKS = [
    {
        "id": "quiz",
        "name": {"en": "Quiz me", "vi": "Đố tôi"},
        "text": "Quiz me on {{Word}}.",
        "cards": ["Recall"],
    }
]


@pytest.fixture()
def col():
    return FakeCollection()


@pytest.fixture()
def repo():
    return FakeRepo()


@pytest.fixture()
def library(repo, col, tmp_path):
    import omnia.plugins  # noqa: F401  (registers every feature: its model and its name)

    write_sample(
        tmp_path / "samples",
        manifest={"settings": SETTINGS, "quick_asks": QUICK_ASKS},
    )

    def note_type_id(name):
        model = col.models.by_name(name)
        return model["id"] if model else None

    return SampleLibrary(
        SampleCatalog(tmp_path / "samples"),
        InstallLedger(repo),
        NoteTypeEntryLink(repo, "memory_stage"),
        {s: NoteTypeScopeLink(repo, s, note_type_id) for s in PRESET_KEYS},
        UserToolFolder(tmp_path / "tools"),
        QuickAskLink(
            repo, note_type_id, lambda found: found == str(note_type_id("Vocab"))
        ),
    )


def _install(library, col, mode=InstallMode.CREATE):
    sample = library.samples()[0]
    installer = library.installer(sample)
    plan = installer.plan(col, mode)
    installer.apply(col, plan)
    return library.finish(sample, plan, library.tool_plan(sample))


def _entry(repo, section, col):
    ntid = str(col.models.by_name("Vocab")["id"])
    return repo.sections[section]["note_type_overrides"][ntid]


class TestANewInstall:
    def test_each_feature_gets_its_scopes_and_switches(self, library, col, repo):
        report = _install(library, col)

        assert _entry(repo, "answer_grading", col) == {
            "name": "Vocab",
            "cards": {"Recall": {"values": {"choice_slow_seconds": 30}}},
        }
        assert _entry(repo, "auto_flip", col) == {
            "name": "Vocab",
            "values": {"mode": "semi_auto"},
        }
        assert _entry(repo, "audio_speed", col) == {
            "name": "Vocab",
            "cards": {"Recall": {"values": {}, "enabled": False}},
        }
        assert _entry(repo, "voice_answer", col) == {
            "name": "Vocab",
            "values": {},
            "enabled": False,
            "cards": {"Recall": {"values": {"answer_fields": "Word"}, "enabled": True}},
        }
        assert report.presets_written == (
            "Answer Grading",
            "Auto Flip",
            "Audio Speed",
            "Voice Answer",
        )
        assert (
            "Set up for this note type and its cards: Answer Grading, Auto Flip, "
            "Audio Speed, Voice Answer." in report.lines()
        )

    def test_an_install_again_writes_nothing_more(self, library, col, repo):
        _install(library, col)
        before = len(repo.writes)

        report = _install(library, col, InstallMode.UPDATE)

        assert report.presets_written == ()
        # Only the install record: every scope already has what the sample presets.
        assert {section for section, _ in repo.writes[before:]} == {"sample_library"}


class TestAnUpdate:
    """The learner changed values and flipped switches after the first install."""

    def test_the_learners_values_and_switches_stay_theirs(self, library, col, repo):
        _install(library, col)
        ntid = str(col.models.by_name("Vocab")["id"])
        learner = {
            "answer_grading": {
                ntid: {
                    "name": "Vocab",
                    "cards": {"Recall": {"values": {"choice_slow_seconds": 12}}},
                }
            },
            # Auto Flip switched back on for the note type, with a mode of their own.
            "auto_flip": {ntid: {"name": "Vocab", "values": {"mode": "manual"}}},
            # Audio Speed turned on again for Recall.
            "audio_speed": {
                ntid: {"name": "Vocab", "cards": {"Recall": {"values": {}}}}
            },
            # Voice Answer on for the whole note type again, Recall's fields their own.
            "voice_answer": {
                ntid: {
                    "name": "Vocab",
                    "values": {},
                    "cards": {"Recall": {"values": {"answer_fields": "Meaning"}}},
                }
            },
        }
        for section, overrides in learner.items():
            repo.sections[section]["note_type_overrides"] = overrides

        report = _install(library, col, InstallMode.UPDATE)

        assert report.presets_written == ()
        for section, overrides in learner.items():
            assert repo.sections[section]["note_type_overrides"] == overrides, section

    def test_a_scope_the_learner_removed_is_made_again_with_its_switch(
        self, library, col, repo
    ):
        _install(library, col)
        repo.sections["voice_answer"]["note_type_overrides"] = {}

        report = _install(library, col, InstallMode.UPDATE)

        assert report.presets_written == ("Voice Answer",)
        assert _entry(repo, "voice_answer", col)["enabled"] is False
        assert _entry(repo, "voice_answer", col)["cards"]["Recall"]["enabled"] is True


class TestTheQuickAsksOfASample:
    def test_they_join_the_learners_once(self, library, col, repo):
        report = _install(library, col)

        [ask] = QuickAskBook(repo).all()
        note_type_id = str(col.models.by_name("Vocab")["id"])
        assert ask.id == "vocab.quiz"
        assert ask.where == (AskScope(note_type_id, "Vocab", "Recall"),)
        assert any("Quick asks added" in line for line in report.lines())

    def test_one_the_learner_deleted_stays_deleted_after_an_update(
        self, library, col, repo
    ):
        _install(library, col)
        QuickAskBook(repo).save([], {"vocab.quiz"})

        report = _install(library, col, InstallMode.UPDATE)

        assert QuickAskBook(repo).all() == [] and report.quick_asks_added == 0

    def test_installed_again_with_a_new_id_they_follow_it(self, library, col, repo):
        _install(library, col)
        [ask] = QuickAskBook(repo).all()
        gone = {
            **ask.to_value(),
            "where": [AskScope("1", "Vocab", "Recall").to_value()],
        }
        repo.update_section("assistant", {"quick_asks": [gone]})

        _install(library, col, InstallMode.UPDATE)

        assert QuickAskBook(repo).all() == [ask]
