"""Answers kept on this computer: found by what they were made from, the oldest dropped."""

from __future__ import annotations

from dataclasses import replace

from omnia.core.intelligence.assistant.collection import CardQuestion
from omnia.plugins.intelligence.assistant_panel.asking import RememberedAnswers
from tests.plugins.intelligence.assistant_panel.asking.panel_fakes import answer, card


def _key(text="Compare.", language="en", **changes) -> str:
    question = CardQuestion(changes.pop("card", card()), "asked", text, **changes)
    return RememberedAnswers.key(question, language)


class TestTheKey:
    def test_everything_an_answer_is_made_from_changes_it(self):
        keys = {
            _key(),
            _key("Other."),
            _key(language="vi"),
            _key(selection="tough"),
            _key(card=card(Word="other")),
            _key(card=replace(card(), progress="1. Day: not answered")),
        }

        assert len(keys) == 6 and _key() == _key(card=card(card_id=999))


class TestTheFile:
    def test_they_are_read_back_by_another_session(self, tmp_path):
        path = tmp_path / "assistant" / "card_answers.json"
        RememberedAnswers(path).put("k", answer("Kept."))

        found = RememberedAnswers(path).get("k")

        assert found == answer("Kept.")

    def test_past_the_most_the_least_recently_shown_goes(self, tmp_path):
        kept = RememberedAnswers(tmp_path / "a.json")
        for number in range(RememberedAnswers.MOST):
            kept.put(str(number), answer())
        assert kept.get("0") is not None

        kept.put("new", answer())

        assert kept.get("1") is None and kept.get("0") is not None

    def test_a_broken_file_reads_as_empty_and_is_written_over(self, tmp_path):
        path = tmp_path / "a.json"
        path.write_text("{cut", encoding="utf-8")
        kept = RememberedAnswers(path)

        assert kept.get("k") is None
        kept.put("k", answer())
        assert RememberedAnswers(path).get("k") is not None
