"""Where a choice's wrong options come from: other notes' answers, or a target's items."""

from __future__ import annotations

from omnia.core.language.notes.items import ItemReader
from omnia.core.system import anki_compat
from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
    NoteTypeSetup,
    TemplateSpec,
)
from omnia.plugins.reviewing.memory_stage.overlay.pools import PoolSource, read_pool
from omnia.plugins.reviewing.memory_stage.quiz import AnswerText
from tests.plugins.reviewing.memory_stage.asking.plan_fakes import level_one_plan

_SPEC = TemplateSpec.of(
    "mean2word",
    {
        "answer_field": "Word",
        "group_field": "Topic",
        "level_two": {"targets": [{"id": "a", "field": "Synonyms"}]},
    },
)


class TestTheSource:
    def test_level_one_draws_from_the_answer_field(self):
        plan = level_one_plan(_SPEC, {"Word": "resilient"}, None)
        assert PoolSource.of(plan) == PoolSource(fields=("Word", "Topic", ""))

    def test_every_source_of_a_note_type(self):
        setup = NoteTypeSetup("Vocab", templates={"mean2word": _SPEC})
        sources = PoolSource.every(setup)
        assert PoolSource(fields=("Word", "Topic", "")) in sources
        assert PoolSource(target=_SPEC.level_two.targets[0]) in sources


class TestReadingItems:
    def test_other_notes_items_by_the_targets_rules(self, monkeypatch):
        rows = [(1, {"Synonyms": "tough, hardy"}), (2, {"Synonyms": "fragile; weak"})]
        monkeypatch.setattr(
            anki_compat, "note_type_field_values", lambda _name, _fields: rows
        )
        pool = PoolSource(target=_SPEC.level_two.targets[0]).read("Vocab", ItemReader())
        assert len(pool) == 4
        assert set(pool.pick(AnswerText("strong"), "s", count=4)) == {
            "tough",
            "hardy",
            "fragile",
            "weak",
        }


class TestReadingAnswers:
    def test_a_field_listing_items_is_one_option_its_items_apart(self, monkeypatch):
        rows = [
            (1, {"KeyPhrases": "pay off || in the long run", "Part": "Part 1"}),
            (2, {"KeyPhrases": "<ul><li>by and large</li><li>on the whole</li></ul>"}),
            (3, {"KeyPhrases": "<b>at the end of the day</b>", "Part": "Part 1"}),
        ]
        monkeypatch.setattr(
            anki_compat, "note_type_field_values", lambda _name, _fields: rows
        )
        pool = read_pool("IELTS Speaking", ("KeyPhrases", "Part", ""))
        assert set(pool.pick(AnswerText("as a rule"), "s", count=3)) == {
            "pay off · in the long run",
            "by and large · on the whole",
            "at the end of the day",
        }
