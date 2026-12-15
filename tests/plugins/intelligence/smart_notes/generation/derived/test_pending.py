"""The derived refreshes not yet finished, kept per profile between restarts."""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.generation.derived import PendingRefreshes
from omnia.plugins.intelligence.smart_notes.generation.derived.pending import FILE_NAME


class TestPendingRefreshes:
    def test_added_once_kept_per_profile_and_crossed_off(self, tmp_path):
        pending = PendingRefreshes(tmp_path / "smart_notes")

        pending.add("learner", "Vocab")
        pending.add("learner", "Vocab")
        pending.add("learner", "Phrases")
        pending.add("someone", "Vocab")

        assert pending.of("learner") == ["Vocab", "Phrases"]
        pending.remove("learner", "Vocab")
        assert PendingRefreshes(tmp_path / "smart_notes").of("learner") == ["Phrases"]
        assert pending.of("someone") == ["Vocab"]

    def test_the_file_goes_when_nothing_is_pending(self, tmp_path):
        pending = PendingRefreshes(tmp_path)
        pending.add("learner", "Vocab")

        pending.remove("learner", "Vocab")

        assert not (tmp_path / FILE_NAME).exists()

    def test_a_damaged_file_is_nothing_pending(self, tmp_path):
        (tmp_path / FILE_NAME).write_text("not json", encoding="utf-8")

        assert PendingRefreshes(tmp_path).of("learner") == []
