"""Conversations kept as JSON files: newest first, capped, deleted, never outside the folder."""

from __future__ import annotations

from omnia.core.intelligence.assistant import AssistantReply, ReplyKind
from omnia.core.intelligence.assistant.conversation_record import ConversationRecord
from omnia.core.intelligence.assistant.conversation_store import ConversationStore


def _record(question: str, at: float) -> ConversationRecord:
    record = ConversationRecord.new(at)
    record.add(question, AssistantReply(ReplyKind.ANSWER, markdown="ok [S1]"), at)
    return record


class TestSaveAndLoad:
    def test_a_conversation_round_trips_through_its_own_file(self, tmp_path):
        store = ConversationStore(tmp_path / "assistant" / "conversations")
        record = _record("What is Auto Flip?", 1.0)

        assert store.save(record)

        assert (store.folder / f"{record.id}.json").is_file()
        loaded = store.load(record.id)
        assert loaded is not None and loaded.turns == record.turns
        assert not list(store.folder.glob("*.tmp"))

    def test_saving_again_replaces_it(self, tmp_path):
        store = ConversationStore(tmp_path)
        record = _record("q1", 1.0)
        store.save(record)
        record.add("q2", AssistantReply(ReplyKind.ANSWER, markdown="ok"), 2.0)

        store.save(record)

        assert [len(r.turns) for r in store.recent()] == [2]

    def test_nothing_saved_is_an_empty_list(self, tmp_path):
        assert ConversationStore(tmp_path / "none").recent() == []


class TestTheList:
    def test_newest_first_by_when_it_was_last_added_to(self, tmp_path):
        store = ConversationStore(tmp_path)
        old, new = _record("old", 1.0), _record("new", 2.0)
        store.save(new)
        store.save(old)
        old.add("again", AssistantReply(ReplyKind.ANSWER, markdown="ok"), 3.0)
        store.save(old)

        assert [r.title for r in store.recent()] == ["old", "new"]

    def test_an_unreadable_file_is_left_out(self, tmp_path):
        store = ConversationStore(tmp_path)
        store.save(_record("kept", 1.0))
        (tmp_path / "0123456789abcdef.json").write_text("{cut short", encoding="utf-8")

        assert [r.title for r in store.recent()] == ["kept"]

    def test_only_the_newest_are_kept(self, tmp_path):
        store = ConversationStore(tmp_path, keep=3)
        for n in range(5):
            store.save(_record(f"q{n}", float(n)))

        assert [r.title for r in store.recent()] == ["q4", "q3", "q2"]
        assert len(list(tmp_path.glob("*.json"))) == 3

    def test_fifty_by_default(self):
        assert ConversationStore.KEEP == 50


class TestBookmarkedOnesAreKept:
    def test_pruning_never_deletes_a_bookmarked_one(self, tmp_path):
        store = ConversationStore(tmp_path, keep=2)
        oldest = _record("oldest, bookmarked", 0.0)
        oldest.bookmarked = True
        store.save(oldest)
        for n in range(1, 5):
            store.save(_record(f"q{n}", float(n)))

        assert [r.title for r in store.recent()] == [
            "q4",
            "q3",
            "oldest, bookmarked",
        ]

    def test_a_bookmarked_one_does_not_count_towards_the_limit(self, tmp_path):
        store = ConversationStore(tmp_path, keep=2)
        for n in range(3):
            marked = _record(f"marked {n}", float(10 + n))
            marked.bookmarked = True
            store.save(marked)
        store.save(_record("a", 1.0))
        store.save(_record("b", 2.0))

        assert len(store.recent()) == 5

    def test_the_bookmark_is_saved_with_it(self, tmp_path):
        store = ConversationStore(tmp_path)
        record = _record("q", 1.0)
        record.bookmarked = True
        store.save(record)

        loaded = store.load(record.id)

        assert loaded is not None and loaded.bookmarked is True

    def test_one_unbookmarked_past_the_limit_is_pruned_at_its_save(self, tmp_path):
        store = ConversationStore(tmp_path, keep=2)
        old = _record("old", 0.0)
        old.bookmarked = True
        store.save(old)
        store.save(_record("q1", 1.0))
        store.save(_record("q2", 2.0))

        old.bookmarked = False
        store.save(old)

        assert [r.title for r in store.recent()] == ["q2", "q1"]


class TestDelete:
    def test_delete_removes_it(self, tmp_path):
        store = ConversationStore(tmp_path)
        record = _record("q", 1.0)
        store.save(record)

        assert store.delete(record.id)

        assert store.recent() == [] and store.load(record.id) is None
        assert not store.delete(record.id)

    def test_a_bookmarked_one_can_still_be_deleted(self, tmp_path):
        store = ConversationStore(tmp_path)
        record = _record("q", 1.0)
        record.bookmarked = True
        store.save(record)

        assert store.delete(record.id)

        assert store.recent() == []

    def test_an_id_that_is_not_one_never_names_a_file(self, tmp_path):
        outside = tmp_path / "secret.json"
        outside.write_text("{}", encoding="utf-8")
        store = ConversationStore(tmp_path / "conversations")

        assert not store.delete("../secret")
        assert store.load("../secret") is None
        assert outside.is_file()
