"""Tests for ``SyntheticCollection``'s pure parts: a forged memory's date, the deck, the guard.

The dealing itself needs a real collection and runs in the scratch Anki; what is checked here is
the arithmetic a guide's picture depends on (a forged card shows the stage its recall says) and
the refusals a list author meets.
"""

from __future__ import annotations

from typing import ClassVar

import pytest

from omnia.plugins.reviewing.memory_stage.asking.recall import Recall
from scripts.dev.guide_shots.driver.fixtures import (
    DECK_ROOT,
    FORGED_DECAY,
    OldSamples,
    SyntheticCollection,
)
from scripts.dev.guide_shots.shot_list import (
    DeckSpec,
    NoteSpec,
    NoteTypeSpec,
    Shot,
    ShotList,
    Surface,
    TemplateSpec,
)
from tests.conftest import REPO_ROOT

_SHOT = Shot(id="01-a", surface=Surface.SETTINGS, pane="x")


class TestAForgedMemory:
    @pytest.mark.parametrize("recall", [0.5, 0.8, 0.95])
    @pytest.mark.parametrize("stability", [1.5, 12.0, 90.0])
    def test_its_last_review_gives_the_recall_memory_stages_reads(
        self, recall, stability
    ):
        elapsed = SyntheticCollection.elapsed_days(recall, stability)
        read = Recall.of(
            stability_days=stability,
            ivl_days=0,
            elapsed_days=elapsed,
            decay=FORGED_DECAY,
        )

        assert read.retrievability == pytest.approx(recall, abs=1e-9)

    def test_a_stronger_memory_was_reviewed_longer_ago_for_the_same_recall(self):
        assert SyntheticCollection.elapsed_days(
            0.8, 30.0
        ) > SyntheticCollection.elapsed_days(0.8, 3.0)


class TestTheCardsStudied:
    _CARDS = {11: "word2mean", 12: "mean2word", 13: "wordweb"}

    def test_a_note_naming_templates_sets_its_other_cards_aside(self):
        spec = NoteSpec("w", "AnkiVocabulary", {}, templates=("mean2word",))

        assert SyntheticCollection.set_aside(spec, self._CARDS) == [11, 13]

    @pytest.mark.parametrize(
        "templates", [(), ("word2mean", "mean2word", "wordweb")], ids=["none", "all"]
    )
    def test_a_note_studied_whole_sets_nothing_aside(self, templates):
        spec = NoteSpec("w", "AnkiVocabulary", {}, templates=templates)

        assert SyntheticCollection.set_aside(spec, self._CARDS) == []


class TestTheMedia:
    def test_a_file_kept_for_the_pictures_is_that_file_and_any_other_a_tone(self):
        film = SyntheticCollection.media("harbour-light.webm")

        assert film[:4] == b"\x1aE\xdf\xa3" and len(film) < 40_000
        assert SyntheticCollection.media("any.wav") == SyntheticCollection.tone()


class TestTheDeck:
    def test_it_sits_under_the_demo_root_unless_the_list_names_it(self):
        plain = ShotList(guide="samples/learning-quiz", shots=(_SHOT,))
        named = ShotList(
            guide="assistant", shots=(_SHOT,), deck=DeckSpec(name="Python::01 Lists")
        )

        assert SyntheticCollection.deck_name(plain) == (
            f"{DECK_ROOT}::samples::learning-quiz"
        )
        assert SyntheticCollection.deck_name(named) == "Python::01 Lists"


class _Models:
    def __init__(self, existing):
        self._existing = existing

    def by_name(self, name):
        return self._existing.get(name)


class _Collection:
    def __init__(self, existing):
        self.models = _Models(existing)


class TestANoteType:
    def test_one_of_the_same_name_and_fields_is_reused(self):
        spec = NoteTypeSpec(
            "Demo", ("Front", "Back"), (TemplateSpec("C", "{{Front}}", ""),)
        )
        col = _Collection(
            {"Demo": {"id": 7, "flds": [{"name": "Front"}, {"name": "Back"}]}}
        )

        assert SyntheticCollection(col, samples_root=None).note_type(spec) == 7

    def test_one_of_the_same_name_with_other_fields_is_refused(self):
        spec = NoteTypeSpec(
            "Demo", ("Word", "Meaning"), (TemplateSpec("C", "{{Word}}", ""),)
        )
        col = _Collection({"Demo": {"id": 7, "flds": [{"name": "Word"}]}})

        with pytest.raises(ValueError, match="another name"):
            SyntheticCollection(col, samples_root=None).note_type(spec)


class _Entry:
    def __init__(self, number, name):
        self.id, self.name = number, name


class _LiveModels:
    def __init__(self):
        self.names = {1: "Basic"}

    def all_names_and_ids(self):
        return [_Entry(number, name) for number, name in self.names.items()]

    def remove(self, number):
        del self.names[number]


class _LiveCollection:
    """The note types and the config a run touches."""

    def __init__(self):
        self.models = _LiveModels()
        self.config = {"curDeck": 1, "omnia:smart_notes": {"own": True}}

    def all_config(self):
        return dict(self.config)

    def set_config(self, key, value):
        self.config[key] = value

    def remove_config(self, key):
        del self.config[key]


class TestEachListBeginsAsTheRunDid:
    def test_what_the_last_list_made_is_gone(self):
        """A sample left installed was counted on the next guide's pages ("Note types / cards
        41"), and a step waiting for "1" waited for ever."""
        col = _LiveCollection()
        made = SyntheticCollection(col, samples_root=None)
        plain = ShotList(guide="auto-flip", shots=(_SHOT,))

        made.prepare(plain)
        col.models.names[7] = "Interview Speaking"
        col.config.update({"omnia:smart_notes": {"own": False}, "activeCols": ["x"]})
        made._installed.add("interview-speaking")
        made.prepare(plain)

        assert col.models.names == {1: "Basic"}
        assert col.config == {
            "curDeck": 1,
            "omnia:smart_notes": {"own": True},
            "fsrs": False,
        }
        assert made._installed == set()


class TestTheSamplesOfAnEarlierCommit:
    @staticmethod
    def _repo(tmp_path):
        import subprocess

        repo = tmp_path / "repo"
        sample = repo / "docs" / "samples" / "vocab" / "sample.md"
        sample.parent.mkdir(parents=True)

        def git(*args):
            who = ("-c", "user.name=t", "-c", "user.email=t@example.com")
            done = subprocess.run(
                ["git", *who, *args], cwd=repo, check=True, capture_output=True
            )
            return done.stdout.decode().strip()

        git("init", "-q")
        for words in ("the old card", "the new card"):
            sample.write_text(words, encoding="utf-8")
            git("add", "-A")
            git("commit", "-q", "-m", words)
        return repo, git("rev-parse", "HEAD~1")

    def test_they_are_read_from_the_history(self, tmp_path):
        repo, commit = self._repo(tmp_path)
        old = OldSamples(repo, tmp_path / "out")

        for _again in range(2):
            read = old.root(commit) / "vocab" / "sample.md"
            assert read.read_text(encoding="utf-8") == "the old card"

    def test_a_commit_this_checkout_does_not_have_is_said(self, tmp_path):
        repo, _commit = self._repo(tmp_path)

        with pytest.raises(RuntimeError, match="no samples at 0000"):
            OldSamples(repo, tmp_path / "out").root("0" * 40)


class _Installer:
    """Stands for the Sample Library's installer: records the samples applied, in order."""

    applied: ClassVar[list[str]] = []

    def __init__(self, sample):
        self._sample = sample

    def modes(self, _col):
        from omnia.plugins.samples.library.install.installer import InstallMode

        return (InstallMode.CREATE,)

    def plan(self, _col, _mode):
        return self._sample.id

    def apply(self, _col, plan):
        _Installer.applied.append(plan)


class _Library:
    def __init__(self):
        self.finished, self.recorded = [], []

    def tool_plan(self, _sample):
        return []

    def finish(self, sample, _plan, _tools):
        self.finished.append(sample.id)

    def record_bundle(self, bundle):
        self.recorded.append(bundle.id)


class TestABundle:
    """A list may install a bundle (``"samples": ["ielts"]``): its members, then its record."""

    @pytest.fixture(autouse=True)
    def _installer(self, monkeypatch):
        from omnia.plugins.samples.library.install import installer

        _Installer.applied = []
        monkeypatch.setattr(installer, "SampleInstaller", _Installer)

    def test_its_members_are_installed_in_its_order_and_it_is_recorded(
        self, monkeypatch
    ):
        library = _Library()
        monkeypatch.setattr(SyntheticCollection, "_library", lambda _self, _c: library)
        made = SyntheticCollection(
            object(), samples_root=REPO_ROOT / "docs" / "samples", repo=object()
        )

        made.install_sample("ielts")
        made.install_sample("ielts")

        members = [
            "ielts-listening",
            "ielts-reading",
            "ielts-writing",
            "ielts-speaking",
        ]
        assert _Installer.applied == members
        assert library.finished == members
        assert library.recorded == ["ielts"]

    def test_without_a_repository_only_the_members_go_in(self):
        made = SyntheticCollection(
            object(), samples_root=REPO_ROOT / "docs" / "samples"
        )

        made.install_sample("ielts")

        assert len(_Installer.applied) == 4
