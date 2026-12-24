"""The learner's list: an edit is merged, a sample's asks are added once."""

from __future__ import annotations

import pytest

from omnia.core.components.config.repository import ConfigRepository
from omnia.core.components.config.storage import TomlConfigLoader
from omnia.core.intelligence.assistant.answering.quick_asks import (
    AskScope,
    QuickAsk,
    QuickAskBook,
)
from omnia.core.language.i18n import Text

_SHIPPED = (
    QuickAsk("syn", Text("Compare synonyms", "So sánh từ đồng nghĩa"), "{{Synonyms}}?"),
    QuickAsk(
        "quiz", Text("Quiz me", "Đố tôi"), "Quiz me", where=(AskScope("", "", "c"),)
    ),
)


@pytest.fixture
def repo(tmp_path) -> ConfigRepository:
    return ConfigRepository(TomlConfigLoader(tmp_path))


def _post(ask: QuickAsk, **changes) -> dict:
    return {**ask.to_value(), "name": str(ask.name), **changes}


class TestShipped:
    def test_they_are_added_once_on_the_installed_note_type(self, repo):
        book = QuickAskBook(repo)

        assert book.add_shipped("sample", _SHIPPED, "17", "My Vocabulary") == 2
        assert book.add_shipped("sample", _SHIPPED, "17", "My Vocabulary") == 0

        first, second = book.all()
        assert first.id == "sample.syn" and first.name.vi == "So sánh từ đồng nghĩa"
        assert first.where == (AskScope("17", "My Vocabulary"),)
        assert second.where == (AskScope("17", "My Vocabulary", "c"),)

    def test_one_deleted_or_rewritten_stays_so_and_a_new_one_is_added(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED, "17", "V")
        book.save([_post(book.all()[0], text="Mine")], {"sample.quiz"})

        new = QuickAsk("new", "New", "New?")
        assert book.add_shipped("sample", (*_SHIPPED, new), "17", "V") == 1

        assert [(ask.id, ask.text) for ask in book.all()] == [
            ("sample.syn", "Mine"),
            ("sample.new", "New?"),
        ]


class TestSaving:
    def test_the_order_is_the_posted_one_and_a_new_ask_gets_an_id(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED, "17", "V")
        one, two = book.all()

        saved = book.save(
            [_post(two), {"id": "", "name": "Mine", "text": "Why?"}, _post(one)]
        )

        assert [ask.id for ask in saved][::2] == ["sample.quiz", "sample.syn"]
        assert saved[1].id.startswith("my-")

    def test_a_name_left_as_shown_keeps_both_languages(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED, "17", "V")

        book.save([_post(book.all()[0], name="So sánh từ đồng nghĩa")])
        assert book.all()[0].name == "Compare synonyms"

        book.save([_post(book.all()[0], name="Nuances")])
        assert (book.all()[0].name, getattr(book.all()[0].name, "vi", "")) == (
            "Nuances",
            "",
        )

    def test_what_a_newer_omnia_wrote_survives(self, repo):
        stored = {**_SHIPPED[0].to_value(), "colour": "red"}
        repo.update_section("assistant", {"quick_asks": [stored, {"kind": "new"}]})
        book = QuickAskBook(repo)

        book.save([_post(book.all()[0], text="Edited")])

        kept = repo.raw_section("assistant")["quick_asks"]
        assert kept[0]["colour"] == "red" and kept[0]["text"] == "Edited"
        assert kept[1] == {"kind": "new"}

    def test_one_with_no_question_is_not_kept(self, repo):
        assert QuickAskBook(repo).save([{"id": "", "name": "x", "text": " "}]) == []

    def test_an_emptied_question_keeps_the_stored_one(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED, "17", "V")

        book.save(
            [_post(book.all()[0], text="  ", shortcut="F9"), _post(book.all()[1])]
        )

        assert (book.all()[0].text, book.all()[0].shortcut) == ("{{Synonyms}}?", "F9")

    def test_only_a_named_ask_is_deleted_whatever_an_old_list_leaves_out(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED[:1], "17", "V")
        old = [_post(ask) for ask in book.all()]
        book.add_shipped("sample", _SHIPPED, "17", "V")

        book.save(old)
        assert [ask.id for ask in book.all()] == ["sample.syn", "sample.quiz"]

        book.save([], {"sample.syn"})
        assert [ask.id for ask in book.all()] == ["sample.quiz"]


class TestANoteTypeInstalledAgain:
    def _rebind(self, book, **changes):
        call = {"sample": "sample", "note_type_id": "18", "name": "V"}
        return book.rebind(**{**call, **changes}, exists=lambda found: found == "20")

    def test_the_asks_of_the_one_that_is_gone_move_to_it(self, repo):
        book = QuickAskBook(repo)
        book.add_shipped("sample", _SHIPPED, "17", "Old name")
        mine = AskScope("17", "V", "c")
        book.save([QuickAsk("mine", "Mine", "Why?", where=(mine,)).to_value()])

        assert self._rebind(book) == 3

        where = {ask.id: ask.where for ask in book.all()}
        assert where["sample.syn"] == (AskScope("18", "V"),)
        assert where["sample.quiz"] == where["mine"] == (AskScope("18", "V", "c"),)

    def test_a_note_type_still_there_or_another_ones_is_left_alone(self, repo):
        book = QuickAskBook(repo)
        there, other = AskScope("20", "V"), AskScope("17", "Other")
        book.save([QuickAsk("mine", "Mine", "Why?", where=(there, other)).to_value()])

        assert self._rebind(book) == 0 and book.all()[0].where == (there, other)
