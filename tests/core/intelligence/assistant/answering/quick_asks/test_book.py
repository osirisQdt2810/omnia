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
        book.save([_post(book.all()[0], text="Mine")])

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
